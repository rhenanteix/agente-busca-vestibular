"""Contratos de adaptadores educacionais."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(slots=True)
class AdapterSpec:
    adapter_id: str
    institution_id: str | None
    region: str
    domains: list[str]
    capabilities: list[str]
    data_types: list[str]
    frequency_hours: int = 24
    extraction_strategy: str = "html"
    max_bytes: int = 25_000_000
    version: str = "1.0"
    maintainer: str | None = None
    enabled: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


class CollectorAdapter(Protocol):
    spec: AdapterSpec

    def collect(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        """Retorna registros normalizados, sem dados pessoais."""


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, CollectorAdapter] = {}

    def register(self, adapter: CollectorAdapter) -> None:
        self._adapters[adapter.spec.adapter_id] = adapter

    def get(self, adapter_id: str) -> CollectorAdapter | None:
        return self._adapters.get(adapter_id)

    def list(self, *, enabled_only: bool = False) -> list[AdapterSpec]:
        return [
            adapter.spec
            for adapter in self._adapters.values()
            if not enabled_only or adapter.spec.enabled
        ]

    def disable(self, adapter_id: str) -> None:
        adapter = self._adapters.get(adapter_id)
        if adapter:
            adapter.spec.enabled = False


registry = AdapterRegistry()