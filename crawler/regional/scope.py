"""Delimitação e validação do escopo regional."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REGIONAL = "regional"
REGIONAL_ONLINE = "regional_online"
REGIONAL_INSTITUTION = "regional_institution"
EXTERNAL_RELEVANT = "external_relevant"
OUT_OF_SCOPE = "out_of_scope"
UNKNOWN = "unknown"

PUBLIC_SCOPES = {REGIONAL, REGIONAL_ONLINE, REGIONAL_INSTITUTION, EXTERNAL_RELEVANT}
CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "regions" / "vale-do-ribeira.json"


@dataclass(slots=True)
class Region:
    id: str
    nome: str
    estado: str
    municipios: list[str]

    @property
    def normalized(self) -> set[str]:
        return {_normalize(m) for m in self.municipios}


def _normalize(value: str | None) -> str:
    import unicodedata

    text = unicodedata.normalize("NFD", str(value or ""))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").lower().strip()


@lru_cache
def load_region() -> Region:
    data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return Region(id=data["id"], nome=data["nome"], estado=data["estado"], municipios=data["municipios"])


def is_regional_municipio(municipio: str | None) -> bool:
    return _normalize(municipio) in load_region().normalized


def classify_regional(
    *,
    municipio: str | None = None,
    institution_city: str | None = None,
    campus_city: str | None = None,
    online: bool = False,
    target_audience: str | None = None,
    institution_id: str | None = None,
) -> str:
    cities = [municipio, institution_city, campus_city]
    if any(is_regional_municipio(city) for city in cities):
        return REGIONAL_ONLINE if online else REGIONAL
    if institution_id:
        return REGIONAL_INSTITUTION
    if online and target_audience and "comunidade" in target_audience.lower():
        return REGIONAL_ONLINE
    if target_audience and "regional" in target_audience.lower():
        return EXTERNAL_RELEVANT
    return UNKNOWN


def is_public_scope(scope: str) -> bool:
    return scope in PUBLIC_SCOPES