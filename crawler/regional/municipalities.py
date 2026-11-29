"""Municípios do escopo regional."""
from __future__ import annotations

from .scope import load_region


def list_municipios() -> list[dict[str, str]]:
    region = load_region()
    return [{"nome": nome, "estado": region.estado} for nome in region.municipios]


def normalize_municipio(value: str | None) -> str:
    from .scope import _normalize

    return _normalize(value)