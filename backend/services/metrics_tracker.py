"""
Singleton metrics tracker with thread-safe async counters.

Tracks message volume, classification distribution, escalation rate,
RAG usage, and estimated DeepSeek LLM costs.
"""

from __future__ import annotations

import asyncio
from typing import Optional

from models.schemas import MetricsResponse


# DeepSeek pricing (USD per 1 million tokens)
_DEEPSEEK_INPUT_COST_PER_M = 0.14   # $0.14 / 1M input tokens
_DEEPSEEK_OUTPUT_COST_PER_M = 0.28  # $0.28 / 1M output tokens


class MetricsTracker:
    """Singleton that accumulates operational metrics in memory."""

    _instance: Optional["MetricsTracker"] = None
    _lock_cls = asyncio.Lock  # class-level; instance lock created in __init__

    def __new__(cls) -> "MetricsTracker":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        self._lock = asyncio.Lock()

        # Counters
        self.total_messages: int = 0
        self.messages_per_channel: dict[str, int] = {}
        self.classification_distribution: dict[str, int] = {}
        self.priority_distribution: dict[str, int] = {}
        self.total_rag_queries: int = 0
        self.total_input_tokens: int = 0
        self.total_output_tokens: int = 0
        self.confidence_sum: float = 0.0
        self.confidence_count: int = 0

    # ------------------------------------------------------------------
    # Recording helpers
    # ------------------------------------------------------------------

    async def record_classification(
        self, channel: str, category: str, priority: str
    ) -> None:
        """Record a classification event."""
        async with self._lock:
            self.total_messages += 1
            self.messages_per_channel[channel] = (
                self.messages_per_channel.get(channel, 0) + 1
            )
            self.classification_distribution[category] = (
                self.classification_distribution.get(category, 0) + 1
            )
            self.priority_distribution[priority] = (
                self.priority_distribution.get(priority, 0) + 1
            )

    async def record_rag_query(self, confidence: float) -> None:
        """Record a RAG query with its confidence score."""
        async with self._lock:
            self.total_rag_queries += 1
            self.confidence_sum += confidence
            self.confidence_count += 1

    async def record_token_usage(
        self, input_tokens: int = 0, output_tokens: int = 0
    ) -> None:
        """Accumulate token counts for cost estimation."""
        async with self._lock:
            self.total_input_tokens += input_tokens
            self.total_output_tokens += output_tokens

    # ------------------------------------------------------------------
    # Computed properties
    # ------------------------------------------------------------------

    def _escalation_rate(self) -> float:
        """Percentage of HIGH-priority messages."""
        if self.total_messages == 0:
            return 0.0
        high = self.priority_distribution.get("HIGH", 0)
        return round((high / self.total_messages) * 100, 2)

    def _estimated_cost(self) -> float:
        """Estimated cost in USD based on accumulated token usage."""
        input_cost = (self.total_input_tokens / 1_000_000) * _DEEPSEEK_INPUT_COST_PER_M
        output_cost = (
            (self.total_output_tokens / 1_000_000) * _DEEPSEEK_OUTPUT_COST_PER_M
        )
        return round(input_cost + output_cost, 6)

    def _avg_confidence(self) -> float:
        if self.confidence_count == 0:
            return 0.0
        return round(self.confidence_sum / self.confidence_count, 4)

    # ------------------------------------------------------------------
    # Snapshot & reset
    # ------------------------------------------------------------------

    async def snapshot(self) -> MetricsResponse:
        """Return a point-in-time snapshot of all metrics."""
        async with self._lock:
            return MetricsResponse(
                total_messages=self.total_messages,
                messages_per_channel=dict(self.messages_per_channel),
                classification_distribution=dict(self.classification_distribution),
                priority_distribution=dict(self.priority_distribution),
                escalation_rate=self._escalation_rate(),
                total_rag_queries=self.total_rag_queries,
                estimated_cost_usd=self._estimated_cost(),
                avg_confidence=self._avg_confidence(),
            )

    async def reset(self) -> None:
        """Reset all counters to zero."""
        async with self._lock:
            self.total_messages = 0
            self.messages_per_channel.clear()
            self.classification_distribution.clear()
            self.priority_distribution.clear()
            self.total_rag_queries = 0
            self.total_input_tokens = 0
            self.total_output_tokens = 0
            self.confidence_sum = 0.0
            self.confidence_count = 0
