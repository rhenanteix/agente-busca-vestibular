"""Persistência de chunks e embeddings."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ...persistence.models import DocumentChunk, DocumentEmbedding
from ..documents.chunker import Chunk


class EmbeddingRepository:
    def __init__(self, session: Session):
        self.session = session

    def save_chunks(
        self, document_id: str, version_id: str, chunks: list[Chunk]
    ) -> list[DocumentChunk]:
        saved = []
        for chunk in chunks:
            existing = self.session.scalar(
                select(DocumentChunk).where(
                    DocumentChunk.document_id == document_id,
                    DocumentChunk.document_version_id == version_id,
                    DocumentChunk.content_hash == chunk.content_hash,
                )
            )
            if existing:
                saved.append(existing)
                continue
            row = DocumentChunk(
                id=str(uuid.uuid4()),
                document_id=document_id,
                document_version_id=version_id,
                chunk_index=chunk.index,
                content=chunk.content,
                page_start=chunk.page_start,
                page_end=chunk.page_end,
                section=chunk.section,
                content_hash=chunk.content_hash,
                token_count=chunk.token_count,
                metadados={},
            )
            self.session.add(row)
            saved.append(row)
        self.session.flush()
        return saved

    def save_embedding(
        self,
        chunk_id: str,
        content_hash: str,
        vector: list[float],
        provider: str,
        model: str,
        dimensions: int,
        model_version: str = "v1",
    ) -> DocumentEmbedding:
        existing = self.session.scalar(
            select(DocumentEmbedding).where(
                DocumentEmbedding.chunk_id == chunk_id,
                DocumentEmbedding.provider == provider,
                DocumentEmbedding.model == model,
                DocumentEmbedding.model_version == model_version,
            )
        )
        if existing:
            existing.embedding = vector
            existing.content_hash = content_hash
            self.session.flush()
            return existing
        row = DocumentEmbedding(
            id=str(uuid.uuid4()),
            chunk_id=chunk_id,
            embedding=vector,
            provider=provider,
            model=model,
            dimensions=dimensions,
            model_version=model_version,
            content_hash=content_hash,
        )
        self.session.add(row)
        self.session.flush()
        if self.session.get_bind().dialect.name == "postgresql":
            from sqlalchemy import text

            self.session.execute(
                text(
                    "UPDATE document_embeddings "
                    "SET embedding_vector = CAST(:embedding AS vector) WHERE id = :id"
                ),
                {"embedding": "[" + ",".join(str(v) for v in vector) + "]", "id": row.id},
            )
        return row
