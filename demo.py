"""
demo.py
=======
Interactive CLI demo for the Multi-Memory Agent.
Run: python demo.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "memory_agent"))

from langgraph_agent import add_knowledge, chat, get_profile, get_recent_episodes, reset_short_term

SEED = [
    ("faq_docker_001",
     "Khi kết nối các container Docker, hãy dùng service name thay vì localhost.",
     {"topic": "docker"}),
    ("faq_api_001",
     "API endpoint /v1/chat/completions yêu cầu header Authorization: Bearer <token>.",
     {"topic": "api"}),
]

if __name__ == "__main__":
    print("=" * 55)
    print("  Lab #17 — Multi-Memory Agent  (type 'quit' to exit)")
    print("=" * 55)
    for doc_id, text, meta in SEED:
        add_knowledge(doc_id, text, meta)

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            break
        if user_input.lower() == "/profile":
            print("Profile:", get_profile())
            continue
        if user_input.lower() == "/episodes":
            for ep in get_recent_episodes():
                print(f"  [{ep['timestamp'][:10]}] {ep['summary'][:60]}")
            continue
        if user_input.lower() == "/reset":
            reset_short_term()
            print("Short-term memory cleared.")
            continue

        response = chat(user_input)
        print(f"\nAgent: {response}")
