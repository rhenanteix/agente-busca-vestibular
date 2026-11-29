"""Fábrica de provedores."""

from __future__ import annotations

from ..config import AISettings
from .base import BaseProvider, ProviderError
from .mock import MockProvider
from .openai_compat import OpenAICompatibleProvider


def _build(settings: AISettings, provider: str) -> BaseProvider:
    if provider == "mock":
        return MockProvider()
    if provider in {"openai", "openai-compatible", "ollama"}:
        return OpenAICompatibleProvider(settings, name=provider)
    raise ProviderError(f"Provedor não implementado: {provider}")


def get_chat_provider(settings: AISettings) -> BaseProvider:
    return _build(settings, settings.provider)


def get_embedding_provider(settings: AISettings) -> BaseProvider:
    return _build(settings, settings.embedding_provider)
