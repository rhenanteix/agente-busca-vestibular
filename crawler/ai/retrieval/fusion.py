"""Fusão de resultados por Reciprocal Rank Fusion."""

from __future__ import annotations

from ..schemas import SearchHit


def reciprocal_rank_fusion(
    result_lists: list[list[SearchHit]],
    *,
    k: int = 60,
    limit: int = 8,
) -> list[SearchHit]:
    scores: dict[str, float] = {}
    best: dict[str, SearchHit] = {}
    for results in result_lists:
        for rank, hit in enumerate(results, start=1):
            key = hit.chunk_id or hit.document_id
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)
            if key not in best or hit.score > best[key].score:
                best[key] = hit
    ordered = sorted(best.keys(), key=lambda key: scores[key], reverse=True)
    hits = []
    for key in ordered[:limit]:
        hit = best[key].model_copy(update={"score": scores[key]})
        hits.append(hit)
    return hits
