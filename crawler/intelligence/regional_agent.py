"""Agente de inteligência educacional regional."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..regional.scope import classify_regional, is_public_scope
from .taxonomy import classify_educational, event_subcategory


@dataclass(slots=True)
class RegionalAnalysis:
    categories: list[str]
    subcategory: str | None
    regional_scope: str
    public: bool
    evidence_required: bool


class RegionalEducationAgent:
    def analyze(self, content: dict[str, Any]) -> RegionalAnalysis:
        text = " ".join(str(content.get(key, "")) for key in ("title", "description", "caption"))
        categories = classify_educational(text)
        scope = classify_regional(
            municipio=content.get("municipio"),
            institution_city=content.get("institution_city"),
            campus_city=content.get("campus_city"),
            online=bool(content.get("online")),
            target_audience=content.get("target_audience"),
            institution_id=content.get("institution_id"),
        )
        return RegionalAnalysis(
            categories=categories,
            subcategory=event_subcategory(text),
            regional_scope=scope,
            public=is_public_scope(scope) and "irrelevant" not in categories,
            evidence_required=not content.get("evidence"),
        )