"""Modelos de persistência da Fase 2.

Os nomes físicos são novos e coexistem com o schema SQLite legado. Datas e
timestamps são mantidos como texto ISO para preservar a migração histórica sem
perda de precisão e para manter compatibilidade com os exports da Fase 1.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Institution(Base):
    __tablename__ = "instituicoes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    nome_oficial: Mapped[str] = mapped_column(String(300), nullable=False)
    nome_abreviado: Mapped[str | None] = mapped_column(String(120))
    tipo: Mapped[str | None] = mapped_column(String(80))
    natureza: Mapped[str | None] = mapped_column(String(40))
    site_oficial: Mapped[str | None] = mapped_column(String(500))
    cidade: Mapped[str | None] = mapped_column(String(120))
    estado: Mapped[str | None] = mapped_column(String(2))
    abrangencia: Mapped[str | None] = mapped_column(String(40))
    sigla: Mapped[str | None] = mapped_column(String(40))
    aliases: Mapped[list[str] | None] = mapped_column(JSON)
    categoria: Mapped[str | None] = mapped_column(String(80))
    site_oficial: Mapped[str | None] = mapped_column(String(500))
    portal_noticias: Mapped[str | None] = mapped_column(String(500))
    portal_editais: Mapped[str | None] = mapped_column(String(500))
    portal_eventos: Mapped[str | None] = mapped_column(String(500))
    calendario: Mapped[str | None] = mapped_column(String(500))
    api: Mapped[str | None] = mapped_column(String(500))
    rss: Mapped[str | None] = mapped_column(String(500))
    instagram: Mapped[str | None] = mapped_column(String(200))
    facebook: Mapped[str | None] = mapped_column(String(200))
    youtube: Mapped[str | None] = mapped_column(String(200))
    contatos: Mapped[dict | None] = mapped_column(JSON)
    ultima_verificacao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    situacao: Mapped[str] = mapped_column(String(40), default="ativa")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    campi: Mapped[list[Campus]] = relationship(back_populates="instituicao")
    cursos: Mapped[list[Course]] = relationship(back_populates="instituicao")

    __table_args__ = (
        UniqueConstraint("nome_oficial", name="uq_instituicoes_nome_oficial"),
        Index("ix_instituicoes_cidade", "cidade"),
        Index("ix_instituicoes_estado", "estado"),
        Index("ix_instituicoes_natureza", "natureza"),
    )


class Campus(Base):
    __tablename__ = "campi"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="RESTRICT"), nullable=False
    )
    nome: Mapped[str] = mapped_column(String(200), nullable=False)
    cidade: Mapped[str | None] = mapped_column(String(120))
    estado: Mapped[str | None] = mapped_column(String(2))
    endereco: Mapped[str | None] = mapped_column(String(400))
    site_oficial: Mapped[str | None] = mapped_column(String(500))
    situacao: Mapped[str] = mapped_column(String(40), default="ativo")
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    instituicao: Mapped[Institution] = relationship(back_populates="campi")

    __table_args__ = (
        UniqueConstraint("instituicao_id", "nome", name="uq_campi_instituicao_nome"),
        Index("ix_campi_instituicao", "instituicao_id"),
        Index("ix_campi_cidade", "cidade"),
        Index("ix_campi_estado", "estado"),
    )


class Course(Base):
    __tablename__ = "cursos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="RESTRICT"), nullable=False
    )
    campus_id: Mapped[str | None] = mapped_column(ForeignKey("campi.id", ondelete="SET NULL"))
    nome: Mapped[str] = mapped_column(String(300), nullable=False)
    grau: Mapped[str | None] = mapped_column(String(80))
    modalidade: Mapped[str | None] = mapped_column(String(80))
    turno: Mapped[str | None] = mapped_column(String(80))
    duracao: Mapped[str | None] = mapped_column(String(80))
    carga_horaria: Mapped[str | None] = mapped_column(String(80))
    mensalidade: Mapped[str | None] = mapped_column(String(80))
    formas_ingresso: Mapped[list[str] | None] = mapped_column(JSON)
    link_oficial: Mapped[str | None] = mapped_column(String(500))
    situacao: Mapped[str] = mapped_column(String(40), default="ativo")
    ultima_verificacao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    instituicao: Mapped[Institution] = relationship(back_populates="cursos")
    campus: Mapped[Campus | None] = relationship()

    __table_args__ = (
        Index("ix_cursos_instituicao", "instituicao_id"),
        Index("ix_cursos_campus", "campus_id"),
        Index("ix_cursos_cidade", "instituicao_id"),
        Index("ix_cursos_modalidade", "modalidade"),
        Index("ix_cursos_turno", "turno"),
        Index("ix_cursos_grau", "grau"),
        Index("ix_cursos_atualizado", "atualizado_em"),
    )


class ProcessoSeletivo(Base):
    __tablename__ = "processos_seletivos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="RESTRICT"), nullable=False
    )
    campus_id: Mapped[str | None] = mapped_column(ForeignKey("campi.id", ondelete="SET NULL"))
    nome: Mapped[str] = mapped_column(String(300), nullable=False)
    edicao: Mapped[str | None] = mapped_column(String(120))
    ano: Mapped[int | None] = mapped_column(Integer)
    semestre: Mapped[int | None] = mapped_column(Integer)
    numero_edital: Mapped[str | None] = mapped_column(String(120))
    tipo_ingresso: Mapped[str | None] = mapped_column(String(80))
    vagas: Mapped[str | None] = mapped_column(String(80))
    municipio: Mapped[str | None] = mapped_column(String(120))
    regional_scope: Mapped[str] = mapped_column(String(40), default="regional")
    inscricoes_inicio: Mapped[str | None] = mapped_column(String(40))
    inscricoes_fim: Mapped[str | None] = mapped_column(String(40))
    situacao: Mapped[str] = mapped_column(String(40), default="previsto")
    link_oficial: Mapped[str | None] = mapped_column(String(500))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    instituicao: Mapped[Institution] = relationship()
    campus: Mapped[Campus | None] = relationship()

    __table_args__ = (
        Index("ix_processos_instituicao", "instituicao_id"),
        Index("ix_processos_campus", "campus_id"),
        Index("ix_processos_ano", "ano"),
        Index("ix_processos_situacao", "situacao"),
        Index("ix_processos_inscricoes", "inscricoes_inicio", "inscricoes_fim"),
    )


class Evento(Base):
    __tablename__ = "eventos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    processo_seletivo_id: Mapped[str | None] = mapped_column(
        ForeignKey("processos_seletivos.id", ondelete="SET NULL")
    )
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    fonte_id: Mapped[str | None] = mapped_column(ForeignKey("fontes.id", ondelete="SET NULL"))
    categoria: Mapped[str | None] = mapped_column(String(80))
    tipo: Mapped[str | None] = mapped_column(String(80))
    subcategoria: Mapped[str | None] = mapped_column(String(80))
    area: Mapped[str | None] = mapped_column(String(120))
    modalidade: Mapped[str | None] = mapped_column(String(80))
    municipio: Mapped[str | None] = mapped_column(String(120))
    regional_scope: Mapped[str] = mapped_column(String(40), default="regional")
    gratuito: Mapped[bool | None] = mapped_column(Boolean)
    public_location: Mapped[str | None] = mapped_column(String(300))
    online_url: Mapped[str | None] = mapped_column(String(1000))
    registration_url: Mapped[str | None] = mapped_column(String(1000))
    registration_start: Mapped[str | None] = mapped_column(String(40))
    registration_end: Mapped[str | None] = mapped_column(String(40))
    target_audience: Mapped[str | None] = mapped_column(String(300))
    tags: Mapped[list[str] | None] = mapped_column(JSON)
    source_references: Mapped[list[dict] | None] = mapped_column(JSON)
    titulo: Mapped[str] = mapped_column(String(500), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    inicio: Mapped[str | None] = mapped_column(String(40))
    fim: Mapped[str | None] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(40), default="automatico")
    confianca: Mapped[str] = mapped_column(String(40), default="automatico")
    evidencia: Mapped[dict | None] = mapped_column(JSON)
    situacao_publicacao: Mapped[str] = mapped_column(String(40), default="publicado")
    ultima_verificacao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    instituicao: Mapped[Institution | None] = relationship()
    fonte: Mapped[Fonte | None] = relationship()
    historico: Mapped[list[Historico]] = relationship(back_populates="evento")

    __table_args__ = (
        Index("ix_eventos_instituicao", "instituicao_id"),
        Index("ix_eventos_categoria", "categoria"),
        Index("ix_eventos_tipo", "tipo"),
        Index("ix_eventos_status", "status"),
        Index("ix_eventos_confianca", "confianca"),
        Index("ix_eventos_inicio", "inicio"),
        Index("ix_eventos_fim", "fim"),
        Index("ix_eventos_fonte", "fonte_id"),
        Index("ix_eventos_atualizado", "atualizado_em"),
        Index("ix_eventos_publicacao", "situacao_publicacao"),
    )


class Documento(Base):
    __tablename__ = "documentos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    processo_seletivo_id: Mapped[str | None] = mapped_column(
        ForeignKey("processos_seletivos.id", ondelete="SET NULL")
    )
    titulo: Mapped[str] = mapped_column(String(500), nullable=False)
    numero: Mapped[str | None] = mapped_column(String(120))
    tipo: Mapped[str | None] = mapped_column(String(80))
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(120))
    sha256: Mapped[str | None] = mapped_column(String(64))
    data_publicacao: Mapped[str | None] = mapped_column(String(40))
    data_coleta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    versao: Mapped[int] = mapped_column(Integer, default=1)
    tamanho: Mapped[int | None] = mapped_column(Integer)
    situacao: Mapped[str] = mapped_column(String(40), default="ativo")
    metadados: Mapped[dict | None] = mapped_column(JSON)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("url", "versao", name="uq_documentos_url_versao"),
        Index("ix_documentos_instituicao", "instituicao_id"),
        Index("ix_documentos_processo", "processo_seletivo_id"),
        Index("ix_documentos_tipo", "tipo"),
        Index("ix_documentos_sha256", "sha256"),
        Index("ix_documentos_data", "data_publicacao"),
    )


class Bolsa(Base):
    __tablename__ = "bolsas"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    nome: Mapped[str] = mapped_column(String(300), nullable=False)
    categoria: Mapped[str | None] = mapped_column(String(80))
    descricao: Mapped[str | None] = mapped_column(Text)
    valor: Mapped[str | None] = mapped_column(String(80))
    requisitos: Mapped[str | None] = mapped_column(Text)
    inscricoes_inicio: Mapped[str | None] = mapped_column(String(40))
    inscricoes_fim: Mapped[str | None] = mapped_column(String(40))
    link_oficial: Mapped[str | None] = mapped_column(String(500))
    situacao: Mapped[str] = mapped_column(String(40), default="previsto")
    evidencia: Mapped[dict | None] = mapped_column(JSON)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_bolsas_instituicao", "instituicao_id"),
        Index("ix_bolsas_categoria", "categoria"),
        Index("ix_bolsas_situacao", "situacao"),
        Index("ix_bolsas_prazo", "inscricoes_fim"),
    )


class Calendario(Base):
    __tablename__ = "calendarios"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    semestre: Mapped[int] = mapped_column(Integer, nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    url_pdf: Mapped[str | None] = mapped_column(String(1000))
    data_inicio: Mapped[str | None] = mapped_column(String(40))
    data_fim: Mapped[str | None] = mapped_column(String(40))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("instituicao_id", "ano", "semestre", name="uq_calendarios_periodo"),
        Index("ix_calendarios_instituicao", "instituicao_id"),
        Index("ix_calendarios_ano", "ano"),
    )


class Fonte(Base):
    __tablename__ = "fontes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    nome: Mapped[str] = mapped_column(String(300), nullable=False)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    tipo_coletor: Mapped[str | None] = mapped_column(String(80))
    prioridade: Mapped[int] = mapped_column(Integer, default=3)
    intervalo_coleta_horas: Mapped[float] = mapped_column(Float, default=24)
    ultima_execucao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ultima_execucao_sucesso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    falhas_consecutivas: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(40), default="OK")
    etag: Mapped[str | None] = mapped_column(String(200))
    last_modified: Mapped[str | None] = mapped_column(String(100))
    hash_conteudo: Mapped[str | None] = mapped_column(String(64))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("url", name="uq_fontes_url"),
        Index("ix_fontes_status", "status"),
        Index("ix_fontes_prioridade", "prioridade"),
        Index("ix_fontes_atualizado", "atualizado_em"),
    )


class Execucao(Base):
    __tablename__ = "execucoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str | None] = mapped_column(String(36))
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    fim: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duracao: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(40), default="EXECUTANDO")
    eventos: Mapped[int] = mapped_column(Integer, default=0)
    novidades: Mapped[int] = mapped_column(Integer, default=0)
    links: Mapped[int] = mapped_column(Integer, default=0)
    falhas: Mapped[int] = mapped_column(Integer, default=0)

    __table_args__ = (
        Index("ix_execucoes_inicio", "inicio"),
        Index("ix_execucoes_status", "status"),
    )


class Historico(Base):
    __tablename__ = "historico"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evento_id: Mapped[str] = mapped_column(
        ForeignKey("eventos.id", ondelete="RESTRICT"), nullable=False
    )
    acao: Mapped[str] = mapped_column(String(80), nullable=False)
    antes: Mapped[dict | None] = mapped_column(JSON)
    depois: Mapped[dict | None] = mapped_column(JSON)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    autor: Mapped[str] = mapped_column(String(120), default="crawler")

    evento: Mapped[Evento] = relationship(back_populates="historico")

    __table_args__ = (
        Index("ix_historico_evento", "evento_id"),
        Index("ix_historico_criado", "criado_em"),
    )


class Revisao(Base):
    __tablename__ = "revisoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evento_id: Mapped[str] = mapped_column(
        ForeignKey("eventos.id", ondelete="RESTRICT"), nullable=False
    )
    evidencia: Mapped[dict | None] = mapped_column(JSON)
    motivo: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pendente")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolvido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    autor: Mapped[str | None] = mapped_column(String(120))

    __table_args__ = (
        Index("ix_revisoes_evento", "evento_id"),
        Index("ix_revisoes_status", "status"),
    )


class WebhookEntrega(Base):
    __tablename__ = "webhook_entregas"

    idempotencia_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    tentativas: Mapped[int] = mapped_column(Integer, default=0)
    erro: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_webhook_status", "status"),)


class FonteExecucao(Base):
    __tablename__ = "fontes_execucoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    execucao_id: Mapped[int | None] = mapped_column(Integer)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    inicio: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fim: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duracao: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str | None] = mapped_column(String(40))
    eventos: Mapped[int] = mapped_column(Integer, default=0)
    novidades: Mapped[int] = mapped_column(Integer, default=0)
    links: Mapped[int] = mapped_column(Integer, default=0)
    falhas: Mapped[int] = mapped_column(Integer, default=0)
    erro: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        Index("ix_fontes_execucoes_execucao", "execucao_id"),
        Index("ix_fontes_execucoes_url", "url"),
    )


class EventoAlias(Base):
    __tablename__ = "eventos_aliases"

    alias: Mapped[str] = mapped_column(String(64), primary_key=True)
    evento_id: Mapped[str] = mapped_column(String(36), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (Index("ix_eventos_aliases_evento", "evento_id"),)


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tipo: Mapped[str] = mapped_column(String(80), nullable=False)
    fonte: Mapped[str | None] = mapped_column(String(300))
    prioridade: Mapped[int] = mapped_column(Integer, default=3)
    status: Mapped[str] = mapped_column(String(40), default="pending")
    tentativas: Mapped[int] = mapped_column(Integer, default=0)
    limite_tentativas: Mapped[int] = mapped_column(Integer, default=3)
    proxima_tentativa: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resultado: Mapped[dict | None] = mapped_column(JSON)
    erro: Mapped[str | None] = mapped_column(Text)
    idempotencia_key: Mapped[str | None] = mapped_column(String(64), unique=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    iniciado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finalizado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    heartbeat_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_prioridade", "prioridade"),
        Index("ix_jobs_proxima", "proxima_tentativa"),
        Index("ix_jobs_idempotencia", "idempotencia_key"),
    )


class CacheEntry(Base):
    __tablename__ = "cache_entries"

    url: Mapped[str] = mapped_column(String(1000), primary_key=True)
    etag: Mapped[str | None] = mapped_column(String(200))
    last_modified: Mapped[str | None] = mapped_column(String(100))
    hash_conteudo: Mapped[str | None] = mapped_column(String(64))
    status_code: Mapped[int | None] = mapped_column(Integer)
    content_type: Mapped[str | None] = mapped_column(String(120))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (Index("ix_cache_expires", "expires_em"),)


class DocumentExtraction(Base):
    __tablename__ = "document_extractions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(String(36), nullable=False)
    document_version_id: Mapped[str] = mapped_column(String(64), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    categorias: Mapped[list[str] | None] = mapped_column(JSON)
    dados: Mapped[dict | None] = mapped_column(JSON)
    evidencias: Mapped[dict | None] = mapped_column(JSON)
    metodo: Mapped[str] = mapped_column(String(40), default="deterministico")
    status_validacao: Mapped[str] = mapped_column(String(40), default="pendente")
    prompt_version: Mapped[str | None] = mapped_column(String(80))
    modelo: Mapped[str | None] = mapped_column(String(120))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_document_extractions_document", "document_id"),
        Index("ix_document_extractions_hash", "content_hash"),
        Index("ix_document_extractions_status", "status_validacao"),
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(36), nullable=False)
    document_version_id: Mapped[str] = mapped_column(String(64), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    page_start: Mapped[int | None] = mapped_column(Integer)
    page_end: Mapped[int | None] = mapped_column(Integer)
    section: Mapped[str | None] = mapped_column(String(300))
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0)
    metadados: Mapped[dict | None] = mapped_column(JSON)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_document_chunks_document", "document_id"),
        Index("ix_document_chunks_hash", "content_hash"),
        Index("ix_document_chunks_version", "document_version_id"),
    )


class DocumentEmbedding(Base):
    __tablename__ = "document_embeddings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    chunk_id: Mapped[str] = mapped_column(String(36), nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(JSON)
    provider: Mapped[str] = mapped_column(String(80), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    dimensions: Mapped[int] = mapped_column(Integer, nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), default="v1")
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_document_embeddings_chunk", "chunk_id"),
        Index("ix_document_embeddings_model", "provider", "model", "model_version"),
    )


class AIProcessingRun(Base):
    __tablename__ = "ai_processing_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str | None] = mapped_column(String(36))
    job_id: Mapped[str | None] = mapped_column(String(36))
    operacao: Mapped[str] = mapped_column(String(80), nullable=False)
    provider: Mapped[str] = mapped_column(String(80), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    prompt_version: Mapped[str | None] = mapped_column(String(80))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    custo_estimado: Mapped[float] = mapped_column(Float, default=0.0)
    duracao: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(40), default="ok")
    erro: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_ai_processing_runs_document", "document_id"),
        Index("ix_ai_processing_runs_job", "job_id"),
        Index("ix_ai_processing_runs_created", "criado_em"),
    )


class AIUsage(Base):
    __tablename__ = "ai_usage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(80), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    operacao: Mapped[str] = mapped_column(String(80), nullable=False)
    document_id: Mapped[str | None] = mapped_column(String(36))
    job_id: Mapped[str | None] = mapped_column(String(36))
    session_id: Mapped[str | None] = mapped_column(String(64))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    embeddings: Mapped[int] = mapped_column(Integer, default=0)
    requisicoes: Mapped[int] = mapped_column(Integer, default=1)
    custo_estimado: Mapped[float] = mapped_column(Float, default=0.0)
    cache_hit: Mapped[int] = mapped_column(Integer, default=0)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_ai_usage_created", "criado_em"),
        Index("ix_ai_usage_provider", "provider", "model"),
        Index("ix_ai_usage_session", "session_id"),
    )


class Oportunidade(Base):
    __tablename__ = "oportunidades"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    processo_seletivo_id: Mapped[str | None] = mapped_column(
        ForeignKey("processos_seletivos.id", ondelete="SET NULL")
    )
    fonte_id: Mapped[str | None] = mapped_column(ForeignKey("fontes.id", ondelete="SET NULL"))
    tipo: Mapped[str] = mapped_column(String(80), nullable=False)
    categoria: Mapped[str | None] = mapped_column(String(80))
    subcategoria: Mapped[str | None] = mapped_column(String(80))
    municipio: Mapped[str | None] = mapped_column(String(120))
    regional_scope: Mapped[str] = mapped_column(String(40), default="regional")
    public_location: Mapped[str | None] = mapped_column(String(300))
    online_url: Mapped[str | None] = mapped_column(String(1000))
    source_references: Mapped[list[dict] | None] = mapped_column(JSON)
    titulo: Mapped[str] = mapped_column(String(500), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    area: Mapped[str | None] = mapped_column(String(120))
    modalidade: Mapped[str | None] = mapped_column(String(80))
    turno: Mapped[str | None] = mapped_column(String(80))
    gratuito: Mapped[bool] = mapped_column(Boolean, default=True)
    valor: Mapped[str | None] = mapped_column(String(80))
    requisitos: Mapped[str | None] = mapped_column(Text)
    inscricoes_inicio: Mapped[str | None] = mapped_column(String(40))
    inscricoes_fim: Mapped[str | None] = mapped_column(String(40))
    link_oficial: Mapped[str | None] = mapped_column(String(1000))
    evidencia: Mapped[dict | None] = mapped_column(JSON)
    confianca: Mapped[str] = mapped_column(String(40), default="automatico")
    situacao: Mapped[str] = mapped_column(String(40), default="publicado")
    ultima_verificacao: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_oportunidades_instituicao", "instituicao_id"),
        Index("ix_oportunidades_tipo", "tipo"),
        Index("ix_oportunidades_area", "area"),
        Index("ix_oportunidades_modalidade", "modalidade"),
        Index("ix_oportunidades_gratuito", "gratuito"),
        Index("ix_oportunidades_situacao", "situacao"),
        Index("ix_oportunidades_prazo", "inscricoes_fim"),
        Index("ix_oportunidades_atualizado", "atualizado_em"),
    )


class Programa(Base):
    __tablename__ = "programas"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    nome: Mapped[str] = mapped_column(String(300), nullable=False)
    tipo: Mapped[str | None] = mapped_column(String(80))
    categoria: Mapped[str | None] = mapped_column(String(80))
    area: Mapped[str | None] = mapped_column(String(120))
    modalidade: Mapped[str | None] = mapped_column(String(80))
    descricao: Mapped[str | None] = mapped_column(Text)
    gratuito: Mapped[bool] = mapped_column(Boolean, default=True)
    link_oficial: Mapped[str | None] = mapped_column(String(1000))
    evidencia: Mapped[dict | None] = mapped_column(JSON)
    situacao: Mapped[str] = mapped_column(String(40), default="ativo")
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_programas_instituicao", "instituicao_id"),
        Index("ix_programas_tipo", "tipo"),
        Index("ix_programas_categoria", "categoria"),
        Index("ix_programas_area", "area"),
        Index("ix_programas_situacao", "situacao"),
    )


class Noticia(Base):
    __tablename__ = "noticias"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    fonte_id: Mapped[str | None] = mapped_column(ForeignKey("fontes.id", ondelete="SET NULL"))
    titulo: Mapped[str] = mapped_column(String(500), nullable=False)
    resumo: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    categoria: Mapped[str | None] = mapped_column(String(80))
    publicado_em: Mapped[str | None] = mapped_column(String(40))
    situacao: Mapped[str] = mapped_column(String(40), default="publicado")
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_noticias_instituicao", "instituicao_id"),
        Index("ix_noticias_categoria", "categoria"),
        Index("ix_noticias_publicado", "publicado_em"),
        Index("ix_noticias_atualizado", "atualizado_em"),
    )


class SocialProfile(Base):
    __tablename__ = "social_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    instituicao_id: Mapped[str | None] = mapped_column(
        ForeignKey("instituicoes.id", ondelete="SET NULL")
    )
    campus_id: Mapped[str | None] = mapped_column(ForeignKey("campi.id", ondelete="SET NULL"))
    platform: Mapped[str] = mapped_column(String(40), nullable=False)
    username: Mapped[str] = mapped_column(String(120), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(120))
    account_type: Mapped[str | None] = mapped_column(String(80))
    verification_status: Mapped[str] = mapped_column(String(40), default="pendente")
    provider: Mapped[str] = mapped_column(String(80), default="manual")
    permissions: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(40), default="ativo")
    last_collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("platform", "username", name="uq_social_profiles_platform_username"),
        Index("ix_social_profiles_instituicao", "instituicao_id"),
        Index("ix_social_profiles_status", "status"),
    )


class SocialPost(Base):
    __tablename__ = "social_posts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    profile_id: Mapped[str] = mapped_column(
        ForeignKey("social_profiles.id", ondelete="CASCADE"), nullable=False
    )
    external_id: Mapped[str | None] = mapped_column(String(120))
    permalink: Mapped[str | None] = mapped_column(String(1000))
    caption: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[str | None] = mapped_column(String(40))
    media_type: Mapped[str | None] = mapped_column(String(40))
    media_metadata: Mapped[dict | None] = mapped_column(JSON)
    image_urls: Mapped[list[str] | None] = mapped_column(JSON)
    content_hash: Mapped[str | None] = mapped_column(String(64))
    raw_excerpt: Mapped[str | None] = mapped_column(Text)
    extraction_status: Mapped[str] = mapped_column(String(40), default="pendente")
    regional_scope: Mapped[str] = mapped_column(String(40), default="unknown")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("profile_id", "external_id", name="uq_social_posts_profile_external"),
        Index("ix_social_posts_profile", "profile_id"),
        Index("ix_social_posts_published", "published_at"),
        Index("ix_social_posts_scope", "regional_scope"),
    )


class QualitySnapshot(Base):
    __tablename__ = "quality_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    run_id: Mapped[str | None] = mapped_column(String(80))
    schema_version: Mapped[str] = mapped_column(String(20), default="1.0")
    commit_sha: Mapped[str | None] = mapped_column(String(64))
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    data_reference_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sources_evaluated: Mapped[int] = mapped_column(Integer, default=0)
    sources_succeeded: Mapped[int] = mapped_column(Integer, default=0)
    sources_failed: Mapped[int] = mapped_column(Integer, default=0)
    records_new: Mapped[int] = mapped_column(Integer, default=0)
    records_changed: Mapped[int] = mapped_column(Integer, default=0)
    records_cancelled: Mapped[int] = mapped_column(Integer, default=0)
    records_reviewed: Mapped[int] = mapped_column(Integer, default=0)
    metrics: Mapped[dict | None] = mapped_column(JSON)
    checksum: Mapped[str] = mapped_column(String(64))

    __table_args__ = (
        Index("ix_quality_snapshots_generated", "generated_at"),
        Index("ix_quality_snapshots_run", "run_id"),
    )