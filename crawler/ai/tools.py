"""Ferramentas tipadas disponíveis para agentes e assistente."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..persistence.models import DocumentExtraction, Evento
from ..persistence.repositories import (
    BolsaRepository,
    CourseRepository,
    DocumentoRepository,
    EventoRepository,
    FonteRepository,
    InstitutionRepository,
    ProcessoRepository,
)
from .retrieval.hybrid import hybrid_search


def _page(result) -> list[dict[str, Any]]:
    return result.data


def buscar_instituicoes(session: Session, **filters: Any) -> list[dict[str, Any]]:
    return _page(InstitutionRepository(session).list(page=1, page_size=20, **filters))


def buscar_cursos(session: Session, **filters: Any) -> list[dict[str, Any]]:
    return _page(CourseRepository(session).list(page=1, page_size=20, **filters))


def buscar_vestibulares(session: Session, **filters: Any) -> list[dict[str, Any]]:
    return _page(ProcessoRepository(session).list(page=1, page_size=20, **filters))


def buscar_editais(session: Session, **filters: Any) -> list[dict[str, Any]]:
    return _page(DocumentoRepository(session).list(page=1, page_size=20, **filters))


def buscar_bolsas(session: Session, **filters: Any) -> list[dict[str, Any]]:
    return _page(BolsaRepository(session).list(page=1, page_size=20, **filters))


def buscar_eventos(session: Session, **filters: Any) -> list[dict[str, Any]]:
    return _page(EventoRepository(session).list(page=1, page_size=20, **filters))


def buscar_prazos(session: Session, **filters: Any) -> list[dict[str, Any]]:
    return buscar_eventos(session, **filters)


def verificar_inscricoes_abertas(session: Session) -> list[dict[str, Any]]:
    hoje = date.today().isoformat()
    rows = session.scalars(
        select(Evento).where(
            Evento.status != "cancelado",
            Evento.situacao_publicacao == "publicado",
            Evento.fim.is_not(None),
            Evento.fim >= hoje,
        )
    ).all()
    return [
        {
            "id": row.id,
            "titulo": row.titulo,
            "inicio": row.inicio,
            "fim": row.fim,
            "instituicao_id": row.instituicao_id,
            "status": row.status,
        }
        for row in rows[:20]
    ]


def consultar_documento(session: Session, documento_id: str) -> dict[str, Any] | None:
    return DocumentoRepository(session).get(documento_id)


def recuperar_evidencias(session: Session, documento_id: str) -> list[dict[str, Any]]:
    rows = session.scalars(
        select(DocumentExtraction).where(DocumentExtraction.document_id == documento_id)
    ).all()
    return [
        {
            "document_id": row.document_id,
            "version_id": row.document_version_id,
            "status": row.status_validacao,
            "dados": row.dados,
            "evidencias": row.evidencias,
        }
        for row in rows
    ]


def comparar_cursos(session: Session, course_ids: list[str]) -> list[dict[str, Any]]:
    repo = CourseRepository(session)
    return [repo.get(course_id) for course_id in course_ids if repo.get(course_id)]


def consultar_status_fonte(session: Session, fonte_id: str) -> dict[str, Any] | None:
    return FonteRepository(session).get(fonte_id)


def buscar_documentos_semanticamente(
    session: Session,
    query: str,
    *,
    vector: list[float] | None = None,
    limit: int = 8,
    provider: str = "mock",
    model: str = "mock-embed",
    **filters: Any,
) -> list[dict[str, Any]]:
    hits = hybrid_search(
        session,
        query,
        vector=vector,
        limit=limit,
        provider=provider,
        model=model,
        document_id=filters.get("document_id"),
        institution_id=filters.get("instituicao_id"),
    )
    return [hit.model_dump() for hit in hits]


TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "buscar_instituicoes": {"type": "object", "properties": {"cidade": {"type": "string"}}},
    "buscar_cursos": {"type": "object", "properties": {"modalidade": {"type": "string"}}},
    "buscar_vestibulares": {"type": "object", "properties": {"ano": {"type": "integer"}}},
    "buscar_editais": {"type": "object", "properties": {"tipo": {"type": "string"}}},
    "buscar_bolsas": {"type": "object", "properties": {"categoria": {"type": "string"}}},
    "buscar_eventos": {"type": "object", "properties": {"cidade": {"type": "string"}}},
    "buscar_prazos": {"type": "object", "properties": {"status": {"type": "string"}}},
    "verificar_inscricoes_abertas": {"type": "object", "properties": {}},
    "consultar_documento": {"type": "object", "properties": {"documento_id": {"type": "string"}}},
    "recuperar_evidencias": {"type": "object", "properties": {"documento_id": {"type": "string"}}},
    "comparar_cursos": {"type": "object", "properties": {"course_ids": {"type": "array"}}},
    "consultar_status_fonte": {"type": "object", "properties": {"fonte_id": {"type": "string"}}},
    "buscar_documentos_semanticamente": {
        "type": "object",
        "properties": {"query": {"type": "string"}},
    },
}
