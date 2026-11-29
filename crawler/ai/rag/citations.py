"""Citações resolvidas pelo backend."""

from __future__ import annotations

from ..schemas import Citation, SearchHit


def hits_to_citations(hits: list[SearchHit]) -> list[Citation]:
    citations = []
    for hit in hits:
        citations.append(
            Citation(
                document_id=hit.document_id,
                document_version=hit.metadata.get("version_id"),
                institution=hit.institution,
                title=hit.title,
                source_url=hit.source_url,
                page=hit.page,
                excerpt=hit.excerpt,
            )
        )
    return citations
