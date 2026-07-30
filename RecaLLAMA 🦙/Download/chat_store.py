"""
chat_store.py

Saves and loads past conversations, the way ChatGPT/Claude keep a sidebar of
your chat history. Everything lives in one local JSON file (conversations.json)
- no database needed for a project this size.

Each conversation looks like:
{
  "a1b2c3d4": {
    "id": "a1b2c3d4",
    "title": "What is a list comprehension?",
    "created_at": "2026-07-25T10:03:00",
    "updated_at": "2026-07-25T10:07:12",
    "messages": [
        {"role": "user", "content": "..."},
        {"role": "assistant", "content": "..."}
    ]
  },
  ...
}
"""

import json
import os
import uuid
from datetime import datetime

DEFAULT_STORE_PATH = "conversations.json"
TITLE_MAX_LENGTH = 48


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _make_title(first_message: str) -> str:
    """
    Turn a user's first message into a short chat title, the same way
    ChatGPT/Claude title a new conversation from its opening message.
    """
    title = " ".join(first_message.split())  # collapse newlines/extra spaces
    if len(title) > TITLE_MAX_LENGTH:
        title = title[:TITLE_MAX_LENGTH].rstrip() + "..."
    return title or "Untitled chat"


class ChatStore:
    def __init__(self, path: str = DEFAULT_STORE_PATH):
        self.path = path
        self.data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                return {}
        return {}

    def save(self) -> None:
        with open(self.path, "w") as f:
            json.dump(self.data, f, indent=2)

    # --- Creating and updating conversations ---

    def create_conversation(self, first_message: str) -> str:
        """Start a new conversation, titled from its first message. Returns the new conversation's id."""
        conv_id = uuid.uuid4().hex[:8]
        timestamp = _now()
        self.data[conv_id] = {
            "id": conv_id,
            "title": _make_title(first_message),
            "created_at": timestamp,
            "updated_at": timestamp,
            "messages": [],
        }
        self.save()
        return conv_id

    def update_messages(self, conv_id: str, messages: list[dict]) -> None:
        """Overwrite a conversation's message list (called after every new message)."""
        if conv_id not in self.data:
            return
        self.data[conv_id]["messages"] = messages
        self.data[conv_id]["updated_at"] = _now()
        self.save()

    def rename_conversation(self, conv_id: str, new_title: str) -> None:
        if conv_id in self.data:
            self.data[conv_id]["title"] = new_title.strip() or "Untitled chat"
            self.save()

    def delete_conversation(self, conv_id: str) -> None:
        if conv_id in self.data:
            del self.data[conv_id]
            self.save()

    # --- Reading conversations back ---

    def get_messages(self, conv_id: str) -> list[dict]:
        return self.data.get(conv_id, {}).get("messages", [])

    def list_conversations(self) -> list[dict]:
        """
        Return conversation summaries (id, title, updated_at), most recently
        updated first - exactly the order a chat sidebar should show them in.
        """
        conversations = list(self.data.values())
        conversations.sort(key=lambda c: c["updated_at"], reverse=True)
        return conversations
