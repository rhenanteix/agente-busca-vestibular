"""Reranking opcional."""

from __future__ import annotations

from ..schemas import SearchHit


class NoopReranker:
    def rerank(self, query: str, hits: list[SearchHit]) -> list[SearchHit]:
        return hits
