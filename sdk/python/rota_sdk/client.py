"""Cliente Python da Rota Education API."""
from __future__ import annotations

from typing import Any

import httpx


class RotaClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        *,
        api_key: str | None = None,
        timeout: float = 20.0,
        transport: httpx.BaseTransport | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        headers = {"Accept": "application/json"}
        if api_key:
            headers["X-API-Key"] = api_key
        self._client = httpx.Client(base_url=self.base_url, headers=headers, timeout=timeout, transport=transport)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> RotaClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def get(self, path: str, **params: Any) -> Any:
        response = self._client.get(path, params=params)
        response.raise_for_status()
        if response.status_code == 204:
            return None
        return response.json()

    def health(self) -> Any:
        return self.get("/health")

    def institutions(self, **params: Any) -> Any:
        return self.get("/api/v1/instituicoes", **params)

    def courses(self, **params: Any) -> Any:
        return self.get("/api/v1/cursos", **params)

    def admissions(self, **params: Any) -> Any:
        return self.get("/api/v1/processos-seletivos", **params)

    def opportunities(self, **params: Any) -> Any:
        return self.get("/api/v1/oportunidades", **params)

    def scholarships(self, **params: Any) -> Any:
        return self.get("/api/v1/bolsas", **params)

    def events(self, **params: Any) -> Any:
        return self.get("/api/v1/eventos", **params)

    def datasets(self) -> Any:
        return self.get("/api/v1/datasets")

    def changes(self, **params: Any) -> Any:
        return self.get("/api/v1/changes", **params)

    def regional_events(self, **params: Any) -> Any:
        return self.get("/api/v1/eventos", **{"regional_scope": "regional", **params})

    def free_events(self, **params: Any) -> Any:
        return self.get("/api/v1/eventos/gratuitos", **params)

    def open_admissions(self, **params: Any) -> Any:
        return self.get("/api/v1/processos-seletivos/abertos", **params)

    def community_opportunities(self, **params: Any) -> Any:
        return self.get("/api/v1/eventos/comunidade", **params)

    def regional_calendar(self, **params: Any) -> Any:
        return self.get("/api/v1/calendario/regional", **params)

    def intelligence(self, **params: Any) -> Any:
        return self.get("/api/v1/intelligence/overview", **params)

    def transparency_summary(self, **params: Any) -> Any:
        return self.get("/api/v1/transparency/summary", **params)

    def transparency_quality(self, **params: Any) -> Any:
        return self.get("/api/v1/transparency/quality", **params)

    def transparency_coverage(self, **params: Any) -> Any:
        return self.get("/api/v1/transparency/coverage", **params)

    def transparency_freshness(self, **params: Any) -> Any:
        return self.get("/api/v1/transparency/freshness", **params)

    def transparency_sources(self, **params: Any) -> Any:
        return self.get("/api/v1/transparency/sources", **params)

    def transparency_history(self, **params: Any) -> Any:
        return self.get("/api/v1/transparency/history", **params)

    def transparency_updates(self, **params: Any) -> Any:
        return self.get("/api/v1/transparency/updates", **params)

    def transparency_methodology(self) -> Any:
        return self.get("/api/v1/transparency/methodology")

    def event_evidences(self, evento_id: str) -> Any:
        return self.get(f"/api/v1/eventos/{evento_id}/evidencias")

    def event_history(self, evento_id: str) -> Any:
        return self.get(f"/api/v1/eventos/{evento_id}/historico")