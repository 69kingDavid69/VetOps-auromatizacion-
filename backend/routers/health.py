"""
Router: GET /health

Simple health-check endpoint for liveness/readiness probes.
"""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Return a simple health status."""
    return {"status": "healthy", "service": "vet-clinic-ai-backend"}
