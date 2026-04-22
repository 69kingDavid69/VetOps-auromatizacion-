"""
Conversation memory manager for the veterinary clinic AI assistant.

Stores per-user conversation history in Redis (with automatic fallback
to an in-memory dictionary when Redis is unavailable).

Each conversation is kept as a JSON-encoded Redis list keyed by
``conversation:{user_id}`` with a configurable TTL (default 24 h)
and a maximum of 20 messages (oldest are trimmed automatically).
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional

import redis

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
REDIS_URL: str = os.environ.get("REDIS_URL", "redis://redis:6379/0")
CONVERSATION_TTL: int = int(os.environ.get("CONVERSATION_TTL", str(60 * 60 * 24)))  # 24 h
MAX_MESSAGES: int = int(os.environ.get("CONVERSATION_MAX_MESSAGES", "20"))
KEY_PREFIX: str = "conversation"


def _redis_key(user_id: str) -> str:
    """Build the Redis key for a given user."""
    return f"{KEY_PREFIX}:{user_id}"


class ConversationMemoryManager:
    """
    Manages per-user conversation history backed by Redis.

    If Redis is unreachable at construction time (or at any point during
    runtime), the manager transparently falls back to a process-local
    Python ``dict`` so the rest of the application is never blocked.
    """

    def __init__(self, redis_url: Optional[str] = None) -> None:
        self._redis_url = redis_url or REDIS_URL
        self._redis: Optional[redis.Redis] = None
        self._fallback: Dict[str, List[Dict[str, Any]]] = {}
        self._using_fallback: bool = False

        self._connect_redis()

    # ------------------------------------------------------------------
    # Redis connection
    # ------------------------------------------------------------------

    def _connect_redis(self) -> None:
        """Try to establish a connection to Redis."""
        try:
            self._redis = redis.Redis.from_url(
                self._redis_url,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
            )
            # Validate connectivity immediately
            self._redis.ping()
            self._using_fallback = False
            print(f"[MemoryManager] Conectado a Redis en {self._redis_url}")
        except Exception as exc:
            print(
                f"[MemoryManager] No se pudo conectar a Redis "
                f"({self._redis_url}): {exc}"
            )
            print("[MemoryManager] Usando almacenamiento en memoria (fallback).")
            self._redis = None
            self._using_fallback = True

    def _ensure_redis(self) -> bool:
        """Return True if Redis is available (reconnect if needed)."""
        if self._redis is not None and not self._using_fallback:
            try:
                self._redis.ping()
                return True
            except Exception:
                print("[MemoryManager] Redis desconectado, intentando reconectar...")
                self._connect_redis()
        elif self._using_fallback:
            # Periodically retry connection (cheap check)
            self._connect_redis()
        return not self._using_fallback

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_message(self, user_id: str, role: str, content: str) -> None:
        """
        Append a message to the user's conversation history.

        Parameters
        ----------
        user_id : str
            Unique user / client identifier.
        role : str
            ``"user"`` or ``"assistant"``.
        content : str
            The message text.
        """
        message: Dict[str, Any] = {
            "role": role,
            "content": content,
            "timestamp": time.time(),
        }

        if self._ensure_redis():
            try:
                key = _redis_key(user_id)
                self._redis.rpush(key, json.dumps(message, ensure_ascii=False))  # type: ignore[union-attr]
                # Trim to keep only the latest MAX_MESSAGES entries
                self._redis.ltrim(key, -MAX_MESSAGES, -1)  # type: ignore[union-attr]
                # Reset TTL on every new message
                self._redis.expire(key, CONVERSATION_TTL)  # type: ignore[union-attr]
                return
            except Exception as exc:
                print(f"[MemoryManager] Error Redis en add_message: {exc}")
                self._using_fallback = True

        # Fallback
        if user_id not in self._fallback:
            self._fallback[user_id] = []
        self._fallback[user_id].append(message)
        # Trim oldest
        if len(self._fallback[user_id]) > MAX_MESSAGES:
            self._fallback[user_id] = self._fallback[user_id][-MAX_MESSAGES:]

    def get_history(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve the full conversation history for a user.

        Returns
        -------
        list[dict]
            Each dict has keys ``role``, ``content``, ``timestamp``.
        """
        if self._ensure_redis():
            try:
                key = _redis_key(user_id)
                raw_messages = self._redis.lrange(key, 0, -1)  # type: ignore[union-attr]
                return [json.loads(msg) for msg in raw_messages]
            except Exception as exc:
                print(f"[MemoryManager] Error Redis en get_history: {exc}")
                self._using_fallback = True

        # Fallback
        return list(self._fallback.get(user_id, []))

    def clear_history(self, user_id: str) -> None:
        """Delete the conversation history for a user."""
        if self._ensure_redis():
            try:
                self._redis.delete(_redis_key(user_id))  # type: ignore[union-attr]
            except Exception as exc:
                print(f"[MemoryManager] Error Redis en clear_history: {exc}")
                self._using_fallback = True

        # Always clear fallback as well (might have stale data)
        self._fallback.pop(user_id, None)

    def get_context_string(self, user_id: str) -> str:
        """
        Build a human-readable conversation context string suitable for
        injection into an LLM prompt.

        Format::

            Usuario: Hola, tengo una pregunta.
            Asistente: ¡Claro! ¿En qué puedo ayudarte?
            ...

        Returns an empty string when there is no history.
        """
        history = self.get_history(user_id)
        if not history:
            return ""

        role_labels = {
            "user": "Usuario",
            "assistant": "Asistente",
            "system": "Sistema",
        }

        lines: List[str] = []
        for msg in history:
            label = role_labels.get(msg["role"], msg["role"].capitalize())
            lines.append(f"{label}: {msg['content']}")

        return "\n".join(lines)
