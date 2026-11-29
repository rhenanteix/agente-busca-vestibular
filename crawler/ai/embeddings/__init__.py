"""Embeddings e indexação vetorial."""

from .indexer import index_document
from .repository import EmbeddingRepository
from .service import EmbeddingService

__all__ = ["EmbeddingRepository", "EmbeddingService", "index_document"]
