"""Busca textual determinística."""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ...persistence.models import DocumentChunk, Documento
from ..schemas import SearchHit


def _hit(chunk: DocumentChunk, doc: Documento | None, score: float) -> SearchHit:
    return SearchHit(
        document_id=chunk.document_id,
        chunk_id=chunk.id,
        title=(doc.titulo if doc and doc.titulo else chunk.section or "Documento"),
        excerpt=chunk.content[:400],
        score=score,
        source_url=(doc.url if doc else None),
        page=chunk.page_start,
        institution=(doc.instituicao_id if doc else None),
        category=chunk.section,
        published_at=(doc.data_publicacao if doc else None),
        metadata={"version_id": chunk.document_version_id, "token_count": chunk.token_count},
    )


def lexical_search(
    session: Session,
    query: str,
    *,
    limit: int = 8,
    document_id: str | None = None,
    institution_id: str | None = None,
) -> list[SearchHit]:
    term = f"%{query.strip()}%"
    stmt = (
        select(DocumentChunk, Documento)
        .outerjoin(Documento, DocumentChunk.document_id == Documento.id)
        .where(or_(DocumentChunk.content.ilike(term), DocumentChunk.section.ilike(term)))
    )
    if document_id:
        stmt = stmt.where(DocumentChunk.document_id == document_id)
    if institution_id:
        stmt = stmt.where(Documento.instituicao_id == institution_id)
    rows = session.execute(stmt.limit(limit * 3)).all()
    return [_hit(chunk, doc, 1.0) for chunk, doc in rows[:limit]]
