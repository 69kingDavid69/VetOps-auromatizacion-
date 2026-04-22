"""
Router: GET /metrics, GET /metrics/reset

Exposes operational metrics and a reset endpoint.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from models.schemas import MetricsResponse
from services.metrics_tracker import MetricsTracker

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Metrics"])


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics() -> MetricsResponse:
    """Return a snapshot of all tracked operational metrics."""
    tracker = MetricsTracker()
    return await tracker.snapshot()


@router.get("/metrics/reset")
async def reset_metrics() -> dict[str, str]:
    """Reset all metric counters to zero."""
    tracker = MetricsTracker()
    await tracker.reset()
    logger.info("Metrics have been reset")
    return {"status": "ok", "message": "All metrics have been reset"}
