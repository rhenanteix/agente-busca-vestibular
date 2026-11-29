"""Indexação incremental de documentos oficiais."""
from __future__ import annotations

from typing import Any

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..persistence.models import DocumentChunk, Documento, Institution
from .config import AISettings, load_ai_settings
from .documents.processor import MAX_BYTES, process_bytes
from .embeddings.indexer import index_document
from .providers.base import BaseProvider

DEFAULT_TIMEOUT = 30


def _institution_name(session: Session, institution_id: str | None) -> str | None:
    if not institution_id:
        return None
    row = session.get(Institution, institution_id)
    return row.nome_oficial if row else None


def index_document_by_url(
    session: Session,
    documento: Documento,
    settings: AISettings | None = None,
    provider: BaseProvider | None = None,
    *,
    http: Any | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> dict:
    settings = settings or load_ai_settings()
    client = http or requests
    response = client.get(
        documento.url,
        headers={"User-Agent": "AgendaValeRibeiraBot/2.0 (+indexacao)"},
        timeout=timeout,
        allow_redirects=True,
    )
    response.raise_for_status()
    content = response.content
    if len(content) > MAX_BYTES:
        raise ValueError(f"documento {documento.id} excede limite de bytes")
    content_type = response.headers.get("Content-Type", "text/plain")
    processed = process_bytes(
        content,
        document_id=documento.id,
        content_type=content_type,
        source_url=documento.url,
        titulo=documento.titulo,
        instituicao=_institution_name(session, documento.instituicao_id),
        processo_seletivo_id=documento.processo_seletivo_id,
    )
    result = index_document(session, processed, settings, provider)
    result["source_url"] = documento.url
    return result


def index_pending_documents(
    session: Session,
    settings: AISettings | None = None,
    provider: BaseProvider | None = None,
    *,
    limit: int = 20,
    http: Any | None = None,
) -> dict:
    settings = settings or load_ai_settings()
    stmt = (
        select(Documento)
        .outerjoin(DocumentChunk, DocumentChunk.document_id == Documento.id)
        .where(Documento.situacao == "ativo", DocumentChunk.id.is_(None))
        .order_by(Documento.atualizado_em.desc())
        .limit(max(1, limit))
    )
    documents = session.scalars(stmt).all()
    indexed = 0
    errors = []
    for documento in documents:
        try:
            index_document_by_url(session, documento, settings, provider, http=http)
            indexed += 1
        except Exception as exc:  # pragma: no cover - depends on external content
            errors.append({"document_id": documento.id, "error": str(exc)})
    return {"documents": len(documents), "indexed": indexed, "errors": errors}