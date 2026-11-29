"""Contratos dos provedores de IA."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


class ProviderError(RuntimeError):
    pass


@dataclass(slots=True)
class ChatMessage:
    role: str
    content: str


@dataclass(slots=True)
class ChatResult:
    text: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class EmbeddingResult:
    vectors: list[list[float]]
    model: str
    provider: str
    dimensions: int
    input_tokens: int = 0


@dataclass(slots=True)
class ProviderCapabilities:
    chat: bool
    structured_output: bool
    embeddings: bool
    reranking: bool
    streaming: bool
    tool_calling: bool


class BaseProvider:
    name = "base"
    capabilities = ProviderCapabilities(
        chat=False,
        structured_output=False,
        embeddings=False,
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
        raise ProviderError("Provedor não implementa chat")

    def embed(self, texts: list[str], *, model: str, dimensions: int) -> EmbeddingResult:
        raise ProviderError("Provedor não implementa embeddings")
