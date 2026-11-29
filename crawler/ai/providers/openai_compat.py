"""Provedor compatível com a API OpenAI de chat e embeddings."""

from __future__ import annotations

import time

import httpx

from ..config import AISettings
from .base import (
    BaseProvider,
    ChatMessage,
    ChatResult,
    EmbeddingResult,
    ProviderCapabilities,
    ProviderError,
)


class OpenAICompatibleProvider(BaseProvider):
    name = "openai-compatible"
    capabilities = ProviderCapabilities(
        chat=True,
        structured_output=True,
        embeddings=True,
        reranking=False,
        streaming=False,
        tool_calling=True,
    )

    def __init__(self, settings: AISettings, name: str | None = None):
        self.settings = settings
        self.name = name or settings.provider
        self.base_url = (settings.base_url or "https://api.openai.com/v1").rstrip("/")

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.settings.api_key:
            headers["Authorization"] = f"Bearer {self.settings.api_key}"
        return headers

    def _request(self, path: str, payload: dict) -> dict:
        last_error: Exception | None = None
        for attempt in range(self.settings.max_retries + 1):
            try:
                response = httpx.post(
                    f"{self.base_url}/{path}",
                    json=payload,
                    headers=self._headers(),
                    timeout=self.settings.timeout_seconds,
                )
                if response.status_code >= 400:
                    raise ProviderError(f"HTTP {response.status_code}: {response.text[:300]}")
                return response.json()
            except (httpx.HTTPError, ProviderError) as exc:
                last_error = exc
                if attempt < self.settings.max_retries:
                    time.sleep(min(8, 2**attempt))
        raise ProviderError(str(last_error or "falha no provedor"))

    def chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str,
        temperature: float = 0.1,
        max_tokens: int = 1200,
    ) -> ChatResult:
        payload = {
            "model": model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        data = self._request("chat/completions", payload)
        choice = (data.get("choices") or [{}])[0]
        text = (choice.get("message") or {}).get("content", "")
        usage = data.get("usage") or {}
        return ChatResult(
            text=text,
            model=model,
            provider=self.name,
            input_tokens=int(usage.get("prompt_tokens") or 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
            raw=data,
        )

    def embed(self, texts: list[str], *, model: str, dimensions: int) -> EmbeddingResult:
        payload = {"model": model, "input": texts}
        if dimensions:
            payload["dimensions"] = dimensions
        data = self._request("embeddings", payload)
        vectors = [item.get("embedding", []) for item in data.get("data", [])]
        usage = data.get("usage") or {}
        return EmbeddingResult(
            vectors=vectors,
            model=model,
            provider=self.name,
            dimensions=len(vectors[0]) if vectors else dimensions,
            input_tokens=int(usage.get("prompt_tokens") or 0),
        )
