"""
Classification service for veterinary clinic message triage.

Uses LangChain with ChatOpenAI pointing to the DeepSeek API to produce
structured JSON output (category, priority, justification).
"""

from __future__ import annotations

import os
import logging

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from models.schemas import ClassificationResult, CategoryEnum, PriorityEnum
from services.metrics_tracker import MetricsTracker

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# DeepSeek-backed LLM
# ---------------------------------------------------------------------------

_DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
_DEEPSEEK_BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
_DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

_llm: ChatOpenAI | None = None


def _get_llm() -> ChatOpenAI:
    """Lazy-initialise the ChatOpenAI instance pointing to DeepSeek."""
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=_DEEPSEEK_MODEL,
            openai_api_key=_DEEPSEEK_API_KEY,
            openai_api_base=_DEEPSEEK_BASE_URL,
            temperature=0.0,
            max_tokens=512,
        )
    return _llm


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
Eres un asistente de triaje para una clinica veterinaria. Tu trabajo es clasificar
cada mensaje entrante de un cliente en exactamente UNA categoria y asignarle una
prioridad. Responde UNICAMENTE con un objeto JSON valido (sin texto adicional).

### Categorias
- URGENCIA: emergencias medicas, accidentes, intoxicaciones, dificultad respiratoria,
  convulsiones, sangrado abundante, perdida de conciencia.
- AGENDAMIENTO: solicitudes para agendar, reagendar o cancelar citas, consultas de
  disponibilidad de horarios.
- CONSULTA: preguntas generales sobre salud, nutricion, vacunacion, comportamiento
  o cuidados de la mascota que no son urgentes.
- SEGUIMIENTO: mensajes sobre tratamientos en curso, resultados de examenes,
  evolucion post-operatoria, controles pendientes.
- ADMINISTRATIVA: facturacion, pagos, datos de contacto, direccion de la clinica,
  horarios de atencion, documentos, certificados.

### Prioridad
- HIGH: requiere atencion inmediata (riesgo vital, dolor severo, emergencia).
- MEDIUM: importante pero puede esperar unas horas (citas, seguimiento activo).
- LOW: informativo, sin urgencia (consultas generales, administrativa).

### Formato de salida (JSON estricto)
{{
  "category": "<URGENCIA|AGENDAMIENTO|CONSULTA|SEGUIMIENTO|ADMINISTRATIVA>",
  "priority": "<LOW|MEDIUM|HIGH>",
  "justification": "<breve justificacion en espanol>"
}}
"""

_USER_TEMPLATE = """\
Canal: {channel}
Mensaje del cliente: {message}
"""

_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", _SYSTEM_PROMPT),
        ("human", _USER_TEMPLATE),
    ]
)

_parser = JsonOutputParser(pydantic_object=ClassificationResult)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def classify_message(
    message: str,
    channel: str = "web",
) -> ClassificationResult:
    """Classify a single incoming message and return a ClassificationResult."""

    llm = _get_llm()
    chain = _prompt | llm | _parser

    raw: dict = await chain.ainvoke({"message": message, "channel": channel})

    # Normalise keys coming from the LLM (defensive)
    category_str = raw.get("category", "CONSULTA").upper().strip()
    priority_str = raw.get("priority", "LOW").upper().strip()
    justification = raw.get("justification", "Sin justificacion proporcionada.")

    # Validate against enums with fallback
    try:
        category = CategoryEnum(category_str)
    except ValueError:
        logger.warning("LLM returned unknown category '%s', defaulting to CONSULTA", category_str)
        category = CategoryEnum.CONSULTA

    try:
        priority = PriorityEnum(priority_str)
    except ValueError:
        logger.warning("LLM returned unknown priority '%s', defaulting to LOW", priority_str)
        priority = PriorityEnum.LOW

    result = ClassificationResult(
        category=category,
        priority=priority,
        justification=justification,
    )

    # Record token usage estimate (rough: 4 chars ~= 1 token)
    input_tokens = (len(_SYSTEM_PROMPT) + len(message) + len(channel)) // 4
    output_tokens = len(justification) // 4 + 20  # JSON overhead
    tracker = MetricsTracker()
    await tracker.record_token_usage(input_tokens=input_tokens, output_tokens=output_tokens)

    return result
