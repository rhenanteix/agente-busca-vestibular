"""Endpoints da camada de IA."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.dependencies import get_session
from crawler.ai.agents import AgentOrchestrator
from crawler.ai.config import get_ai_settings
from crawler.ai.costs import usage_summary
from crawler.ai.memory import ConversationMemory
from crawler.ai.providers.factory import get_chat_provider
from crawler.ai.schemas import AIAnswer, AIHealth, ChatRequest, CompareRequest
from crawler.ai.tools import comparar_cursos

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])
memory = ConversationMemory()


@router.get("/health", response_model=AIHealth)
def ai_health():
    settings = get_ai_settings()
    warnings = []
    capabilities = {
        "chat": False,
        "structured_output": False,
        "embeddings": False,
        "reranking": False,
        "streaming": False,
        "tool_calling": False,
    }
    try:
        provider = get_chat_provider(settings)
        capabilities = {
            "chat": provider.capabilities.chat,
            "structured_output": provider.capabilities.structured_output,
            "embeddings": provider.capabilities.embeddings,
            "reranking": provider.capabilities.reranking,
            "streaming": provider.capabilities.streaming,
            "tool_calling": provider.capabilities.tool_calling,
        }
    except Exception as exc:  # pragma: no cover - defensive
        warnings.append(str(exc))
    if not settings.enabled:
        warnings.append("IA desabilitada; respostas determinísticas.")
    return AIHealth(
        enabled=settings.enabled,
        provider=settings.provider,
        embedding_provider=settings.embedding_provider,
        rag_enabled=settings.rag_enabled,
        capabilities=capabilities,
        warnings=warnings,
    )


@router.post("/chat", response_model=AIAnswer)
def ai_chat(request: ChatRequest, session: Session = Depends(get_session)):
    settings = get_ai_settings()
    session_id = request.session_id or memory.new_session()
    orchestrator = AgentOrchestrator(settings)
    answer = orchestrator.answer(
        session,
        request.message,
        session_id=session_id,
        filters=request.filters,
    )
    memory.append(session_id, "user", request.message)
    memory.append(session_id, "assistant", answer.answer)
    session.commit()
    return answer


@router.post("/compare")
def ai_compare(request: CompareRequest, session: Session = Depends(get_session)):
    return comparar_cursos(session, request.course_ids)


@router.get("/usage")
def ai_usage(session: Session = Depends(get_session)):
    return usage_summary(session)