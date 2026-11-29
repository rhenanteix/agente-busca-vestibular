"""Schemas Pydantic da API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Pagination(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class PageResponse(BaseModel):
    data: list[dict[str, Any]]
    pagination: Pagination


class Problem(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    request_id: str | None = None
    errors: list[dict[str, Any]] | None = None


class InstitutionOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    nome_oficial: str
    nome_abreviado: str | None = None
    cidade: str | None = None
    estado: str | None = None
    situacao: str | None = None


class CourseOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    instituicao_id: str
    nome: str
    grau: str | None = None
    modalidade: str | None = None
    turno: str | None = None
    situacao: str | None = None


class EventoOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    titulo: str
    categoria: str | None = None
    tipo: str | None = None
    inicio: str | None = None
    fim: str | None = None
    status: str | None = None
    confianca: str | None = None
    situacao_publicacao: str | None = None


class DocumentoOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    titulo: str
    url: str
    tipo: str | None = None
    versao: int | None = None


class BolsaOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    nome: str
    categoria: str | None = None
    situacao: str | None = None


class CalendarioOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    ano: int
    semestre: int
    instituicao_id: str | None = None


class FonteOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    nome: str
    url: str
    status: str | None = None
    falhas_consecutivas: int | None = None


class JobOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    tipo: str
    status: str
    fonte: str | None = None
    tentativas: int | None = None


class AgendaOut(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    titulo: str
    data_inicio: str | None = None
    data_fim: str | None = None
    instituicao: str | None = None
    status: str | None = None


class HealthOut(BaseModel):
    status: str
    service: str
    environment: str
    checks: dict[str, str] = Field(default_factory=dict)