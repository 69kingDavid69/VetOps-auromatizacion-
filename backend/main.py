"""
FastAPI application entry point for the Veterinary Clinic
Intelligent Operations Center.

Startup:
    - Initialises the RAG pipeline (loads documents into ChromaDB).
Routers:
    - /classify   -- Message triage classification
    - /rag        -- Retrieval-Augmented Generation Q&A
    - /metrics    -- Operational metrics dashboard data
    - /health     -- Liveness / readiness probe
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import classify, rag, metrics, health

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan context manager."""
    # ---- Startup ----
    logger.info("Starting Veterinary Clinic AI Backend...")

    # Initialise RAG system (load documents, build ChromaDB collection)
    from rag.rag_service import init_rag

    try:
        init_rag()
        logger.info("RAG system initialised successfully")
    except Exception as exc:
        logger.error("RAG initialisation failed: %s", exc, exc_info=True)
        # Non-fatal: the app can still serve /classify and /health

    logger.info("Startup complete")
    yield
    # ---- Shutdown ----
    logger.info("Shutting down Veterinary Clinic AI Backend")


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Veterinary Clinic - Intelligent Operations Center",
    description=(
        "AI microservice for message triage, RAG-powered Q&A, "
        "and operational metrics for a veterinary clinic."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware (allow all origins for development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------

app.include_router(classify.router)
app.include_router(rag.router)
app.include_router(metrics.router)
app.include_router(health.router)


# ---------------------------------------------------------------------------
# Root endpoint
# ---------------------------------------------------------------------------


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    return {
        "service": "Veterinary Clinic - Intelligent Operations Center",
        "version": "1.0.0",
        "docs": "/docs",
    }
