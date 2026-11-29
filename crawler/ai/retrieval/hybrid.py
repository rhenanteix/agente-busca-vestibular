"""Busca híbrida textual + vetorial."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..schemas import SearchHit
from .fusion import reciprocal_rank_fusion
from .lexical import lexical_search
from .vector import vector_search


def hybrid_search(
    session: Session,
    query: str,
    *,
    vector: list[float] | None = None,
    limit: int = 8,
    provider: str = "mock",
    model: str = "mock-embed",
    document_id: str | None = None,
    institution_id: str | None = None,
) -> list[SearchHit]:
    lexical = lexical_search(
        session,
        query,
        limit=limit,
        document_id=document_id,
        institution_id=institution_id,
    )
    semantic = []
    if vector:
        semantic = vector_search(
            session,
            vector,
            limit=limit,
            provider=provider,
            model=model,
            document_id=document_id,
            institution_id=institution_id,
        )
    return reciprocal_rank_fusion([lexical, semantic], limit=limit)
