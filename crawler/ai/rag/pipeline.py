"""Pipeline RAG com fallback determinístico."""

from __future__ import annotations

import time
import uuid

from sqlalchemy.orm import Session

from ..config import AISettings
from ..costs import record_usage
from ..observability import observe_ai, observe_retrieval, observe_tokens
from ..providers.base import BaseProvider, ChatMessage
from ..retrieval.hybrid import hybrid_search
from ..retrieval.lexical import lexical_search
from ..schemas import AIAnswer
from ..tools import buscar_instituicoes, verificar_inscricoes_abertas
from .citations import hits_to_citations
from .context import build_context

NO_DATA = "Não encontrei informações oficiais suficientes para confirmar esse dado."


def _question_vector(settings: AISettings, question: str) -> list[float] | None:
    if not settings.enabled:
        return None
    from ..embeddings.service import EmbeddingService

    vectors = EmbeddingService(settings).embed([question])
    return vectors[0] if vectors else None


def _deterministic_answer(question: str, hits: list, structured: list[dict]) -> AIAnswer:
    if structured:
        first = structured[0]
        return AIAnswer(
            answer=f"Encontrei {len(structured)} registro(s) estruturado(s). O primeiro é {first}.",
            status="answered",
            citations=[],
            suggested_questions=[
                "Quais documentos preciso apresentar?",
                "Quando encerram as inscrições?",
            ],
            warnings=["Resposta determinística, sem uso de IA."],
        )
    if not hits:
        return AIAnswer(
            answer=NO_DATA,
            status="no_results",
            citations=[],
            suggested_questions=[
                "Quais vestibulares estão abertos?",
                "Quais bolsas estão disponíveis?",
            ],
        )
    answer = f"Encontrei {len(hits)} trecho(s) de documentos oficiais. Consulte as citações para detalhes."
    return AIAnswer(
        answer=answer,
        status="answered",
        citations=hits_to_citations(hits),
        suggested_questions=["Quais são os prazos?", "Quais documentos são necessários?"],
        warnings=["Resposta determinística, sem uso de IA."],
    )


def answer_question(
    session: Session,
    question: str,
    settings: AISettings,
    provider: BaseProvider | None = None,
    *,
    session_id: str | None = None,
    filters: dict | None = None,
) -> AIAnswer:
    filters = filters or {}
    started = time.perf_counter()
    structured = []
    lowered = question.lower()
    if "inscri" in lowered and ("aberta" in lowered or "aberto" in lowered):
        structured = verificar_inscricoes_abertas(session)
    elif "institu" in lowered or "faculdade" in lowered:
        structured = buscar_instituicoes(
            session,
            cidade=filters.get("cidade"),
            estado=filters.get("estado"),
        )
    hits = []
    if settings.rag_enabled:
        hits = hybrid_search(
            session,
            question,
            vector=_question_vector(settings, question),
            limit=settings.rag_top_k,
            provider=settings.embedding_provider,
            model=settings.embedding_model,
            institution_id=filters.get("instituicao_id"),
        )
    else:
        hits = lexical_search(
            session,
            question,
            limit=settings.rag_top_k,
            institution_id=filters.get("instituicao_id"),
        )
    observe_retrieval("hybrid" if settings.rag_enabled else "lexical", "ok")
    if not settings.enabled or provider is None:
        return _deterministic_answer(question, hits, structured)
    context = build_context(hits, settings.rag_max_context_tokens)
    prompt = (
        "Responda em português brasileiro, somente com base no contexto. "
        "Se não houver evidência, responda exatamente: " + NO_DATA + "\n\n"
        f"Pergunta: {question}\n\nContexto:\n{context}"
    )
    result = provider.chat(
        [
            ChatMessage(role="system", content="Você é a Rota AI, assistente educacional."),
            ChatMessage(role="user", content=prompt),
        ],
        model=settings.chat_model,
        temperature=settings.temperature,
        max_tokens=settings.max_output_tokens,
    )
    answer = result.text.strip() or NO_DATA
    citations = hits_to_citations(hits) if hits else []
    record_usage(
        session,
        provider=settings.provider,
        model=settings.chat_model,
        operacao="rag_answer",
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        session_id=session_id,
    )
    observe_ai(settings.provider, "rag_answer", "ok", started)
    observe_tokens(settings.provider, result.input_tokens, result.output_tokens)
    return AIAnswer(
        answer=answer,
        session_id=session_id or str(uuid.uuid4()),
        status="answered" if hits or structured else "no_results",
        citations=citations,
        suggested_questions=["Quais cursos estão disponíveis?", "Quais são os próximos prazos?"],
        warnings=[] if citations else ["Nenhuma evidência recuperada."],
    )
