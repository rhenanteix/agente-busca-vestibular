"""Evidências verificáveis por trecho."""

from __future__ import annotations

import re

from ..schemas import Evidence
from .processor import ProcessedDocument


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def verify_excerpt(document: ProcessedDocument, excerpt: str) -> Evidence | None:
    target = _normalize(excerpt)
    if not target:
        return None
    for page in document.pages:
        if target in _normalize(page.text):
            return Evidence(
                document_id=document.document_id,
                document_version=document.document_version_id,
                page=page.number,
                section=page.section,
                excerpt=excerpt.strip(),
                source_url=document.source_url,
            )
    return None


def build_evidence(
    document: ProcessedDocument,
    excerpt: str,
    *,
    fallback_excerpt: str | None = None,
) -> Evidence | None:
    evidence = verify_excerpt(document, excerpt)
    if evidence:
        return evidence
    if fallback_excerpt:
        return verify_excerpt(document, fallback_excerpt)
    return None
