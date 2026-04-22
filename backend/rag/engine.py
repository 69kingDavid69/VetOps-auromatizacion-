"""
RAG Engine for the veterinary clinic AI assistant.

Uses:
- HuggingFace ``all-MiniLM-L6-v2`` for embeddings
- ChromaDB as the vector store (remote-first, local fallback)
- DeepSeek (OpenAI-compatible) as the generation LLM via LangChain
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.documents_loader import load_documents_from_directory

# ---------------------------------------------------------------------------
# Configuration (all driven by env vars with sensible defaults)
# ---------------------------------------------------------------------------
DOCUMENTS_DIR: str = os.environ.get("RAG_DOCUMENTS_DIR", "/app/rag_documents")
CHROMA_HOST: str = os.environ.get("CHROMA_HOST", "chromadb")
CHROMA_PORT: int = int(os.environ.get("CHROMA_PORT", "8000"))
CHROMA_PERSIST_DIR: str = os.environ.get("CHROMA_PERSIST_DIR", "/app/chroma_persist")
CHROMA_COLLECTION: str = os.environ.get("CHROMA_COLLECTION", "vetclinic_docs")

DEEPSEEK_BASE_URL: str = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_API_KEY: str = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL: str = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

EMBEDDING_MODEL: str = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHUNK_SIZE: int = 500
CHUNK_OVERLAP: int = 50
TOP_K: int = 4

# ---------------------------------------------------------------------------
# System prompt (in Spanish, tailored for a vet clinic)
# ---------------------------------------------------------------------------
_SYSTEM_TEMPLATE = """\
Eres el asistente virtual de una clínica veterinaria. Tu trabajo es responder
preguntas de los clientes de forma amable, precisa y profesional, utilizando
ÚNICAMENTE la información proporcionada en el contexto. Si la información no
es suficiente para responder, indícalo claramente.

Reglas:
1. Responde siempre en español.
2. Sé conciso pero completo.
3. Si no encuentras la respuesta en el contexto, di que no tienes esa información.
4. Nunca inventes datos médicos, precios o disponibilidad.
5. Si se trata de una urgencia, recomienda acudir de inmediato a la clínica.
"""

_USER_TEMPLATE = """\
Contexto relevante:
{context}

Historial de conversación:
{history}

Pregunta del cliente:
{question}
"""

_FALLBACK_ANSWER = (
    "No encontré información específica sobre tu consulta en nuestra base de "
    "datos. Te recomiendo contactar directamente con la clínica."
)


class RAGEngine:
    """
    Retrieval-Augmented Generation engine for the veterinary clinic.

    Typical lifecycle::

        engine = RAGEngine()
        engine.initialize()           # loads documents + builds vector store
        result = engine.query("¿Cuáles son los horarios?")
    """

    def __init__(self) -> None:
        self._embeddings: Optional[HuggingFaceEmbeddings] = None
        self._vectorstore: Optional[Chroma] = None
        self._llm: Optional[ChatOpenAI] = None
        self._prompt: Optional[ChatPromptTemplate] = None
        self._initialized: bool = False

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def initialize(self, documents_dir: Optional[str] = None) -> None:
        """
        Load documents, build/replace the vector store and prepare the LLM.

        Parameters
        ----------
        documents_dir : str | None
            Override the default documents directory.
        """
        docs_path = documents_dir or DOCUMENTS_DIR
        print(f"[RAGEngine] Inicializando con documentos de: {docs_path}")

        # 1. Embeddings
        self._embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

        # 2. Load & chunk documents
        raw_docs = load_documents_from_directory(docs_path)
        if raw_docs:
            chunks = self._split_documents(raw_docs)
            print(f"[RAGEngine] {len(chunks)} chunks generados a partir de {len(raw_docs)} documentos")
        else:
            chunks = []
            print("[RAGEngine] No se encontraron documentos. El vector store quedará vacío.")

        # 3. Vector store (ChromaDB)
        self._vectorstore = self._build_vectorstore(chunks)

        # 4. LLM (DeepSeek via OpenAI-compatible endpoint)
        self._llm = ChatOpenAI(
            base_url=DEEPSEEK_BASE_URL,
            api_key=DEEPSEEK_API_KEY,
            model=DEEPSEEK_MODEL,
            temperature=0.3,
            max_tokens=1024,
        )

        # 5. Prompt template
        self._prompt = ChatPromptTemplate.from_messages(
            [
                ("system", _SYSTEM_TEMPLATE),
                ("human", _USER_TEMPLATE),
            ]
        )

        self._initialized = True
        print("[RAGEngine] Inicialización completa.")

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def query(
        self,
        question: str,
        conversation_history: str = "",
    ) -> Dict[str, Any]:
        """
        Answer a user question using RAG.

        Parameters
        ----------
        question : str
            The user's question in natural language.
        conversation_history : str
            Formatted previous conversation turns (may be empty).

        Returns
        -------
        dict
            ``answer``   – generated text
            ``sources``  – list of source filenames
            ``confidence`` – float between 0.0 and 1.0
        """
        if not self._initialized:
            return {
                "answer": _FALLBACK_ANSWER,
                "sources": [],
                "confidence": 0.0,
            }

        # 1. Retrieve top-k relevant chunks
        retrieved_docs = self._retrieve(question)

        # 2. Compute a rough confidence score from retrieval distances
        confidence = self._compute_confidence(question, retrieved_docs)

        # 3. If nothing relevant was found, return fallback
        if not retrieved_docs or confidence < 0.15:
            return {
                "answer": _FALLBACK_ANSWER,
                "sources": [],
                "confidence": confidence,
            }

        # 4. Build the context string from retrieved chunks
        context = "\n\n---\n\n".join(doc.page_content for doc in retrieved_docs)

        # 5. Invoke LLM
        try:
            chain = self._prompt | self._llm
            response = chain.invoke(
                {
                    "context": context,
                    "history": conversation_history or "Sin historial previo.",
                    "question": question,
                }
            )
            answer = response.content.strip()
        except Exception as exc:
            print(f"[RAGEngine] Error al invocar LLM: {exc}")
            answer = (
                "Lo siento, hubo un error al procesar tu consulta. "
                "Por favor intenta de nuevo o contacta a la clínica."
            )
            confidence = 0.0

        # 6. Collect source filenames (deduplicated, ordered)
        sources: List[str] = []
        seen: set[str] = set()
        for doc in retrieved_docs:
            fname = doc.metadata.get("filename", doc.metadata.get("source", "desconocido"))
            if fname not in seen:
                sources.append(fname)
                seen.add(fname)

        return {
            "answer": answer,
            "sources": sources,
            "confidence": round(confidence, 4),
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _split_documents(documents: List[Document]) -> List[Document]:
        """Split raw documents into smaller chunks."""
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        return splitter.split_documents(documents)

    def _build_vectorstore(self, chunks: List[Document]) -> Chroma:
        """
        Build a ChromaDB-backed vector store.

        Strategy:
        1. Try connecting to the remote ChromaDB server.
        2. On failure, fall back to a local persistent directory.
        """
        # --- attempt remote ChromaDB ---
        try:
            remote_client = chromadb.HttpClient(
                host=CHROMA_HOST,
                port=CHROMA_PORT,
            )
            # Quick connectivity check
            remote_client.heartbeat()
            print(f"[RAGEngine] Conectado a ChromaDB remoto en {CHROMA_HOST}:{CHROMA_PORT}")

            vectorstore = Chroma(
                client=remote_client,
                collection_name=CHROMA_COLLECTION,
                embedding_function=self._embeddings,
            )

            # If we have new chunks, replace collection contents
            if chunks:
                # Delete old collection data to avoid duplicates on reload
                try:
                    remote_client.delete_collection(CHROMA_COLLECTION)
                except Exception:
                    pass  # collection might not exist yet

                vectorstore = Chroma.from_documents(
                    documents=chunks,
                    embedding=self._embeddings,
                    client=remote_client,
                    collection_name=CHROMA_COLLECTION,
                )
                print(f"[RAGEngine] {len(chunks)} chunks indexados en ChromaDB remoto.")

            return vectorstore

        except Exception as exc:
            print(
                f"[RAGEngine] No se pudo conectar a ChromaDB remoto "
                f"({CHROMA_HOST}:{CHROMA_PORT}): {exc}"
            )
            print(f"[RAGEngine] Usando almacenamiento local en {CHROMA_PERSIST_DIR}")

        # --- fallback: local persistent ChromaDB ---
        os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)

        if chunks:
            vectorstore = Chroma.from_documents(
                documents=chunks,
                embedding=self._embeddings,
                persist_directory=CHROMA_PERSIST_DIR,
                collection_name=CHROMA_COLLECTION,
            )
            print(f"[RAGEngine] {len(chunks)} chunks indexados en ChromaDB local.")
        else:
            vectorstore = Chroma(
                persist_directory=CHROMA_PERSIST_DIR,
                collection_name=CHROMA_COLLECTION,
                embedding_function=self._embeddings,
            )

        return vectorstore

    def _retrieve(self, question: str) -> List[Document]:
        """Return the top-k most relevant document chunks."""
        if self._vectorstore is None:
            return []
        try:
            return self._vectorstore.similarity_search(question, k=TOP_K)
        except Exception as exc:
            print(f"[RAGEngine] Error en búsqueda de similitud: {exc}")
            return []

    def _compute_confidence(
        self, question: str, retrieved_docs: List[Document]
    ) -> float:
        """
        Derive a confidence score in [0, 1] from ChromaDB relevance distances.

        ChromaDB ``similarity_search_with_relevance_scores`` returns tuples of
        (Document, score) where *higher* means *more relevant* (cosine similarity).
        We average the top scores to produce a single confidence value.
        """
        if self._vectorstore is None or not retrieved_docs:
            return 0.0
        try:
            results = self._vectorstore.similarity_search_with_relevance_scores(
                question, k=TOP_K
            )
            if not results:
                return 0.0
            scores = [score for _, score in results]
            avg_score = sum(scores) / len(scores)
            # Clamp to [0, 1]
            return max(0.0, min(1.0, avg_score))
        except Exception as exc:
            print(f"[RAGEngine] Error al calcular confianza: {exc}")
            # Fall back: we have docs, so moderate confidence
            return 0.5 if retrieved_docs else 0.0
