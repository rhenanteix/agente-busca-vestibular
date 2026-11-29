"""Indexação incremental de documentos."""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ...persistence.models import AIProcessingRun, DocumentExtraction
from ..config import AISettings
from ..costs import record_usage
from ..documents.chunker import chunk_document
from ..documents.extractor import extract_document
from ..documents.processor import ProcessedDocument
from ..observability import observe_ai
from ..providers.base import BaseProvider
from .repository import EmbeddingRepository
from .service import EmbeddingService


def _now() -> datetime:
    return datetime.now(timezone.utc)


def index_document(
    session: Session,
    document: ProcessedDocument,
    settings: AISettings,
    provider: BaseProvider | None = None,
) -> dict:
    started = time.perf_counter()
    extraction = extract_document(document, settings, provider)
    session.add(
        DocumentExtraction(
            document_id=extraction.document_id,
            document_version_id=extraction.document_version_id,
            content_hash=extraction.content_hash,
            categorias=extraction.categorias,
            dados={f.campo: f.valor for f in extraction.campos},
            evidencias=[e.model_dump() for f in extraction.campos for e in f.evidencias],
            metodo=extraction.metodo,
            status_validacao=extraction.status_validacao,
            prompt_version=extraction.prompt_version,
            modelo=extraction.modelo,
            criado_em=_now(),
        )
    )
    chunks = chunk_document(document)
    repository = EmbeddingRepository(session)
    saved_chunks = repository.save_chunks(
        document.document_id, document.document_version_id, chunks
    )
    service = EmbeddingService(settings, provider)
    vectors = service.embed([c.content for c in saved_chunks])
    for chunk, vector in zip(saved_chunks, vectors, strict=False):
        repository.save_embedding(
            chunk.id,
            chunk.content_hash,
            vector,
            settings.embedding_provider,
            settings.embedding_model,
            settings.embedding_dimensions,
        )
    session.add(
        AIProcessingRun(
            id=str(uuid.uuid4()),
            document_id=document.document_id,
            operacao="index_document",
            provider=settings.embedding_provider,
            model=settings.embedding_model,
            input_tokens=sum(c.token_count for c in saved_chunks),
            output_tokens=0,
            custo_estimado=0.0,
            duracao=0.0,
            status="ok",
            criado_em=_now(),
        )
    )
    session.flush()
    record_usage(
        session,
        provider=settings.embedding_provider,
        model=settings.embedding_model,
        operacao="index_document",
        embeddings=len(saved_chunks),
        document_id=document.document_id,
    )
    observe_ai(settings.embedding_provider, "index_document", "ok", started)
    return {
        "document_id": document.document_id,
        "version_id": document.document_version_id,
        "chunks": len(saved_chunks),
        "categories": extraction.categorias,
        "status": extraction.status_validacao,
    }
