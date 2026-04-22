"""
Per-user conversation memory backed by an in-memory dictionary.

Stores the last N exchanges (human + AI) per user_id so the RAG chain
has conversational context.  A production deployment would swap this for
Redis or another persistent store.
"""

from __future__ import annotations

import os
from collections import defaultdict

from langchain_core.messages import AIMessage, HumanMessage, BaseMessage

# Maximum number of *exchanges* (human+AI pairs) to keep per user
_MAX_HISTORY = int(os.environ.get("MAX_CONVERSATION_HISTORY", "10"))

# In-memory store: user_id -> list of BaseMessage
_store: dict[str, list[BaseMessage]] = defaultdict(list)


def get_memory(user_id: str) -> list[BaseMessage]:
    """Return the conversation history for a user (most recent N exchanges)."""
    messages = _store.get(user_id, [])
    # Each exchange is 2 messages (human + ai), so keep last N*2
    max_msgs = _MAX_HISTORY * 2
    return messages[-max_msgs:]


def save_to_memory(user_id: str, human_text: str, ai_text: str) -> None:
    """Append one exchange to the user's conversation history."""
    _store[user_id].append(HumanMessage(content=human_text))
    _store[user_id].append(AIMessage(content=ai_text))

    # Trim to max
    max_msgs = _MAX_HISTORY * 2
    if len(_store[user_id]) > max_msgs:
        _store[user_id] = _store[user_id][-max_msgs:]


def clear_memory(user_id: str) -> None:
    """Clear conversation history for a specific user."""
    _store.pop(user_id, None)


def clear_all_memory() -> None:
    """Clear conversation history for all users."""
    _store.clear()
