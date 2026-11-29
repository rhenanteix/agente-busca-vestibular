"""Deduplicação híbrida de registros educacionais."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from typing import Any


def normalize_title(title: str | None) -> str:
    text = unicodedata.normalize("NFD", str(title or ""))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def content_hash(value: str) -> str:
    return hashlib.sha256((value or "").encode("utf-8")).hexdigest()


@dataclass(slots=True)
class DedupDecision:
    duplicate: bool
    reason: str
    canonical_id: str | None = None


def deduplicate(
    candidate: dict[str, Any],
    existing: list[dict[str, Any]],
) -> DedupDecision:
    external_id = candidate.get("external_id")
    url = candidate.get("url")
    digest = candidate.get("content_hash")
    title = normalize_title(candidate.get("title"))
    for row in existing:
        if external_id and row.get("external_id") == external_id:
            return DedupDecision(True, "external_id", row.get("id"))
        if url and row.get("url") == url:
            return DedupDecision(True, "url", row.get("id"))
        if digest and row.get("content_hash") == digest:
            return DedupDecision(True, "content_hash", row.get("id"))
        if title and normalize_title(row.get("title")) == title and row.get("start_date") == candidate.get("start_date"):
            return DedupDecision(True, "title_date", row.get("id"))
    return DedupDecision(False, "new")