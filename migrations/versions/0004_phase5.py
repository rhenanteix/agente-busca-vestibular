"""Fase 5: escopo regional, eventos educacionais e perfis sociais.

Revision ID: 0004_phase5
Revises: 0003_phase4
Create Date: 2026-11-29
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_phase5"
down_revision = "0003_phase4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("instituicoes") as batch:
        batch.add_column(sa.Column("sigla", sa.String(40)))
        batch.add_column(sa.Column("aliases", sa.JSON))
        batch.add_column(sa.Column("categoria", sa.String(80)))
        batch.add_column(sa.Column("portal_noticias", sa.String(500)))
        batch.add_column(sa.Column("portal_editais", sa.String(500)))
        batch.add_column(sa.Column("portal_eventos", sa.String(500)))
        batch.add_column(sa.Column("calendario", sa.String(500)))
        batch.add_column(sa.Column("api", sa.String(500)))
        batch.add_column(sa.Column("rss", sa.String(500)))
        batch.add_column(sa.Column("instagram", sa.String(200)))
        batch.add_column(sa.Column("facebook", sa.String(200)))
        batch.add_column(sa.Column("youtube", sa.String(200)))
        batch.add_column(sa.Column("contatos", sa.JSON))
        batch.add_column(sa.Column("ultima_verificacao", sa.DateTime(timezone=True)))

    with op.batch_alter_table("processos_seletivos") as batch:
        batch.add_column(sa.Column("municipio", sa.String(120)))
        batch.add_column(sa.Column("regional_scope", sa.String(40), server_default="regional"))

    with op.batch_alter_table("eventos") as batch:
        batch.add_column(sa.Column("subcategoria", sa.String(80)))
        batch.add_column(sa.Column("area", sa.String(120)))
        batch.add_column(sa.Column("modalidade", sa.String(80)))
        batch.add_column(sa.Column("municipio", sa.String(120)))
        batch.add_column(sa.Column("regional_scope", sa.String(40), server_default="regional"))
        batch.add_column(sa.Column("gratuito", sa.Boolean))
        batch.add_column(sa.Column("public_location", sa.String(300)))
        batch.add_column(sa.Column("online_url", sa.String(1000)))
        batch.add_column(sa.Column("registration_url", sa.String(1000)))
        batch.add_column(sa.Column("registration_start", sa.String(40)))
        batch.add_column(sa.Column("registration_end", sa.String(40)))
        batch.add_column(sa.Column("target_audience", sa.String(300)))
        batch.add_column(sa.Column("tags", sa.JSON))
        batch.add_column(sa.Column("source_references", sa.JSON))

    with op.batch_alter_table("oportunidades") as batch:
        batch.add_column(sa.Column("subcategoria", sa.String(80)))
        batch.add_column(sa.Column("municipio", sa.String(120)))
        batch.add_column(sa.Column("regional_scope", sa.String(40), server_default="regional"))
        batch.add_column(sa.Column("public_location", sa.String(300)))
        batch.add_column(sa.Column("online_url", sa.String(1000)))
        batch.add_column(sa.Column("source_references", sa.JSON))

    op.create_table(
        "social_profiles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36)),
        sa.Column("campus_id", sa.String(36)),
        sa.Column("platform", sa.String(40), nullable=False),
        sa.Column("username", sa.String(120), nullable=False),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("external_id", sa.String(120)),
        sa.Column("account_type", sa.String(80)),
        sa.Column("verification_status", sa.String(40), nullable=False, server_default="pendente"),
        sa.Column("provider", sa.String(80), nullable=False, server_default="manual"),
        sa.Column("permissions", sa.JSON),
        sa.Column("status", sa.String(40), nullable=False, server_default="ativo"),
        sa.Column("last_collected_at", sa.DateTime(timezone=True)),
        sa.Column("last_success_at", sa.DateTime(timezone=True)),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["instituicao_id"], ["instituicoes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["campus_id"], ["campi.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("platform", "username", name="uq_social_profiles_platform_username"),
    )
    op.create_index("ix_social_profiles_instituicao", "social_profiles", ["instituicao_id"])
    op.create_index("ix_social_profiles_status", "social_profiles", ["status"])

    op.create_table(
        "social_posts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("profile_id", sa.String(36), nullable=False),
        sa.Column("external_id", sa.String(120)),
        sa.Column("permalink", sa.String(1000)),
        sa.Column("caption", sa.Text),
        sa.Column("published_at", sa.String(40)),
        sa.Column("media_type", sa.String(40)),
        sa.Column("media_metadata", sa.JSON),
        sa.Column("image_urls", sa.JSON),
        sa.Column("content_hash", sa.String(64)),
        sa.Column("raw_excerpt", sa.Text),
        sa.Column("extraction_status", sa.String(40), nullable=False, server_default="pendente"),
        sa.Column("regional_scope", sa.String(40), nullable=False, server_default="unknown"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["profile_id"], ["social_profiles.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("profile_id", "external_id", name="uq_social_posts_profile_external"),
    )
    op.create_index("ix_social_posts_profile", "social_posts", ["profile_id"])
    op.create_index("ix_social_posts_published", "social_posts", ["published_at"])
    op.create_index("ix_social_posts_scope", "social_posts", ["regional_scope"])


def downgrade() -> None:
    op.drop_table("social_posts")
    op.drop_table("social_profiles")
    with op.batch_alter_table("oportunidades") as batch:
        batch.drop_column("source_references")
        batch.drop_column("online_url")
        batch.drop_column("public_location")
        batch.drop_column("regional_scope")
        batch.drop_column("municipio")
        batch.drop_column("subcategoria")
    with op.batch_alter_table("eventos") as batch:
        batch.drop_column("source_references")
        batch.drop_column("tags")
        batch.drop_column("target_audience")
        batch.drop_column("registration_end")
        batch.drop_column("registration_start")
        batch.drop_column("registration_url")
        batch.drop_column("online_url")
        batch.drop_column("public_location")
        batch.drop_column("gratuito")
        batch.drop_column("regional_scope")
        batch.drop_column("municipio")
        batch.drop_column("modalidade")
        batch.drop_column("area")
        batch.drop_column("subcategoria")
    with op.batch_alter_table("processos_seletivos") as batch:
        batch.drop_column("regional_scope")
        batch.drop_column("municipio")
    with op.batch_alter_table("instituicoes") as batch:
        batch.drop_column("ultima_verificacao")
        batch.drop_column("contatos")
        batch.drop_column("youtube")
        batch.drop_column("facebook")
        batch.drop_column("instagram")
        batch.drop_column("rss")
        batch.drop_column("api")
        batch.drop_column("calendario")
        batch.drop_column("portal_eventos")
        batch.drop_column("portal_editais")
        batch.drop_column("portal_noticias")
        batch.drop_column("categoria")
        batch.drop_column("aliases")
        batch.drop_column("sigla")