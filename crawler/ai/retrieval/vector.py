"""Busca vetorial com pgvector e fallback em Python."""

from __future__ import annotations

import math

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from ...persistence.models import DocumentChunk, DocumentEmbedding, Documento
from ..schemas import SearchHit
from .lexical import _hit


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _pgvector_search(
    session: Session,
    vector: list[float],
    *,
    limit: int,
    provider: str,
    model: str,
    document_id: str | None,
    institution_id: str | None,
) -> list[SearchHit]:
    embedding = "[" + ",".join(str(v) for v in vector) + "]"
    params = {
        "embedding": embedding,
        "provider": provider,
        "model": model,
        "limit": limit,
        "document_id": document_id,
        "institution_id": institution_id,
    }
    sql = text(
        """
        SELECT c.id, c.document_id, c.content, c.page_start, c.section,
               c.document_version_id, c.token_count,
               d.titulo, d.url, d.instituicao_id, d.data_publicacao,
               1 - (e.embedding_vector <=> CAST(:embedding AS vector)) AS score
        FROM document_embeddings e
        JOIN document_chunks c ON c.id = e.chunk_id
        LEFT JOIN documentos d ON d.id = c.document_id
        WHERE e.provider = :provider AND e.model = :model
          AND (:document_id IS NULL OR c.document_id = :document_id)
          AND (:institution_id IS NULL OR d.instituicao_id = :institution_id)
        ORDER BY e.embedding_vector <=> CAST(:embedding AS vector)
        LIMIT :limit
        """
    )
    rows = session.execute(sql, params).all()
    hits = []
    for row in rows:
        chunk = DocumentChunk(
            id=row[0],
            document_id=row[1],
            content=row[2],
            page_start=row[3],
            section=row[4],
            document_version_id=row[5],
            token_count=row[6],
        )
        doc = Documento(
            id=row[1],
            titulo=row[7],
            url=row[8] or "",
            instituicao_id=row[9],
            data_publicacao=row[10],
        )
        hits.append(_hit(chunk, doc, float(row[11])))
    return hits


def vector_search(
    session: Session,
    vector: list[float],
    *,
    limit: int = 8,
    provider: str,
    model: str,
    document_id: str | None = None,
    institution_id: str | None = None,
) -> list[SearchHit]:
    if session.get_bind().dialect.name == "postgresql":
        try:
            return _pgvector_search(
                session,
                vector,
                limit=limit,
                provider=provider,
                model=model,
                document_id=document_id,
                institution_id=institution_id,
            )
        except Exception:
            session.rollback()
    stmt = (
        select(DocumentEmbedding, DocumentChunk, Documento)
        .join(DocumentChunk, DocumentEmbedding.chunk_id == DocumentChunk.id)
        .outerjoin(Documento, DocumentChunk.document_id == Documento.id)
        .where(DocumentEmbedding.provider == provider, DocumentEmbedding.model == model)
    )
    if document_id:
        stmt = stmt.where(DocumentChunk.document_id == document_id)
    if institution_id:
        stmt = stmt.where(Documento.instituicao_id == institution_id)
    rows = session.execute(stmt).all()
    scored = []
    for embedding, chunk, doc in rows:
        if not embedding.embedding:
            continue
        score = _cosine(vector, embedding.embedding)
        scored.append((score, chunk, doc))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [_hit(chunk, doc, score) for score, chunk, doc in scored[:limit]]
