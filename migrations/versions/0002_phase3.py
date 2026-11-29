"""Fase 3: IA, documentos, embeddings e pgvector.

Revision ID: 0002_phase3
Revises: 0001_phase2
Create Date: 2026-11-29
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_phase3"
down_revision = "0001_phase2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document_extractions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("document_id", sa.String(36), nullable=False),
        sa.Column("document_version_id", sa.String(64), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("categorias", sa.JSON),
        sa.Column("dados", sa.JSON),
        sa.Column("evidencias", sa.JSON),
        sa.Column("metodo", sa.String(40), nullable=False, server_default="deterministico"),
        sa.Column("status_validacao", sa.String(40), nullable=False, server_default="pendente"),
        sa.Column("prompt_version", sa.String(80)),
        sa.Column("modelo", sa.String(120)),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_document_extractions_document", "document_extractions", ["document_id"])
    op.create_index("ix_document_extractions_hash", "document_extractions", ["content_hash"])
    op.create_index("ix_document_extractions_status", "document_extractions", ["status_validacao"])

    op.create_table(
        "document_chunks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("document_id", sa.String(36), nullable=False),
        sa.Column("document_version_id", sa.String(64), nullable=False),
        sa.Column("chunk_index", sa.Integer, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("page_start", sa.Integer),
        sa.Column("page_end", sa.Integer),
        sa.Column("section", sa.String(300)),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("token_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("metadados", sa.JSON),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_document_chunks_document", "document_chunks", ["document_id"])
    op.create_index("ix_document_chunks_hash", "document_chunks", ["content_hash"])
    op.create_index("ix_document_chunks_version", "document_chunks", ["document_version_id"])

    op.create_table(
        "document_embeddings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("chunk_id", sa.String(36), nullable=False),
        sa.Column("embedding", sa.JSON),
        sa.Column("provider", sa.String(80), nullable=False),
        sa.Column("model", sa.String(120), nullable=False),
        sa.Column("dimensions", sa.Integer, nullable=False),
        sa.Column("model_version", sa.String(80), nullable=False, server_default="v1"),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_document_embeddings_chunk", "document_embeddings", ["chunk_id"])
    op.create_index(
        "ix_document_embeddings_model",
        "document_embeddings",
        ["provider", "model", "model_version"],
    )

    op.create_table(
        "ai_processing_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("document_id", sa.String(36)),
        sa.Column("job_id", sa.String(36)),
        sa.Column("operacao", sa.String(80), nullable=False),
        sa.Column("provider", sa.String(80), nullable=False),
        sa.Column("model", sa.String(120), nullable=False),
        sa.Column("prompt_version", sa.String(80)),
        sa.Column("input_tokens", sa.Integer, nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer, nullable=False, server_default="0"),
        sa.Column("custo_estimado", sa.Float, nullable=False, server_default="0"),
        sa.Column("duracao", sa.Float),
        sa.Column("status", sa.String(40), nullable=False, server_default="ok"),
        sa.Column("erro", sa.Text),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_processing_runs_document", "ai_processing_runs", ["document_id"])
    op.create_index("ix_ai_processing_runs_job", "ai_processing_runs", ["job_id"])
    op.create_index("ix_ai_processing_runs_created", "ai_processing_runs", ["criado_em"])

    op.create_table(
        "ai_usage",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("provider", sa.String(80), nullable=False),
        sa.Column("model", sa.String(120), nullable=False),
        sa.Column("operacao", sa.String(80), nullable=False),
        sa.Column("document_id", sa.String(36)),
        sa.Column("job_id", sa.String(36)),
        sa.Column("session_id", sa.String(64)),
        sa.Column("input_tokens", sa.Integer, nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer, nullable=False, server_default="0"),
        sa.Column("embeddings", sa.Integer, nullable=False, server_default="0"),
        sa.Column("requisicoes", sa.Integer, nullable=False, server_default="1"),
        sa.Column("custo_estimado", sa.Float, nullable=False, server_default="0"),
        sa.Column("cache_hit", sa.Integer, nullable=False, server_default="0"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_usage_created", "ai_usage", ["criado_em"])
    op.create_index("ix_ai_usage_provider", "ai_usage", ["provider", "model"])
    op.create_index("ix_ai_usage_session", "ai_usage", ["session_id"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        op.execute("ALTER TABLE document_embeddings ADD COLUMN embedding_vector vector(1536)")
        op.execute(
            "CREATE INDEX ix_document_embeddings_vector "
            "ON document_embeddings USING hnsw (embedding_vector vector_cosine_ops)"
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_document_embeddings_vector")
        op.execute("ALTER TABLE document_embeddings DROP COLUMN IF EXISTS embedding_vector")
    for table in (
        "ai_usage",
        "ai_processing_runs",
        "document_embeddings",
        "document_chunks",
        "document_extractions",
    ):
        op.drop_table(table)