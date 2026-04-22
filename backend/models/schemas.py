"""
Pydantic schemas for the Veterinary Clinic Intelligent Operations Center.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class CategoryEnum(str, Enum):
    """Triage categories for incoming veterinary messages."""
    URGENCIA = "URGENCIA"
    AGENDAMIENTO = "AGENDAMIENTO"
    CONSULTA = "CONSULTA"
    SEGUIMIENTO = "SEGUIMIENTO"
    ADMINISTRATIVA = "ADMINISTRATIVA"


class PriorityEnum(str, Enum):
    """Priority levels assigned during classification."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class IncomingMessage(BaseModel):
    """Payload received from any communication channel (WhatsApp, web, etc.)."""
    user_id: str = Field(..., description="Unique identifier of the user/client")
    channel: str = Field(..., description="Origin channel (whatsapp, web, email, phone)")
    message: str = Field(..., description="Raw message text from the user")
    timestamp: str = Field(..., description="ISO-8601 timestamp of the message")


class ClassificationResult(BaseModel):
    """Structured output returned by the classification service."""
    category: CategoryEnum = Field(..., description="Triage category")
    priority: PriorityEnum = Field(..., description="Priority level")
    justification: str = Field(..., description="Brief justification for the classification")


class RAGRequest(BaseModel):
    """Request payload for the RAG (Retrieval-Augmented Generation) endpoint."""
    user_id: str = Field(..., description="Unique identifier of the user/client")
    message: str = Field(..., description="User query to answer via RAG")
    channel: str = Field(default="web", description="Origin channel (optional)")


class RAGResponse(BaseModel):
    """Response from the RAG endpoint."""
    answer: str = Field(..., description="Generated answer")
    sources: list[str] = Field(default_factory=list, description="Source documents used")
    confidence: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Confidence score between 0 and 1"
    )


class MetricsResponse(BaseModel):
    """Aggregated operational metrics."""
    total_messages: int = Field(default=0, description="Total messages processed")
    messages_per_channel: dict[str, int] = Field(
        default_factory=dict, description="Message count broken down by channel"
    )
    classification_distribution: dict[str, int] = Field(
        default_factory=dict, description="Count per classification category"
    )
    priority_distribution: dict[str, int] = Field(
        default_factory=dict, description="Count per priority level"
    )
    escalation_rate: float = Field(
        default=0.0, description="Percentage of HIGH-priority messages (0-100)"
    )
    total_rag_queries: int = Field(default=0, description="Total RAG queries processed")
    estimated_cost_usd: float = Field(
        default=0.0, description="Estimated LLM cost in USD"
    )
    avg_confidence: float = Field(
        default=0.0, description="Average RAG confidence score"
    )
