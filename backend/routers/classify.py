"""
Router: POST /classify

Accepts an IncomingMessage and returns a ClassificationResult using the
DeepSeek-backed LangChain classification service.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from models.schemas import IncomingMessage, ClassificationResult
from services.classifier import classify_message
from services.metrics_tracker import MetricsTracker

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Classification"])


@router.post("/classify", response_model=ClassificationResult)
async def classify(payload: IncomingMessage) -> ClassificationResult:
    """
    Classify an incoming veterinary clinic message into a triage category,
    priority level, and justification.
    """
    try:
        result = await classify_message(
            message=payload.message,
            channel=payload.channel,
        )

        # Record metrics
        tracker = MetricsTracker()
        await tracker.record_classification(
            channel=payload.channel,
            category=result.category.value,
            priority=result.priority.value,
        )

        logger.info(
            "Classified message from user=%s channel=%s -> %s / %s",
            payload.user_id,
            payload.channel,
            result.category.value,
            result.priority.value,
        )
        return result

    except Exception as exc:
        logger.exception("Classification failed for user=%s", payload.user_id)
        raise HTTPException(status_code=500, detail=f"Classification error: {exc}") from exc
