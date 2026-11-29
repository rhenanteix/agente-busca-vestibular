"""Fase 4: domínios educacionais, oportunidades, programas e notícias.

Revision ID: 0003_phase4
Revises: 0002_phase3
Create Date: 2026-11-29
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_phase4"
down_revision = "0002_phase3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "oportunidades",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36)),
        sa.Column("processo_seletivo_id", sa.String(36)),
        sa.Column("fonte_id", sa.String(36)),
        sa.Column("tipo", sa.String(80), nullable=False),
        sa.Column("categoria", sa.String(80)),
        sa.Column("titulo", sa.String(500), nullable=False),
        sa.Column("descricao", sa.Text),
        sa.Column("area", sa.String(120)),
        sa.Column("modalidade", sa.String(80)),
        sa.Column("turno", sa.String(80)),
        sa.Column("gratuito", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("valor", sa.String(80)),
        sa.Column("requisitos", sa.Text),
        sa.Column("inscricoes_inicio", sa.String(40)),
        sa.Column("inscricoes_fim", sa.String(40)),
        sa.Column("link_oficial", sa.String(1000)),
        sa.Column("evidencia", sa.JSON),
        sa.Column("confianca", sa.String(40), nullable=False, server_default="automatico"),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="publicado"),
        sa.Column("ultima_verificacao", sa.DateTime(timezone=True)),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["instituicao_id"], ["instituicoes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["processo_seletivo_id"], ["processos_seletivos.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["fonte_id"], ["fontes.id"], ondelete="SET NULL"),
    )
    for name, cols in {
        "ix_oportunidades_instituicao": ["instituicao_id"],
        "ix_oportunidades_tipo": ["tipo"],
        "ix_oportunidades_area": ["area"],
        "ix_oportunidades_modalidade": ["modalidade"],
        "ix_oportunidades_gratuito": ["gratuito"],
        "ix_oportunidades_situacao": ["situacao"],
        "ix_oportunidades_prazo": ["inscricoes_fim"],
        "ix_oportunidades_atualizado": ["atualizado_em"],
    }.items():
        op.create_index(name, "oportunidades", cols)

    op.create_table(
        "programas",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36)),
        sa.Column("nome", sa.String(300), nullable=False),
        sa.Column("tipo", sa.String(80)),
        sa.Column("categoria", sa.String(80)),
        sa.Column("area", sa.String(120)),
        sa.Column("modalidade", sa.String(80)),
        sa.Column("descricao", sa.Text),
        sa.Column("gratuito", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("link_oficial", sa.String(1000)),
        sa.Column("evidencia", sa.JSON),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="ativo"),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["instituicao_id"], ["instituicoes.id"], ondelete="SET NULL"),
    )
    for name, cols in {
        "ix_programas_instituicao": ["instituicao_id"],
        "ix_programas_tipo": ["tipo"],
        "ix_programas_categoria": ["categoria"],
        "ix_programas_area": ["area"],
        "ix_programas_situacao": ["situacao"],
    }.items():
        op.create_index(name, "programas", cols)

    op.create_table(
        "noticias",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36)),
        sa.Column("fonte_id", sa.String(36)),
        sa.Column("titulo", sa.String(500), nullable=False),
        sa.Column("resumo", sa.Text),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("categoria", sa.String(80)),
        sa.Column("publicado_em", sa.String(40)),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="publicado"),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["instituicao_id"], ["instituicoes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["fonte_id"], ["fontes.id"], ondelete="SET NULL"),
    )
    for name, cols in {
        "ix_noticias_instituicao": ["instituicao_id"],
        "ix_noticias_categoria": ["categoria"],
        "ix_noticias_publicado": ["publicado_em"],
        "ix_noticias_atualizado": ["atualizado_em"],
    }.items():
        op.create_index(name, "noticias", cols)


def downgrade() -> None:
    for table in ("noticias", "programas", "oportunidades"):
        op.drop_table(table)