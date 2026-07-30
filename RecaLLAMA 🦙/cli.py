"""
cli.py

Terminal version of RecaLLAMA - for when you just want to ask a quick
question without opening a browser. Tracks the same learning profile as
app.py (they share profile.json), and saves conversations to the same
conversations.json, so switching between the two never loses any history.

Run with:
    python cli.py
    python cli.py --model llama3.2

Commands while running:
    new        - start a fresh conversation (auto-saved once you ask something)
    list       - show your saved conversations
    load <n>   - resume a saved conversation by its number from 'list'
    profile    - show your current learning profile
    good       - mark the last answer's topics as "understood well"
    bad        - mark the last answer's topics as "still confused"
    exit       - quit
"""

import argparse
from tutor import TechnicalTutor
from learner_profile import LearnerProfile
from chat_store import ChatStore


def print_profile(profile: LearnerProfile) -> None:
    if not profile.data["topics"]:
        print("(no topics tracked yet)\n")
        return
    print(f"\n{profile.data['total_questions']} question(s) tracked so far.")
    for label, topics in [
        ("Strengths", profile.strengths()),
        ("In progress", profile.in_progress()),
        ("Still building", profile.weaknesses()),
    ]:
        if topics:
            print(f"  {label}: " + ", ".join(f"{t} ({m}/100)" for t, m in topics))
    print()


def print_conversations(chat_store: ChatStore) -> list[dict]:
    conversations = chat_store.list_conversations()
    if not conversations:
        print("(no saved conversations yet)\n")
        return conversations
    print()
    for i, conv in enumerate(conversations, start=1):
        print(f"  {i}. {conv['title']}  (last updated {conv['updated_at']})")
    print()
    return conversations


def main():
    parser = argparse.ArgumentParser(description="RecaLLAMA - a technical tutor that remembers what you know.")
    parser.add_argument(
        "--model", default="llama3.2",
        help="Ollama model to use (must already be pulled). Default: llama3.2",
    )
    args = parser.parse_args()

    tutor = TechnicalTutor(model=args.model)
    profile = LearnerProfile()
    chat_store = ChatStore()

    history = []
    last_topics = []
    active_conversation_id = None
    last_listed_conversations = []

    print(f"🦙 RecaLLAMA (model: {args.model})")
    print("Ask a question, or type 'new', 'list', 'load <n>', 'profile', 'good', 'bad', or 'exit'.\n")

    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not question:
            continue
        low = question.lower()

        if low in {"exit", "quit"}:
            print("Bye!")
            break
        if low == "new":
            history = []
            active_conversation_id = None
            last_topics = []
            print("(started a new conversation - your learning profile is untouched)\n")
            continue
        if low == "list":
            last_listed_conversations = print_conversations(chat_store)
            continue
        if low.startswith("load "):
            try:
                index = int(low.split(maxsplit=1)[1]) - 1
                conv = last_listed_conversations[index]
            except (ValueError, IndexError):
                print("(couldn't find that conversation - run 'list' first, then 'load <number>')\n")
                continue
            active_conversation_id = conv["id"]
            history = chat_store.get_messages(active_conversation_id)
            last_topics = []
            print(f"(resumed: {conv['title']})\n")
            continue
        if low == "profile":
            print_profile(profile)
            continue
        if low == "good":
            if last_topics:
                profile.adjust_topics(last_topics, +15)
                print(f"(marked as understood: {', '.join(last_topics)})\n")
            else:
                print("(no recent topics to mark yet)\n")
            continue
        if low == "bad":
            if last_topics:
                profile.adjust_topics(last_topics, -15)
                print(f"(marked as still confusing: {', '.join(last_topics)})\n")
            else:
                print("(no recent topics to mark yet)\n")
            continue

        profile_summary = profile.summary_text()

        if active_conversation_id is None:
            active_conversation_id = chat_store.create_conversation(question)

        print("Tutor: ", end="", flush=True)
        answer = ""
        try:
            for chunk in tutor.ask_stream(question, history=history, profile_summary=profile_summary):
                print(chunk, end="", flush=True)
                answer += chunk
        except Exception as e:
            answer = (
                f"\n⚠️ Couldn't reach Ollama. Is it running? (`ollama serve`), "
                f"and is `{args.model}` pulled? Error: {e}"
            )
            print(answer)
        print("\n")

        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": answer})
        chat_store.update_messages(active_conversation_id, history)

        last_topics = tutor.update_profile_from_interaction(question, answer, profile)
        if last_topics:
            print(f"(tracked topics: {', '.join(last_topics)} - type 'good' or 'bad' to correct)\n")


if __name__ == "__main__":
    main()
