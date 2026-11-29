"""Chunking preservando páginas e contexto."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from .processor import ProcessedDocument

MAX_CHUNK_CHARS = 3200
OVERLAP_CHARS = 400


@dataclass(slots=True)
class Chunk:
    index: int
    content: str
    page_start: int
    page_end: int
    section: str | None
    content_hash: str
    token_count: int


def _split_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def chunk_document(document: ProcessedDocument) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in document.pages:
        paragraphs = _split_paragraphs(page.text) or [page.text]
        buffer = ""
        for paragraph in paragraphs:
            if len(buffer) + len(paragraph) + 2 > MAX_CHUNK_CHARS and buffer:
                chunks.append(
                    _make_chunk(len(chunks), buffer, page.number, page.number, page.section)
                )
                buffer = buffer[-OVERLAP_CHARS:] + "\n" + paragraph
            else:
                buffer = f"{buffer}\n{paragraph}".strip()
        if buffer:
            chunks.append(_make_chunk(len(chunks), buffer, page.number, page.number, page.section))
    return chunks


def _make_chunk(
    index: int, content: str, page_start: int, page_end: int, section: str | None
) -> Chunk:
    content = content.strip()
    return Chunk(
        index=index,
        content=content,
        page_start=page_start,
        page_end=page_end,
        section=section,
        content_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
        token_count=max(1, len(content) // 4),
    )
