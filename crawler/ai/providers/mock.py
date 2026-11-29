"""Provedor simulado para testes e fallback determinístico."""

from __future__ import annotations

import hashlib
import math

from .base import BaseProvider, ChatMessage, ChatResult, EmbeddingResult, ProviderCapabilities


class MockProvider(BaseProvider):
    name = "mock"
    capabilities = ProviderCapabilities(
        chat=True,
        structured_output=True,
        embeddings=True,
        reranking=False,
        streaming=False,
        tool_calling=False,
    )

    def chat(
        self,
        messages: list[ChatMessage],
        *,
        model: str,
        temperature: float = 0.1,
        max_tokens: int = 1200,
    ) -> ChatResult:
        prompt = "\n".join(m.content for m in messages)
        if "JSON" in prompt or "json" in prompt:
            text = '{"status":"mock","message":"extração simulada"}'
        else:
            text = "Não encontrei informações oficiais suficientes para confirmar esse dado."
        return ChatResult(
            text=text,
            model=model,
            provider=self.name,
            input_tokens=max(1, len(prompt) // 4),
            output_tokens=max(1, len(text) // 4),
        )

    def embed(self, texts: list[str], *, model: str, dimensions: int) -> EmbeddingResult:
        vectors = []
        for text in texts:
            digest = hashlib.sha256(f"{model}:{text}".encode()).digest()
            values = []
            for i in range(dimensions):
                byte = digest[i % len(digest)]
                values.append((byte / 255.0) * 2.0 - 1.0)
            norm = math.sqrt(sum(v * v for v in values)) or 1.0
            vectors.append([v / norm for v in values])
        return EmbeddingResult(
            vectors=vectors,
            model=model,
            provider=self.name,
            dimensions=dimensions,
            input_tokens=sum(max(1, len(t) // 4) for t in texts),
        )
