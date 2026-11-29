"""Fase 2 schema inicial

Revision ID: 0001_phase2
Revises:
Create Date: 2026-11-29
"""
import sqlalchemy as sa
from alembic import op

revision = "0001_phase2"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "instituicoes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("nome_oficial", sa.String(300), nullable=False),
        sa.Column("nome_abreviado", sa.String(120)),
        sa.Column("tipo", sa.String(80)),
        sa.Column("natureza", sa.String(40)),
        sa.Column("site_oficial", sa.String(500)),
        sa.Column("cidade", sa.String(120)),
        sa.Column("estado", sa.String(2)),
        sa.Column("abrangencia", sa.String(40)),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="ativa"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("nome_oficial", name="uq_instituicoes_nome_oficial"),
    )
    op.create_index("ix_instituicoes_cidade", "instituicoes", ["cidade"])
    op.create_index("ix_instituicoes_estado", "instituicoes", ["estado"])
    op.create_index("ix_instituicoes_natureza", "instituicoes", ["natureza"])

    op.create_table(
        "campi",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("nome", sa.String(200), nullable=False),
        sa.Column("cidade", sa.String(120)),
        sa.Column("estado", sa.String(2)),
        sa.Column("endereco", sa.String(400)),
        sa.Column("site_oficial", sa.String(500)),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="ativo"),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("instituicao_id", "nome", name="uq_campi_instituicao_nome"),
    )
    op.create_index("ix_campi_instituicao", "campi", ["instituicao_id"])
    op.create_index("ix_campi_cidade", "campi", ["cidade"])
    op.create_index("ix_campi_estado", "campi", ["estado"])

    op.create_table(
        "fontes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("nome", sa.String(300), nullable=False),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="SET NULL")),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("tipo_coletor", sa.String(80)),
        sa.Column("prioridade", sa.Integer, nullable=False, server_default="3"),
        sa.Column("intervalo_coleta_horas", sa.Float, nullable=False, server_default="24"),
        sa.Column("ultima_execucao", sa.DateTime(timezone=True)),
        sa.Column("ultima_execucao_sucesso", sa.DateTime(timezone=True)),
        sa.Column("falhas_consecutivas", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status", sa.String(40), nullable=False, server_default="OK"),
        sa.Column("etag", sa.String(200)),
        sa.Column("last_modified", sa.String(100)),
        sa.Column("hash_conteudo", sa.String(64)),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("url", name="uq_fontes_url"),
    )
    op.create_index("ix_fontes_status", "fontes", ["status"])
    op.create_index("ix_fontes_prioridade", "fontes", ["prioridade"])
    op.create_index("ix_fontes_atualizado", "fontes", ["atualizado_em"])

    op.create_table(
        "cursos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campus_id", sa.String(36), sa.ForeignKey("campi.id", ondelete="SET NULL")),
        sa.Column("nome", sa.String(300), nullable=False),
        sa.Column("grau", sa.String(80)),
        sa.Column("modalidade", sa.String(80)),
        sa.Column("turno", sa.String(80)),
        sa.Column("duracao", sa.String(80)),
        sa.Column("carga_horaria", sa.String(80)),
        sa.Column("mensalidade", sa.String(80)),
        sa.Column("formas_ingresso", sa.JSON),
        sa.Column("link_oficial", sa.String(500)),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="ativo"),
        sa.Column("ultima_verificacao", sa.DateTime(timezone=True)),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
    )
    for name, cols in {
        "ix_cursos_instituicao": ["instituicao_id"],
        "ix_cursos_campus": ["campus_id"],
        "ix_cursos_modalidade": ["modalidade"],
        "ix_cursos_turno": ["turno"],
        "ix_cursos_grau": ["grau"],
        "ix_cursos_atualizado": ["atualizado_em"],
    }.items():
        op.create_index(name, "cursos", cols)

    op.create_table(
        "processos_seletivos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campus_id", sa.String(36), sa.ForeignKey("campi.id", ondelete="SET NULL")),
        sa.Column("nome", sa.String(300), nullable=False),
        sa.Column("edicao", sa.String(120)),
        sa.Column("ano", sa.Integer),
        sa.Column("semestre", sa.Integer),
        sa.Column("numero_edital", sa.String(120)),
        sa.Column("tipo_ingresso", sa.String(80)),
        sa.Column("vagas", sa.String(80)),
        sa.Column("inscricoes_inicio", sa.String(40)),
        sa.Column("inscricoes_fim", sa.String(40)),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="previsto"),
        sa.Column("link_oficial", sa.String(500)),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
    )
    for name, cols in {
        "ix_processos_instituicao": ["instituicao_id"],
        "ix_processos_campus": ["campus_id"],
        "ix_processos_ano": ["ano"],
        "ix_processos_situacao": ["situacao"],
        "ix_processos_inscricoes": ["inscricoes_inicio", "inscricoes_fim"],
    }.items():
        op.create_index(name, "processos_seletivos", cols)

    op.create_table(
        "eventos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("processo_seletivo_id", sa.String(36), sa.ForeignKey("processos_seletivos.id", ondelete="SET NULL")),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="SET NULL")),
        sa.Column("fonte_id", sa.String(36), sa.ForeignKey("fontes.id", ondelete="SET NULL")),
        sa.Column("categoria", sa.String(80)),
        sa.Column("tipo", sa.String(80)),
        sa.Column("titulo", sa.String(500), nullable=False),
        sa.Column("descricao", sa.Text),
        sa.Column("inicio", sa.String(40)),
        sa.Column("fim", sa.String(40)),
        sa.Column("status", sa.String(40), nullable=False, server_default="automatico"),
        sa.Column("confianca", sa.String(40), nullable=False, server_default="automatico"),
        sa.Column("evidencia", sa.JSON),
        sa.Column("situacao_publicacao", sa.String(40), nullable=False, server_default="publicado"),
        sa.Column("ultima_verificacao", sa.DateTime(timezone=True)),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
    )
    for name, cols in {
        "ix_eventos_instituicao": ["instituicao_id"],
        "ix_eventos_categoria": ["categoria"],
        "ix_eventos_tipo": ["tipo"],
        "ix_eventos_status": ["status"],
        "ix_eventos_confianca": ["confianca"],
        "ix_eventos_inicio": ["inicio"],
        "ix_eventos_fim": ["fim"],
        "ix_eventos_fonte": ["fonte_id"],
        "ix_eventos_atualizado": ["atualizado_em"],
        "ix_eventos_publicacao": ["situacao_publicacao"],
    }.items():
        op.create_index(name, "eventos", cols)

    op.create_table(
        "documentos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="SET NULL")),
        sa.Column("processo_seletivo_id", sa.String(36), sa.ForeignKey("processos_seletivos.id", ondelete="SET NULL")),
        sa.Column("titulo", sa.String(500), nullable=False),
        sa.Column("numero", sa.String(120)),
        sa.Column("tipo", sa.String(80)),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("mime_type", sa.String(120)),
        sa.Column("sha256", sa.String(64)),
        sa.Column("data_publicacao", sa.String(40)),
        sa.Column("data_coleta", sa.DateTime(timezone=True)),
        sa.Column("versao", sa.Integer, nullable=False, server_default="1"),
        sa.Column("tamanho", sa.Integer),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="ativo"),
        sa.Column("metadados", sa.JSON),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("url", "versao", name="uq_documentos_url_versao"),
    )
    for name, cols in {
        "ix_documentos_instituicao": ["instituicao_id"],
        "ix_documentos_processo": ["processo_seletivo_id"],
        "ix_documentos_tipo": ["tipo"],
        "ix_documentos_sha256": ["sha256"],
        "ix_documentos_data": ["data_publicacao"],
    }.items():
        op.create_index(name, "documentos", cols)

    op.create_table(
        "bolsas",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="SET NULL")),
        sa.Column("nome", sa.String(300), nullable=False),
        sa.Column("categoria", sa.String(80)),
        sa.Column("descricao", sa.Text),
        sa.Column("valor", sa.String(80)),
        sa.Column("requisitos", sa.Text),
        sa.Column("inscricoes_inicio", sa.String(40)),
        sa.Column("inscricoes_fim", sa.String(40)),
        sa.Column("link_oficial", sa.String(500)),
        sa.Column("situacao", sa.String(40), nullable=False, server_default="previsto"),
        sa.Column("evidencia", sa.JSON),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
    )
    for name, cols in {
        "ix_bolsas_instituicao": ["instituicao_id"],
        "ix_bolsas_categoria": ["categoria"],
        "ix_bolsas_situacao": ["situacao"],
        "ix_bolsas_prazo": ["inscricoes_fim"],
    }.items():
        op.create_index(name, "bolsas", cols)

    op.create_table(
        "calendarios",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("instituicao_id", sa.String(36), sa.ForeignKey("instituicoes.id", ondelete="SET NULL")),
        sa.Column("ano", sa.Integer, nullable=False),
        sa.Column("semestre", sa.Integer, nullable=False),
        sa.Column("descricao", sa.Text),
        sa.Column("url_pdf", sa.String(1000)),
        sa.Column("data_inicio", sa.String(40)),
        sa.Column("data_fim", sa.String(40)),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("instituicao_id", "ano", "semestre", name="uq_calendarios_periodo"),
    )
    op.create_index("ix_calendarios_instituicao", "calendarios", ["instituicao_id"])
    op.create_index("ix_calendarios_ano", "calendarios", ["ano"])

    op.create_table(
        "execucoes",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(36)),
        sa.Column("inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fim", sa.DateTime(timezone=True)),
        sa.Column("duracao", sa.Float),
        sa.Column("status", sa.String(40), nullable=False, server_default="EXECUTANDO"),
        sa.Column("eventos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("novidades", sa.Integer, nullable=False, server_default="0"),
        sa.Column("links", sa.Integer, nullable=False, server_default="0"),
        sa.Column("falhas", sa.Integer, nullable=False, server_default="0"),
    )
    op.create_index("ix_execucoes_inicio", "execucoes", ["inicio"])
    op.create_index("ix_execucoes_status", "execucoes", ["status"])

    op.create_table(
        "historico",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("evento_id", sa.String(36), sa.ForeignKey("eventos.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("acao", sa.String(80), nullable=False),
        sa.Column("antes", sa.JSON),
        sa.Column("depois", sa.JSON),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("autor", sa.String(120), nullable=False, server_default="crawler"),
    )
    op.create_index("ix_historico_evento", "historico", ["evento_id"])
    op.create_index("ix_historico_criado", "historico", ["criado_em"])

    op.create_table(
        "revisoes",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("evento_id", sa.String(36), sa.ForeignKey("eventos.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("evidencia", sa.JSON),
        sa.Column("motivo", sa.String(200), nullable=False),
        sa.Column("status", sa.String(40), nullable=False, server_default="pendente"),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolvido_em", sa.DateTime(timezone=True)),
        sa.Column("autor", sa.String(120)),
    )
    op.create_index("ix_revisoes_evento", "revisoes", ["evento_id"])
    op.create_index("ix_revisoes_status", "revisoes", ["status"])

    op.create_table(
        "webhook_entregas",
        sa.Column("idempotencia_key", sa.String(64), primary_key=True),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("payload_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("tentativas", sa.Integer, nullable=False, server_default="0"),
        sa.Column("erro", sa.Text),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_webhook_status", "webhook_entregas", ["status"])

    op.create_table(
        "fontes_execucoes",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("execucao_id", sa.Integer),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("inicio", sa.DateTime(timezone=True)),
        sa.Column("fim", sa.DateTime(timezone=True)),
        sa.Column("duracao", sa.Float),
        sa.Column("status", sa.String(40)),
        sa.Column("eventos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("novidades", sa.Integer, nullable=False, server_default="0"),
        sa.Column("links", sa.Integer, nullable=False, server_default="0"),
        sa.Column("falhas", sa.Integer, nullable=False, server_default="0"),
        sa.Column("erro", sa.Text),
    )
    op.create_index("ix_fontes_execucoes_execucao", "fontes_execucoes", ["execucao_id"])
    op.create_index("ix_fontes_execucoes_url", "fontes_execucoes", ["url"])

    op.create_table(
        "eventos_aliases",
        sa.Column("alias", sa.String(64), primary_key=True),
        sa.Column("evento_id", sa.String(36), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_eventos_aliases_evento", "eventos_aliases", ["evento_id"])

    op.create_table(
        "jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tipo", sa.String(80), nullable=False),
        sa.Column("fonte", sa.String(300)),
        sa.Column("prioridade", sa.Integer, nullable=False, server_default="3"),
        sa.Column("status", sa.String(40), nullable=False, server_default="pending"),
        sa.Column("tentativas", sa.Integer, nullable=False, server_default="0"),
        sa.Column("limite_tentativas", sa.Integer, nullable=False, server_default="3"),
        sa.Column("proxima_tentativa", sa.DateTime(timezone=True)),
        sa.Column("resultado", sa.JSON),
        sa.Column("erro", sa.Text),
        sa.Column("idempotencia_key", sa.String(64), unique=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("iniciado_em", sa.DateTime(timezone=True)),
        sa.Column("finalizado_em", sa.DateTime(timezone=True)),
        sa.Column("heartbeat_em", sa.DateTime(timezone=True)),
        sa.Column("lease_em", sa.DateTime(timezone=True)),
    )
    for name, cols in {
        "ix_jobs_status": ["status"],
        "ix_jobs_prioridade": ["prioridade"],
        "ix_jobs_proxima": ["proxima_tentativa"],
        "ix_jobs_idempotencia": ["idempotencia_key"],
    }.items():
        op.create_index(name, "jobs", cols)

    op.create_table(
        "cache_entries",
        sa.Column("url", sa.String(1000), primary_key=True),
        sa.Column("etag", sa.String(200)),
        sa.Column("last_modified", sa.String(100)),
        sa.Column("hash_conteudo", sa.String(64)),
        sa.Column("status_code", sa.Integer),
        sa.Column("content_type", sa.String(120)),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_em", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_cache_expires", "cache_entries", ["expires_em"])


def downgrade() -> None:
    for table in (
        "cache_entries",
        "jobs",
        "eventos_aliases",
        "fontes_execucoes",
        "webhook_entregas",
        "revisoes",
        "historico",
        "execucoes",
        "calendarios",
        "bolsas",
        "documentos",
        "eventos",
        "processos_seletivos",
        "cursos",
        "fontes",
        "campi",
        "instituicoes",
    ):
        op.drop_table(table)