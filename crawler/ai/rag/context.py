"""Seleção e limite de contexto."""

from __future__ import annotations

from ..schemas import SearchHit


def build_context(hits: list[SearchHit], max_tokens: int = 4000) -> str:
    parts = []
    used = 0
    seen: set[str] = set()
    for hit in hits:
        excerpt = hit.excerpt.strip()
        key = excerpt[:120]
        if key in seen:
            continue
        seen.add(key)
        cost = max(1, len(excerpt) // 4)
        if used + cost > max_tokens:
            break
        used += cost
        source = hit.source_url or hit.document_id
        parts.append(f"[{hit.document_id} p.{hit.page or '-'}] {excerpt} (fonte: {source})")
    return "\n\n".join(parts)
