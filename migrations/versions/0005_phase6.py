"""Fase 6: snapshots de qualidade e pgvector.

Revision ID: 0005_phase6
Revises: 0004_phase5
Create Date: 2026-11-29
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_phase6"
down_revision = "0004_phase5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "quality_snapshots",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(80)),
        sa.Column("schema_version", sa.String(20), nullable=False, server_default="1.0"),
        sa.Column("commit_sha", sa.String(64)),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_reference_at", sa.DateTime(timezone=True)),
        sa.Column("sources_evaluated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("sources_succeeded", sa.Integer, nullable=False, server_default="0"),
        sa.Column("sources_failed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("records_new", sa.Integer, nullable=False, server_default="0"),
        sa.Column("records_changed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("records_cancelled", sa.Integer, nullable=False, server_default="0"),
        sa.Column("records_reviewed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("metrics", sa.JSON),
        sa.Column("checksum", sa.String(64), nullable=False),
    )
    op.create_index("ix_quality_snapshots_generated", "quality_snapshots", ["generated_at"])
    op.create_index("ix_quality_snapshots_run", "quality_snapshots", ["run_id"])


def downgrade() -> None:
    op.drop_index("ix_quality_snapshots_run", table_name="quality_snapshots")
    op.drop_index("ix_quality_snapshots_generated", table_name="quality_snapshots")
    op.drop_table("quality_snapshots")