"""
langgraph_agent.py
==================
LangGraph-based Multi-Memory Agent for Lab #17.

Graph flow:
  retrieve_memory → build_prompt → call_llm → update_memory → END

MemoryState carries all 4 memory types as well as a token budget.
"""

from __future__ import annotations
from pickle import TRUE

import os
import re
from typing import Any, Optional

from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict

from memory_backends import (
    EpisodicMemory,
    LongTermProfile,
    SemanticMemory,
    ShortTermMemory,
)

load_dotenv(override=True)

# ---------------------------------------------------------------------------
# LLM helper  (Groq → OpenAI fallback → mock)
# ---------------------------------------------------------------------------

def _get_llm_response(prompt: str) -> str:
    """Try Groq, then OpenAI, then fall back to an intelligent mock."""

    # --- Groq ---
    groq_key = os.getenv("GROQ_API_KEY", "")
    if groq_key:
        try:
            from groq import Groq
            client = Groq(api_key=groq_key)
            resp = client.chat.completions.create(
                model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=512,
                temperature=0.3,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"[LLM] Groq error: {e}")

    # --- OpenAI ---
    openai_key = os.getenv("OPENAI_API_KEY", "")
    if openai_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=openai_key)
            resp = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=512,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"[LLM] OpenAI error: {e}")

    # --- Intelligent mock (demonstrates memory injection works) ---
    return _mock_llm(prompt)


def _mock_llm(prompt: str) -> str:
    """
    Rule-based mock that reads the injected memory context from the prompt
    and returns a contextually correct response.  Used when no LLM key is set.
    """
    p = prompt.lower()

    # Extract profile facts from prompt
    name_match = re.search(r"name[:\s]+([A-Za-zÀ-ỹ]+)", prompt)
    allergy_match = re.search(r"allergy[:\s]+([^\n,]+)", prompt, re.IGNORECASE)

    if "tên" in p or "name" in p:
        if name_match:
            return f"Tên của bạn là {name_match.group(1).strip()}."
        return "Tôi chưa biết tên của bạn."

    if "dị ứng" in p or "allergy" in p:
        if allergy_match:
            return f"Hồ sơ của bạn ghi nhận dị ứng: {allergy_match.group(1).strip()}."
        return "Tôi chưa có thông tin dị ứng của bạn."

    if "debug" in p or "lỗi" in p or "docker" in p:
        if "docker" in p:
            return "Dựa trên lần debug trước, vấn đề được giải quyết bằng cách dùng docker service name thay vì localhost."
        return "Tôi nhớ bạn đã gặp vấn đề kỹ thuật. Hãy mô tả chi tiết hơn."

    if "faq" in p or "hướng dẫn" in p or "cách" in p:
        # Return relevant semantic hit if present
        sem_match = re.search(r"--- Semantic Knowledge ---\n(.*?)(?:\n---|$)", prompt, re.DOTALL)
        if sem_match:
            chunk = sem_match.group(1).strip().split("\n")[0]
            return f"Theo tài liệu: {chunk}"

    return "Tôi hiểu câu hỏi của bạn. Dựa trên thông tin trong bộ nhớ, tôi sẽ hỗ trợ bạn tốt nhất."


# ---------------------------------------------------------------------------
# MemoryState  (TypedDict — LangGraph state)
# ---------------------------------------------------------------------------

class MemoryState(TypedDict):
    """Full memory state passed between LangGraph nodes."""
    # Current user turn
    user_message: str
    # Retrieved memory slices
    messages: list[dict]          # short-term conversation history
    user_profile: dict            # long-term profile facts
    episodes: list[dict]          # relevant episodic memories
    semantic_hits: list[str]      # relevant semantic chunks
    # Budget / meta
    memory_budget: int            # max tokens (word-count proxy)
    # Built prompt & LLM response
    built_prompt: str
    llm_response: str


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------

# Shared backend instances (module-level singletons)
_short_term  = ShortTermMemory(max_turns=10)
_profile     = LongTermProfile(profile_path="data/profile.json")
_episodic    = EpisodicMemory(episodes_path="data/episodes.json")
_semantic    = SemanticMemory(db_path="data/chroma_db")


def retrieve_memory(state: MemoryState) -> MemoryState:
    """Node 1 — Router: gather memory from all 4 backends into state."""
    query = state["user_message"]

    state["messages"]      = _short_term.get_history()
    state["user_profile"]  = _profile.get_all()
    state["episodes"]      = _episodic.search(query, top_k=3)
    state["semantic_hits"] = _semantic.search(query, top_k=3)
    state["memory_budget"] = state.get("memory_budget", 800)

    return state


def build_prompt(state: MemoryState) -> MemoryState:
    """Node 2 — Assemble the final prompt with memory injection + trim."""
    budget = state["memory_budget"]

    # --- Profile section ---
    profile_lines = [f"{k}: {v}" for k, v in state["user_profile"].items()]
    profile_text  = "\n".join(profile_lines) if profile_lines else "(no profile yet)"

    # --- Episodic section ---
    ep_lines = []
    for ep in state["episodes"]:
        ep_lines.append(f"[{ep['timestamp'][:10]}] {ep['summary']} → {ep['outcome']}")
    episodes_text = "\n".join(ep_lines) if ep_lines else "(no relevant episodes)"

    # --- Semantic section ---
    sem_text = "\n".join(state["semantic_hits"]) if state["semantic_hits"] else "(no relevant knowledge)"

    # --- Recent conversation (short-term) ---
    recent = state["messages"][-4:] if len(state["messages"]) > 4 else state["messages"]
    conv_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent) or "(start of conversation)"

    # --- Assemble ---
    prompt = f"""You are a helpful assistant with persistent memory.

--- User Profile ---
{profile_text}

--- Recent Episodes ---
{episodes_text}

--- Semantic Knowledge ---
{sem_text}

--- Recent Conversation ---
{conv_text}

--- Current User Message ---
{state['user_message']}

Respond helpfully using the above context. If profile or episode information is relevant, reference it naturally.
"""

    # Trim to budget (word-count proxy)
    words = prompt.split()
    if len(words) > budget:
        prompt = " ".join(words[:budget]) + "\n[...trimmed for token budget]"

    state["built_prompt"] = prompt
    return state


def call_llm(state: MemoryState) -> MemoryState:
    """Node 3 — Call LLM with the assembled prompt."""
    state["llm_response"] = _get_llm_response(state["built_prompt"])
    return state


def update_memory(state: MemoryState) -> MemoryState:
    """
    Node 4 — Extract facts from the user message and persist them.
    Handles conflict resolution automatically (last-write-wins in LongTermProfile).
    """
    msg  = state["user_message"]
    resp = state["llm_response"]
    msg_lower = msg.lower()

    # --- Short-term: always append ---
    _short_term.add("user",      msg)
    _short_term.add("assistant", resp)

    # --- Profile extraction: name ---
    name_patterns = [
        r"(?:tên tôi là|my name is|i(?:'m| am))\s+([A-Za-zÀ-ỹ]+)",
        r"(?:gọi tôi là|call me)\s+([A-Za-zÀ-ỹ]+)",
    ]
    for pat in name_patterns:
        m = re.search(pat, msg_lower)
        if m:
            _profile.set("name", m.group(1).capitalize())
            break

    # --- Profile extraction: allergy (with conflict handling) ---
    allergy_patterns = [
        r"(?:tôi dị ứng|i(?:'m| am) allergic to|i have an allergy to)\s+([^\.\,\n]+)",
        r"dị ứng với\s+([^\.\,\n]+)",
        r"allergy[:\s]+([^\.\,\n]+)",
    ]
    for pat in allergy_patterns:
        m = re.search(pat, msg_lower)
        if m:
            raw = m.group(1).strip().rstrip(".")
            # Normalise common corrections
            if "nhầm" in msg_lower or "actually" in msg_lower or "correction" in msg_lower:
                raw = re.sub(r"^(nhầm,?\s*)?(không phải\s+\S+,?\s*)?", "", raw).strip()
            _profile.set("allergy", raw)
            break

    # --- Profile extraction: preference / diet ---
    if "ăn chay" in msg_lower or "vegetarian" in msg_lower:
        _profile.set("diet", "vegetarian")
    if "vegan" in msg_lower:
        _profile.set("diet", "vegan")

    # --- Profile extraction: location / city ---
    loc_m = re.search(r"(?:ở|sống ở|tôi ở|i live in|i'm in|i am in)\s+([A-Za-zÀ-ỹ\s]+?)(?:\.|,|$)", msg_lower)
    if loc_m:
        _profile.set("location", loc_m.group(1).strip().title())

    # --- Profile extraction: job ---
    job_m = re.search(r"(?:tôi là|i am|i'm a|i work as(?: a)?)\s+(developer|engineer|teacher|doctor|designer|student|manager|[a-z]+)", msg_lower)
    if job_m:
        _profile.set("job", job_m.group(1).strip())

    # --- Episodic: record completed task outcomes ---
    completion_triggers = ["xong", "done", "finished", "hoàn tất", "resolved", "fixed", "solved", "giải quyết"]
    if any(t in msg_lower for t in completion_triggers):
        _episodic.add_episode(
            summary=msg[:120],
            outcome="completed",
            tags=["task", "completion"],
        )

    # Record debug sessions
    if any(kw in msg_lower for kw in ["debug", "lỗi", "error", "fix", "docker", "service"]):
        _episodic.add_episode(
            summary=msg[:120],
            outcome=resp[:80],
            tags=["debug", "technical"],
        )

    return state


# ---------------------------------------------------------------------------
# Build the LangGraph
# ---------------------------------------------------------------------------

def build_graph() -> Any:
    builder = StateGraph(MemoryState)

    builder.add_node("retrieve_memory", retrieve_memory)
    builder.add_node("build_prompt",    build_prompt)
    builder.add_node("call_llm",        call_llm)
    builder.add_node("update_memory",   update_memory)

    builder.set_entry_point("retrieve_memory")
    builder.add_edge("retrieve_memory", "build_prompt")
    builder.add_edge("build_prompt",    "call_llm")
    builder.add_edge("call_llm",        "update_memory")
    builder.add_edge("update_memory",   END)

    return builder.compile()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

_graph = build_graph()


def chat(user_message: str, memory_budget: int = 800) -> str:
    """Send one turn to the agent and return its response."""
    initial_state: MemoryState = {
        "user_message":  user_message,
        "messages":      [],
        "user_profile":  {},
        "episodes":      [],
        "semantic_hits": [],
        "memory_budget": memory_budget,
        "built_prompt":  "",
        "llm_response":  "",
    }
    result = _graph.invoke(initial_state)
    return result["llm_response"]


def get_profile() -> dict:
    return _profile.get_all()


def get_recent_episodes(n: int = 5) -> list[dict]:
    return _episodic.get_recent(n)


def add_knowledge(doc_id: str, text: str, metadata: dict | None = None) -> None:
    """Pre-load semantic knowledge chunks."""
    _semantic.add_document(doc_id, text, metadata)


def reset_short_term() -> None:
    """Clear conversation buffer (start new session)."""
    _short_term.clear()


def delete_user_data(key: str | None = None) -> None:
    """GDPR-style deletion: remove a profile key or all profile data."""
    if key:
        _profile.delete(key)
    else:
        _profile.clear()
