"""Schemas Pydantic da camada de IA."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    document_version: str | None = None
    page: int | None = None
    section: str | None = None
    excerpt: str
    source_url: str | None = None
    verified_at: str | None = None


class FieldExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campo: str
    valor: Any = None
    metodo: str = "deterministico"
    status_validacao: str = "pendente"
    evidencias: list[Evidence] = Field(default_factory=list)


class DocumentClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categorias: list[str] = Field(default_factory=list)
    confianca: str = "baixa"
    evidencias: list[Evidence] = Field(default_factory=list)


class ExtractionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    document_version_id: str
    content_hash: str
    categorias: list[str] = Field(default_factory=list)
    campos: list[FieldExtraction] = Field(default_factory=list)
    metodo: str = "deterministico"
    status_validacao: str = "pendente"
    prompt_version: str | None = None
    modelo: str | None = None


class SearchHit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    chunk_id: str | None = None
    title: str
    excerpt: str
    score: float
    source_url: str | None = None
    page: int | None = None
    institution: str | None = None
    category: str | None = None
    published_at: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    document_version: str | None = None
    institution: str | None = None
    title: str
    source_url: str | None = None
    page: int | None = None
    excerpt: str
    verified_at: str | None = None


class AIAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str
    session_id: str | None = None
    status: str = "answered"
    citations: list[Citation] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)
    data_updated_at: str | None = None
    warnings: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=2, max_length=2000)
    session_id: str | None = Field(default=None, max_length=64)
    filters: dict[str, Any] = Field(default_factory=dict)


class CompareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    course_ids: list[str] = Field(min_length=2, max_length=10)
    session_id: str | None = Field(default=None, max_length=64)


class AIHealth(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    provider: str
    embedding_provider: str
    rag_enabled: bool
    capabilities: dict[str, bool]
    warnings: list[str] = Field(default_factory=list)
