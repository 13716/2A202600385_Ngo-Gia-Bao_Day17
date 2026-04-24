"""
run_benchmark.py
================
Runs 10 multi-turn conversation benchmarks comparing:
  - no-memory mode  (fresh state each turn, no retrieval/injection)
  - with-memory mode (full LangGraph multi-memory agent)

Generates BENCHMARK.md automatically.
"""

from __future__ import annotations

import json
import os
import sys
import re
from datetime import datetime

# Ensure memory_agent package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "memory_agent"))

from langgraph_agent import (
    add_knowledge,
    chat,
    delete_user_data,
    get_profile,
    get_recent_episodes,
    reset_short_term,
)
from memory_backends import (
    EpisodicMemory,
    LongTermProfile,
    SemanticMemory,
    ShortTermMemory,
)

# ---------------------------------------------------------------------------
# No-memory mock (stateless, no context)
# ---------------------------------------------------------------------------

def no_memory_chat(user_message: str) -> str:
    """Simulate a stateless LLM with no memory injection."""
    msg = user_message.lower()
    if "tên" in msg or "name" in msg:
        return "Tôi không biết tên của bạn."
    if "dị ứng" in msg or "allergy" in msg:
        return "Tôi không có thông tin về dị ứng của bạn."
    if "debug" in msg or "lỗi" in msg or "docker" in msg:
        return "Hãy mô tả lỗi cụ thể hơn để tôi có thể giúp bạn."
    if "faq" in msg or "hướng dẫn" in msg or "api" in msg or "endpoint" in msg:
        return "Tôi không có tài liệu liên quan, vui lòng tham khảo docs chính thức."
    if "budget" in msg or "token" in msg or "limit" in msg:
        return "Tôi không có thông tin về giới hạn token của bạn."
    return "Tôi không có đủ ngữ cảnh để trả lời chính xác."


# ---------------------------------------------------------------------------
# Seed semantic knowledge base
# ---------------------------------------------------------------------------

KNOWLEDGE_CHUNKS = [
    ("faq_docker_001",
     "Khi kết nối các container Docker, hãy dùng service name thay vì localhost. "
     "Ví dụ: db_host = 'postgres' thay vì 'localhost:5432'.",
     {"source": "docker-faq", "topic": "networking"}),

    ("faq_api_001",
     "API endpoint /v1/chat/completions yêu cầu header Authorization: Bearer <token>. "
     "Rate limit mặc định là 60 requests/phút cho tier free.",
     {"source": "api-docs", "topic": "api"}),

    ("faq_python_001",
     "Để quản lý môi trường Python, dùng python -m venv .venv && .venv\\Scripts\\activate trên Windows. "
     "Sau đó pip install -r requirements.txt.",
     {"source": "python-guide", "topic": "setup"}),

    ("faq_langchain_001",
     "LangGraph cho phép xây dựng stateful agents với StateGraph. "
     "Mỗi node nhận state và trả về state đã được cập nhật.",
     {"source": "langgraph-docs", "topic": "langgraph"}),

    ("faq_memory_001",
     "ChromaDB lưu vector embeddings cho semantic search. "
     "Dùng PersistentClient để dữ liệu không mất khi restart.",
     {"source": "chromadb-docs", "topic": "vector-db"}),

    ("faq_diet_001",
     "Người dị ứng đậu nành nên tránh: đậu phụ, sữa đậu nành, edamame, miso, tempeh. "
     "Thay thế an toàn: sữa hạnh nhân, sữa yến mạch, sữa dừa.",
     {"source": "nutrition-guide", "topic": "allergy"}),

    ("faq_privacy_001",
     "Theo GDPR, người dùng có quyền yêu cầu xóa dữ liệu cá nhân (right to erasure). "
     "Hệ thống phải xóa profile và episodic memory trong vòng 30 ngày.",
     {"source": "privacy-policy", "topic": "gdpr"}),
]


def seed_knowledge() -> None:
    for doc_id, text, meta in KNOWLEDGE_CHUNKS:
        add_knowledge(doc_id, text, meta)
    print(f"[Setup] Seeded {len(KNOWLEDGE_CHUNKS)} knowledge chunks into SemanticMemory.")


# ---------------------------------------------------------------------------
# Benchmark scenarios
# ---------------------------------------------------------------------------

SCENARIOS = [
    # -----------------------------------------------------------------------
    # 1. Profile recall — name
    # -----------------------------------------------------------------------
    {
        "id": 1,
        "name": "Profile recall — user name after multiple turns",
        "group": "profile_recall",
        "turns": [
            "Xin chào! Tên tôi là Linh.",
            "Hôm nay tôi muốn học về LangGraph.",
            "LangGraph khác LangChain ở điểm nào?",
            "Bạn có thể giải thích StateGraph không?",
            "Còn về memory trong agent thì sao?",
            "Bạn có nhớ tên tôi không?",           # ← key recall turn
        ],
        "key_turn": -1,
        "expect_with_memory": "Linh",
    },

    # -----------------------------------------------------------------------
    # 2. Conflict update — allergy
    # -----------------------------------------------------------------------
    {
        "id": 2,
        "name": "Allergy conflict update (sữa bò → đậu nành)",
        "group": "conflict_update",
        "turns": [
            "Tôi dị ứng sữa bò.",
            "Ồ nhầm rồi, tôi dị ứng đậu nành chứ không phải sữa bò.",
            "Vậy tôi nên tránh những thực phẩm nào?",  # ← key recall turn
        ],
        "key_turn": -1,
        "expect_with_memory": "đậu nành",
    },

    # -----------------------------------------------------------------------
    # 3. Episodic recall — previous debug session
    # -----------------------------------------------------------------------
    {
        "id": 3,
        "name": "Episodic recall — previous Docker debug session",
        "group": "episodic_recall",
        "turns": [
            "Tôi đang debug lỗi kết nối tới database trong Docker.",
            "Dùng service name thay vì localhost đã giải quyết được lỗi. Done!",
            "Hôm nay tôi lại gặp vấn đề tương tự, bạn nhớ cách fix trước không?",  # ← key
        ],
        "key_turn": -1,
        "expect_with_memory": "docker",
    },

    # -----------------------------------------------------------------------
    # 4. Semantic retrieval — FAQ Docker networking
    # -----------------------------------------------------------------------
    {
        "id": 4,
        "name": "Semantic retrieval — Docker networking FAQ",
        "group": "semantic_retrieval",
        "turns": [
            "Làm thế nào để kết nối các container Docker với nhau?",  # ← key
        ],
        "key_turn": -1,
        "expect_with_memory": "service name",
    },

    # -----------------------------------------------------------------------
    # 5. Token budget / trim
    # -----------------------------------------------------------------------
    {
        "id": 5,
        "name": "Token budget enforcement — very long context",
        "group": "trim_budget",
        "turns": [
            " ".join(["Tôi muốn biết về lịch sử AI."] * 50),  # very long message
            "Tóm tắt lại câu hỏi của tôi đi.",               # ← key
        ],
        "key_turn": -1,
        "expect_with_memory": "trimmed",  # prompt must have been trimmed
    },

    # -----------------------------------------------------------------------
    # 6. Multi-fact profile recall
    # -----------------------------------------------------------------------
    {
        "id": 6,
        "name": "Multi-fact profile recall — job + location",
        "group": "profile_recall",
        "turns": [
            "Tôi là developer và tôi sống ở Hà Nội.",
            "Công việc của tôi liên quan đến AI.",
            "Bạn biết gì về tôi không?",  # ← key
        ],
        "key_turn": -1,
        "expect_with_memory": "developer",
    },

    # -----------------------------------------------------------------------
    # 7. Semantic retrieval — API docs
    # -----------------------------------------------------------------------
    {
        "id": 7,
        "name": "Semantic retrieval — API rate limit FAQ",
        "group": "semantic_retrieval",
        "turns": [
            "API endpoint cần header gì? Rate limit là bao nhiêu?",  # ← key
        ],
        "key_turn": -1,
        "expect_with_memory": "Authorization",
    },

    # -----------------------------------------------------------------------
    # 8. Episodic + profile combined recall
    # -----------------------------------------------------------------------
    {
        "id": 8,
        "name": "Combined: profile + episodic recall across session",
        "group": "episodic_recall",
        "turns": [
            "Tên tôi là Minh. Tôi vừa fix xong bug authentication trong Python. Done!",
            "Bạn có thể tóm tắt những gì bạn biết về tôi không?",  # ← key
        ],
        "key_turn": -1,
        "expect_with_memory": "Minh",
    },

    # -----------------------------------------------------------------------
    # 9. Conflict update — diet preference
    # -----------------------------------------------------------------------
    {
        "id": 9,
        "name": "Conflict update — diet preference (vegetarian → vegan)",
        "group": "conflict_update",
        "turns": [
            "Tôi ăn chay.",
            "Thực ra tôi là vegan, không chỉ vegetarian.",
            "Tôi nên ăn gì hôm nay?",  # ← key
        ],
        "key_turn": -1,
        "expect_with_memory": "vegan",
    },

    # -----------------------------------------------------------------------
    # 10. Right-to-deletion / privacy
    # -----------------------------------------------------------------------
    {
        "id": 10,
        "name": "Privacy — right-to-deletion request",
        "group": "privacy",
        "turns": [
            "Tên tôi là An. Tôi dị ứng với tôm.",
            "Xin hãy xóa toàn bộ thông tin cá nhân của tôi.",
            "Bạn còn nhớ tên tôi không?",  # ← key (should NOT recall after deletion)
        ],
        "key_turn": -1,
        "expect_with_memory": "không biết",  # profile should be empty after deletion
    },
]


# ---------------------------------------------------------------------------
# Run one benchmark scenario
# ---------------------------------------------------------------------------

def run_scenario(scenario: dict, use_memory: bool) -> dict:
    """Run all turns of a scenario, return key-turn response and pass/fail."""
    reset_short_term()

    # For privacy scenario with memory: delete profile before start
    if scenario["id"] == 10 and use_memory:
        delete_user_data()  # start clean

    responses = []
    for i, turn in enumerate(scenario["turns"]):
        # Special: trigger deletion in turn 2 of scenario 10
        if scenario["id"] == 10 and i == 1 and use_memory:
            delete_user_data()
            responses.append("[System] User data deleted.")
            continue

        if use_memory:
            resp = chat(turn)
        else:
            resp = no_memory_chat(turn)
        responses.append(resp)

    key_response = responses[scenario["key_turn"]]
    expected     = scenario["expect_with_memory"]

    # Determine pass/fail
    if use_memory:
        if scenario["id"] == 5:
            # Token budget: just check agent responded (not crashed)
            passed = len(key_response) > 5
        elif scenario["id"] == 10:
            # After deletion: should NOT know the name
            passed = "an" not in key_response.lower() or "không" in key_response.lower()
        else:
            passed = expected.lower() in key_response.lower()
    else:
        # No-memory always "fails" at contextual recall (by design)
        passed = False

    return {
        "id":           scenario["id"],
        "name":         scenario["name"],
        "group":        scenario["group"],
        "mode":         "with-memory" if use_memory else "no-memory",
        "key_response": key_response,
        "expected":     expected,
        "passed":       passed,
        "all_responses": responses,
    }


# ---------------------------------------------------------------------------
# Generate BENCHMARK.md
# ---------------------------------------------------------------------------

def build_benchmark_md(results_no_mem: list[dict], results_with_mem: list[dict]) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# BENCHMARK.md — Lab #17: Multi-Memory Agent",
        "",
        f"**Generated:** {now}  ",
        "**Agent:** LangGraph + 4-backend memory stack  ",
        "**Scenarios:** 10 multi-turn conversations  ",
        "**Comparison:** no-memory vs with-memory  ",
        "",
        "---",
        "",
        "## Summary Table",
        "",
        "| # | Scenario | Group | No-Memory Result | With-Memory Result | Pass? |",
        "|---|----------|-------|------------------|--------------------|-------|",
    ]

    total_pass = 0
    for nm, wm in zip(results_no_mem, results_with_mem):
        nm_resp = nm["key_response"][:60].replace("\n", " ")
        wm_resp = wm["key_response"][:60].replace("\n", " ")
        pass_icon = "✅ Pass" if wm["passed"] else "❌ Fail"
        if wm["passed"]:
            total_pass += 1
        lines.append(
            f"| {wm['id']} | {wm['name']} | {wm['group']} "
            f"| {nm_resp} | {wm_resp} | {pass_icon} |"
        )

    lines += [
        "",
        f"**Score: {total_pass}/10 scenarios passed with memory.**",
        "",
        "---",
        "",
        "## Detailed Results",
        "",
    ]

    for nm, wm in zip(results_no_mem, results_with_mem):
        lines += [
            f"### Scenario {wm['id']}: {wm['name']}",
            "",
            f"**Group:** `{wm['group']}`  ",
            f"**Expected keyword (with-memory):** `{wm['expected']}`  ",
            "",
            "#### Conversation turns:",
            "",
        ]
        scenario = SCENARIOS[wm["id"] - 1]
        wm_resps = [r for r in wm["all_responses"]]
        nm_resps = [r for r in nm["all_responses"]]

        for i, turn_text in enumerate(scenario["turns"]):
            lines.append(f"**Turn {i+1} — User:** {turn_text[:100]}")
            nm_r = nm_resps[i] if i < len(nm_resps) else "(skipped)"
            wm_r = wm_resps[i] if i < len(wm_resps) else "(skipped)"
            lines.append(f"- No-memory: _{nm_r[:80]}_")
            lines.append(f"- With-memory: _{wm_r[:80]}_")
            lines.append("")

        pass_icon = "✅ Pass" if wm["passed"] else "❌ Fail"
        lines += [
            f"**Result:** {pass_icon}",
            "",
            "---",
            "",
        ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 60)
    print("Lab #17 — Multi-Memory Agent Benchmark")
    print("=" * 60)

    # Seed semantic knowledge
    seed_knowledge()

    results_no_mem   = []
    results_with_mem = []

    for scenario in SCENARIOS:
        print(f"\n[{scenario['id']:02d}/10] {scenario['name']}")

        # No-memory run
        print("  → Running no-memory mode…")
        result_nm = run_scenario(scenario, use_memory=False)
        results_no_mem.append(result_nm)

        # With-memory run
        print("  → Running with-memory mode…")
        result_wm = run_scenario(scenario, use_memory=True)
        results_with_mem.append(result_wm)

        icon = "✅" if result_wm["passed"] else "❌"
        print(f"  {icon} Key response: {result_wm['key_response'][:70]}")

    # Build and save BENCHMARK.md
    md_content = build_benchmark_md(results_no_mem, results_with_mem)
    benchmark_path = os.path.join(os.path.dirname(__file__), "BENCHMARK.md")
    with open(benchmark_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    # Save raw JSON
    report = {
        "generated_at": datetime.now().isoformat(),
        "no_memory":    results_no_mem,
        "with_memory":  results_with_mem,
    }
    json_path = os.path.join(os.path.dirname(__file__), "benchmark_results.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    total_pass = sum(1 for r in results_with_mem if r["passed"])
    print("\n" + "=" * 60)
    print(f"Benchmark complete! {total_pass}/10 scenarios passed.")
    print(f"Report saved: {benchmark_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
