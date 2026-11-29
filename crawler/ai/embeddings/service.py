"""Serviço de geração de embeddings."""

from __future__ import annotations

from ..config import AISettings
from ..providers.base import BaseProvider
from ..providers.factory import get_embedding_provider
from ..providers.mock import MockProvider


class EmbeddingService:
    def __init__(self, settings: AISettings, provider: BaseProvider | None = None):
        self.settings = settings
        self.provider = provider or (
            get_embedding_provider(settings) if settings.enabled else MockProvider()
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        result = self.provider.embed(
            texts,
            model=self.settings.embedding_model,
            dimensions=self.settings.embedding_dimensions,
        )
        return result.vectors
