"""Provedores de IA independentes de fornecedor."""

from .base import (
    ChatMessage,
    ChatResult,
    EmbeddingResult,
    ProviderCapabilities,
    ProviderError,
)
from .factory import get_chat_provider, get_embedding_provider
from .mock import MockProvider
from .openai_compat import OpenAICompatibleProvider

__all__ = [
    "ChatMessage",
    "ChatResult",
    "EmbeddingResult",
    "MockProvider",
    "OpenAICompatibleProvider",
    "ProviderCapabilities",
    "ProviderError",
    "get_chat_provider",
    "get_embedding_provider",
]
