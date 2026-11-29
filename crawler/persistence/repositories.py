"""Repositórios de leitura e escrita da Fase 2."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from .models import (
    Bolsa,
    Calendario,
    Campus,
    Course,
    Documento,
    Evento,
    Fonte,
    Institution,
    Job,
    Noticia,
    Oportunidade,
    ProcessoSeletivo,
    Programa,
    SocialPost,
    SocialProfile,
)


@dataclass(slots=True)
class Page:
    data: list[dict[str, Any]]
    page: int
    page_size: int
    total: int
    total_pages: int


class Repository:
    model: type
    allowed_sort: set[str]
    default_sort: str

    def __init__(self, session: Session):
        self.session = session

    def _apply_filters(self, stmt: Select, filters: dict[str, Any]) -> Select:
        for key, value in filters.items():
            if value is None or (key not in self.allowed_sort and key not in self._filter_columns()):
                continue
            column = getattr(self.model, key, None)
            if column is not None:
                stmt = stmt.where(column == value)
        return stmt

    def _filter_columns(self) -> set[str]:
        return set(self.allowed_sort)

    def list(
        self,
        page: int = 1,
        page_size: int = 20,
        sort: str | None = None,
        order: str = "asc",
        **filters: Any,
    ) -> Page:
        page = max(1, int(page))
        page_size = max(1, min(int(page_size), 200))
        sort = sort if sort in self.allowed_sort else self.default_sort
        column = getattr(self.model, sort)
        stmt = self._apply_filters(select(self.model), filters)
        total = self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = stmt.order_by(column.asc() if order != "desc" else column.desc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        rows = self.session.scalars(stmt).all()
        return Page(
            data=[self.to_dict(row) for row in rows],
            page=page,
            page_size=page_size,
            total=int(total),
            total_pages=(int(total) + page_size - 1) // page_size,
        )

    def get(self, entity_id: str) -> dict[str, Any] | None:
        row = self.session.get(self.model, entity_id)
        return self.to_dict(row) if row else None

    def to_dict(self, row) -> dict[str, Any]:
        return {column.name: getattr(row, column.name) for column in self.model.__table__.columns}


class InstitutionRepository(Repository):
    model = Institution
    allowed_sort = {
        "id", "nome_oficial", "cidade", "estado", "natureza", "situacao", "atualizado_em",
        "sigla", "categoria",
    }
    default_sort = "nome_oficial"


class CampusRepository(Repository):
    model = Campus
    allowed_sort = {"id", "instituicao_id", "nome", "cidade", "estado", "situacao"}
    default_sort = "nome"


class CourseRepository(Repository):
    model = Course
    allowed_sort = {
        "id", "instituicao_id", "campus_id", "nome", "grau", "modalidade", "turno",
        "situacao", "atualizado_em",
    }
    default_sort = "nome"


class ProcessoRepository(Repository):
    model = ProcessoSeletivo
    allowed_sort = {
        "id", "instituicao_id", "campus_id", "nome", "ano", "semestre", "situacao",
        "inscricoes_inicio", "inscricoes_fim", "municipio", "regional_scope",
    }
    default_sort = "nome"


class EventoRepository(Repository):
    model = Evento
    allowed_sort = {
        "id", "instituicao_id", "categoria", "tipo", "subcategoria", "area", "modalidade",
        "municipio", "regional_scope", "gratuito", "titulo", "inicio", "fim",
        "status", "confianca", "situacao_publicacao", "atualizado_em",
    }
    default_sort = "inicio"

    def list_upcoming(
        self,
        *,
        days: int = 30,
        page: int = 1,
        page_size: int = 20,
        **filters: Any,
    ) -> Page:
        page = max(1, int(page))
        page_size = max(1, min(int(page_size), 200))
        today = date.today()
        limit = date.fromordinal(today.toordinal() + days)
        stmt = select(self.model).where(
            self.model.regional_scope == "regional",
            self.model.inicio.is_not(None),
            self.model.inicio >= today.isoformat(),
            or_(self.model.fim.is_(None), self.model.fim <= limit.isoformat()),
        )
        stmt = self._apply_filters(stmt, filters)
        total = int(self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
        stmt = stmt.order_by(self.model.inicio.asc(), self.model.titulo.asc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        rows = self.session.scalars(stmt).all()
        return Page(
            data=[self.to_dict(row) for row in rows],
            page=page,
            page_size=page_size,
            total=total,
            total_pages=(total + page_size - 1) // page_size,
        )


class DocumentoRepository(Repository):
    model = Documento
    allowed_sort = {
        "id", "instituicao_id", "processo_seletivo_id", "titulo", "tipo",
        "data_publicacao", "versao", "situacao",
    }
    default_sort = "titulo"


class BolsaRepository(Repository):
    model = Bolsa
    allowed_sort = {
        "id", "instituicao_id", "nome", "categoria", "situacao",
        "inscricoes_inicio", "inscricoes_fim",
    }
    default_sort = "nome"


class CalendarioRepository(Repository):
    model = Calendario
    allowed_sort = {"id", "instituicao_id", "ano", "semestre", "data_inicio", "data_fim"}
    default_sort = "ano"


class FonteRepository(Repository):
    model = Fonte
    allowed_sort = {
        "id", "nome", "instituicao_id", "url", "tipo_coletor", "prioridade",
        "status", "atualizado_em",
    }
    default_sort = "nome"


class JobRepository(Repository):
    model = Job
    allowed_sort = {"id", "tipo", "fonte", "prioridade", "status", "criado_em", "finalizado_em"}
    default_sort = "criado_em"


class OportunidadeRepository(Repository):
    model = Oportunidade
    allowed_sort = {
        "id", "instituicao_id", "processo_seletivo_id", "tipo", "categoria", "subcategoria",
        "municipio", "regional_scope", "titulo", "area", "modalidade", "turno", "gratuito",
        "situacao", "inscricoes_inicio", "inscricoes_fim", "atualizado_em",
    }
    default_sort = "inscricoes_fim"

    def list_open(self, page: int = 1, page_size: int = 20, **filters: Any) -> Page:
        page = max(1, int(page))
        page_size = max(1, min(int(page_size), 200))
        today = date.today().isoformat()
        stmt = select(self.model).where(
            self.model.inscricoes_fim.is_not(None),
            self.model.inscricoes_fim >= today,
            self.model.situacao.in_(("publicado", "ativo", "aberto")),
        )
        stmt = self._apply_filters(stmt, filters)
        total = int(self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
        stmt = stmt.order_by(self.model.inscricoes_fim.asc(), self.model.titulo.asc())
        stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        rows = self.session.scalars(stmt).all()
        return Page(
            data=[self.to_dict(row) for row in rows],
            page=page,
            page_size=page_size,
            total=total,
            total_pages=(total + page_size - 1) // page_size,
        )


class ProgramaRepository(Repository):
    model = Programa
    allowed_sort = {
        "id", "instituicao_id", "nome", "tipo", "categoria", "area", "modalidade",
        "gratuito", "situacao", "atualizado_em",
    }
    default_sort = "nome"


class NoticiaRepository(Repository):
    model = Noticia
    allowed_sort = {
        "id", "instituicao_id", "fonte_id", "titulo", "categoria", "publicado_em",
        "situacao", "atualizado_em",
    }
    default_sort = "publicado_em"


class SocialProfileRepository(Repository):
    model = SocialProfile
    allowed_sort = {
        "id", "instituicao_id", "campus_id", "platform", "username", "status",
        "verification_status", "last_success_at", "atualizado_em",
    }
    default_sort = "username"


class SocialPostRepository(Repository):
    model = SocialPost
    allowed_sort = {
        "id", "profile_id", "published_at", "media_type", "extraction_status",
        "regional_scope", "atualizado_em",
    }
    default_sort = "published_at"