"""
memory_backends.py
==================
4 memory backends for Lab #17 Multi-Memory Agent:
  1. ShortTermMemory  – sliding window conversation buffer
  2. LongTermProfile  – dict-based KV store (simulates Redis / JSON)
  3. EpisodicMemory   – JSON-list log of completed tasks / outcomes
  4. SemanticMemory   – ChromaDB vector store with sentence-transformers
"""

from __future__ import annotations

import json
import os
from collections import deque
from datetime import datetime
from typing import Any

import chromadb
from chromadb.utils import embedding_functions

# ---------------------------------------------------------------------------
# 1. Short-Term Memory  (sliding window / conversation buffer)
# ---------------------------------------------------------------------------

class ShortTermMemory:
    """Keeps last `max_turns` conversation turns in a sliding window."""

    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self._buffer: deque[dict] = deque(maxlen=max_turns)

    def add(self, role: str, content: str) -> None:
        self._buffer.append({"role": role, "content": content})

    def get_history(self) -> list[dict]:
        return list(self._buffer)

    def clear(self) -> None:
        self._buffer.clear()

    def __repr__(self) -> str:
        return f"ShortTermMemory(turns={len(self._buffer)}/{self.max_turns})"


# ---------------------------------------------------------------------------
# 2. Long-Term Profile  (dict / JSON KV store)
# ---------------------------------------------------------------------------

class LongTermProfile:
    """
    Stores persistent user profile facts (name, preferences, allergies, …).
    Conflict handling: the latest write always wins (last-write-wins).
    """

    def __init__(self, profile_path: str = "data/profile.json"):
        self._path = profile_path
        self._data: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if os.path.exists(self._path):
            with open(self._path, "r", encoding="utf-8") as f:
                self._data = json.load(f)

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def set(self, key: str, value: Any) -> None:
        """Update a fact. New value overwrites old (conflict resolution)."""
        old = self._data.get(key)
        self._data[key] = value
        self._save()
        if old is not None and old != value:
            print(f"[Profile] Conflict resolved: '{key}' changed from '{old}' → '{value}'")

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def get_all(self) -> dict:
        return dict(self._data)

    def delete(self, key: str) -> None:
        """Supports right-to-deletion / GDPR-style removal."""
        self._data.pop(key, None)
        self._save()

    def clear(self) -> None:
        self._data.clear()
        self._save()

    def __repr__(self) -> str:
        return f"LongTermProfile(facts={list(self._data.keys())})"


# ---------------------------------------------------------------------------
# 3. Episodic Memory  (JSON-list log)
# ---------------------------------------------------------------------------

class EpisodicMemory:
    """
    Records completed tasks / significant outcomes as timestamped episodes.
    Retrieved by keyword search over summary text.
    """

    def __init__(self, episodes_path: str = "data/episodes.json"):
        self._path = episodes_path
        self._episodes: list[dict] = []
        self._load()

    def _load(self) -> None:
        if os.path.exists(self._path):
            with open(self._path, "r", encoding="utf-8") as f:
                self._episodes = json.load(f)

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(self._episodes, f, ensure_ascii=False, indent=2)

    def add_episode(self, summary: str, tags: list[str] | None = None, outcome: str = "") -> None:
        episode = {
            "id": len(self._episodes) + 1,
            "timestamp": datetime.now().isoformat(),
            "summary": summary,
            "outcome": outcome,
            "tags": tags or [],
        }
        self._episodes.append(episode)
        self._save()

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """Keyword-based retrieval (case-insensitive substring match)."""
        q = query.lower()
        scored = []
        for ep in self._episodes:
            text = (ep.get("summary", "") + " " + ep.get("outcome", "") + " " + " ".join(ep.get("tags", []))).lower()
            score = sum(1 for word in q.split() if word in text)
            if score > 0:
                scored.append((score, ep))
        scored.sort(key=lambda x: -x[0])
        return [ep for _, ep in scored[:top_k]]

    def get_recent(self, n: int = 3) -> list[dict]:
        return self._episodes[-n:]

    def delete_episode(self, episode_id: int) -> None:
        """Right-to-deletion support."""
        self._episodes = [e for e in self._episodes if e.get("id") != episode_id]
        self._save()

    def clear(self) -> None:
        self._episodes.clear()
        self._save()

    def __repr__(self) -> str:
        return f"EpisodicMemory(episodes={len(self._episodes)})"


# ---------------------------------------------------------------------------
# 4. Semantic Memory  (ChromaDB + sentence-transformers)
# ---------------------------------------------------------------------------

class SemanticMemory:
    """
    Stores FAQ / knowledge chunks in a ChromaDB vector store.
    Uses sentence-transformers for local embeddings (no API key needed).
    """

    def __init__(self, db_path: str = "data/chroma_db", collection_name: str = "knowledge"):
        self._ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        self._client = chromadb.PersistentClient(path=db_path)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            embedding_function=self._ef,
        )

    def add_document(self, doc_id: str, text: str, metadata: dict | None = None) -> None:
        self._collection.upsert(
            ids=[doc_id],
            documents=[text],
            metadatas=[metadata or {}],
        )

    def search(self, query: str, top_k: int = 3) -> list[str]:
        results = self._collection.query(
            query_texts=[query],
            n_results=min(top_k, self._collection.count() or 1),
        )
        docs = results.get("documents", [[]])[0]
        return docs

    def delete_document(self, doc_id: str) -> None:
        """Right-to-deletion: remove a specific knowledge chunk."""
        self._collection.delete(ids=[doc_id])

    def count(self) -> int:
        return self._collection.count()

    def __repr__(self) -> str:
        return f"SemanticMemory(docs={self.count()})"
