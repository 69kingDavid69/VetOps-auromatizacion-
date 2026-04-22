"""
Router: POST /rag

Accepts a RAGRequest and returns a RAGResponse using the retrieval-augmented
generation pipeline (ChromaDB + DeepSeek via LangChain).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from models.schemas import RAGRequest, RAGResponse
from rag.rag_service import query_rag

logger = logging.getLogger(__name__)

router = APIRouter(tags=["RAG"])


@router.post("/rag", response_model=RAGResponse)
async def rag_query(payload: RAGRequest) -> RAGResponse:
    """
    Answer a user question using retrieval-augmented generation with
    conversation memory.
    """
    try:
        response = await query_rag(
            user_id=payload.user_id,
            message=payload.message,
            channel=payload.channel,
        )
        logger.info(
            "RAG query from user=%s confidence=%.2f sources=%s",
            payload.user_id,
            response.confidence,
            response.sources,
        )
        return response

    except Exception as exc:
        logger.exception("RAG query failed for user=%s", payload.user_id)
        raise HTTPException(status_code=500, detail=f"RAG error: {exc}") from exc
