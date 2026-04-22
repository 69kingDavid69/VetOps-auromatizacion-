"""
RAG (Retrieval-Augmented Generation) service for the veterinary clinic.

Uses:
- ChromaDB as the vector store (persistent, on-disk)
- HuggingFace sentence-transformers for embeddings
- LangChain ChatOpenAI pointing to DeepSeek for generation
- Per-user conversation memory backed by an in-memory store
"""

from __future__ import annotations

import os
import logging
from pathlib import Path

from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain.text_splitter import RecursiveCharacterTextSplitter

from models.schemas import RAGResponse
from services.metrics_tracker import MetricsTracker
from memory.conversation_memory import get_memory, save_to_memory

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
_DEEPSEEK_BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
_DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

_EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
_CHROMA_PERSIST_DIR = os.environ.get("CHROMA_PERSIST_DIR", "./chroma_db")
_CHROMA_COLLECTION = os.environ.get("CHROMA_COLLECTION", "vet_clinic_docs")
_RAG_DOCS_DIR = os.environ.get("RAG_DOCS_DIR", "./rag_documents")

_TOP_K = int(os.environ.get("RAG_TOP_K", "4"))

# Module-level singletons (initialised in init_rag)
_vectorstore: Chroma | None = None
_llm: ChatOpenAI | None = None
_embeddings: HuggingFaceEmbeddings | None = None

# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
Eres un asistente virtual experto de una clinica veterinaria. Responde las preguntas
del cliente usando UNICAMENTE la informacion proporcionada en el contexto.
Si la informacion no esta en el contexto, indica amablemente que no dispones de esa
informacion y sugiere contactar directamente a la clinica.

Responde siempre en espanol, de forma clara, profesional y empatica.

Contexto:
{context}
"""

_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", _SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{question}"),
    ]
)

# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------


def _get_embeddings() -> HuggingFaceEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(model_name=_EMBEDDING_MODEL)
    return _embeddings


def _get_llm() -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=_DEEPSEEK_MODEL,
            openai_api_key=_DEEPSEEK_API_KEY,
            openai_api_base=_DEEPSEEK_BASE_URL,
            temperature=0.3,
            max_tokens=1024,
        )
    return _llm


def _load_documents(docs_dir: str) -> list[Document]:
    """Load .txt and .md files from the documents directory."""
    docs: list[Document] = []
    docs_path = Path(docs_dir)
    if not docs_path.exists():
        logger.warning("RAG documents directory not found: %s", docs_dir)
        return docs

    for file_path in sorted(docs_path.iterdir()):
        if file_path.suffix.lower() in (".txt", ".md"):
            try:
                text = file_path.read_text(encoding="utf-8")
                docs.append(
                    Document(
                        page_content=text,
                        metadata={"source": file_path.name},
                    )
                )
                logger.info("Loaded RAG document: %s", file_path.name)
            except Exception as exc:
                logger.error("Failed to load %s: %s", file_path.name, exc)
    return docs


def init_rag() -> None:
    """
    Initialise the RAG pipeline: load documents, split, embed, store in ChromaDB.
    Called once during application startup.
    """
    global _vectorstore

    embeddings = _get_embeddings()

    # Load & split documents
    raw_docs = _load_documents(_RAG_DOCS_DIR)

    if raw_docs:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=150,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = splitter.split_documents(raw_docs)
        logger.info("Split %d documents into %d chunks", len(raw_docs), len(chunks))

        _vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            persist_directory=_CHROMA_PERSIST_DIR,
            collection_name=_CHROMA_COLLECTION,
        )
        logger.info(
            "ChromaDB initialised with %d chunks in collection '%s'",
            len(chunks),
            _CHROMA_COLLECTION,
        )
    else:
        # Create empty collection so queries don't crash
        _vectorstore = Chroma(
            embedding_function=embeddings,
            persist_directory=_CHROMA_PERSIST_DIR,
            collection_name=_CHROMA_COLLECTION,
        )
        logger.warning(
            "No documents found in '%s'. RAG will return empty context.", _RAG_DOCS_DIR
        )


# ---------------------------------------------------------------------------
# Query
# ---------------------------------------------------------------------------


async def query_rag(user_id: str, message: str, channel: str = "web") -> RAGResponse:
    """
    Run a RAG query: retrieve relevant chunks, build prompt with conversation
    history, call DeepSeek, return answer with sources and confidence.
    """
    global _vectorstore

    if _vectorstore is None:
        init_rag()

    # 1. Retrieve relevant documents
    retriever = _vectorstore.as_retriever(search_kwargs={"k": _TOP_K})
    retrieved_docs = await retriever.ainvoke(message)

    context_text = "\n\n---\n\n".join(doc.page_content for doc in retrieved_docs)
    sources = list({doc.metadata.get("source", "unknown") for doc in retrieved_docs})

    # Confidence heuristic: based on number of retrieved chunks
    if not retrieved_docs:
        confidence = 0.0
    else:
        # Simple heuristic: more relevant chunks -> higher confidence, capped at 0.95
        confidence = min(0.95, round(len(retrieved_docs) / _TOP_K * 0.85, 2))

    # 2. Get conversation history
    history = get_memory(user_id)

    # 3. Build and invoke the chain
    llm = _get_llm()
    chain = _prompt | llm | StrOutputParser()

    answer = await chain.ainvoke(
        {
            "context": context_text if context_text else "No se encontro informacion relevante.",
            "history": history,
            "question": message,
        }
    )

    # 4. Save to conversation memory
    save_to_memory(user_id, message, answer)

    # 5. Record metrics
    tracker = MetricsTracker()
    await tracker.record_rag_query(confidence)

    # Estimate token usage
    input_tokens = (len(context_text) + len(message) + sum(len(str(m)) for m in history)) // 4
    output_tokens = len(answer) // 4
    await tracker.record_token_usage(input_tokens=input_tokens, output_tokens=output_tokens)

    return RAGResponse(
        answer=answer,
        sources=sources,
        confidence=confidence,
    )
