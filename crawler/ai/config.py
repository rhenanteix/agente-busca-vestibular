"""Configuração da camada de IA."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(slots=True)
class AISettings:
    enabled: bool
    provider: str
    base_url: str
    api_key: str
    extraction_model: str
    chat_model: str
    embedding_provider: str
    embedding_model: str
    embedding_dimensions: int
    temperature: float
    timeout_seconds: int
    max_retries: int
    max_input_tokens: int
    max_output_tokens: int
    max_concurrent_requests: int
    daily_request_limit: int
    daily_budget_usd: float
    monthly_budget_usd: float
    rag_enabled: bool
    rag_top_k: int
    rag_max_context_tokens: int
    rag_rerank_enabled: bool
    cache_enabled: bool
    trace_enabled: bool
    mock_mode: bool


def _bool(value: str | None, default: bool = False) -> bool:
    return str(value or default).lower() in {"1", "true", "yes", "on"}


def _int(value: str | None, default: int) -> int:
    try:
        return int(value or default)
    except ValueError:
        return default


def _float(value: str | None, default: float) -> float:
    try:
        return float(value or default)
    except ValueError:
        return default


@lru_cache
def load_ai_settings() -> AISettings:
    provider = os.getenv("AI_PROVIDER", "mock").strip().lower()
    return AISettings(
        enabled=_bool(os.getenv("AI_ENABLED"), False),
        provider=provider,
        base_url=os.getenv("AI_BASE_URL", "").strip(),
        api_key=os.getenv("AI_API_KEY", "").strip(),
        extraction_model=os.getenv("AI_EXTRACTION_MODEL", "mock-extract").strip(),
        chat_model=os.getenv("AI_CHAT_MODEL", "mock-chat").strip(),
        embedding_provider=os.getenv("EMBEDDING_PROVIDER", provider).strip().lower(),
        embedding_model=os.getenv("EMBEDDING_MODEL", "mock-embed").strip(),
        embedding_dimensions=_int(os.getenv("EMBEDDING_DIMENSIONS"), 1536),
        temperature=_float(os.getenv("AI_TEMPERATURE"), 0.1),
        timeout_seconds=_int(os.getenv("AI_TIMEOUT_SECONDS"), 60),
        max_retries=_int(os.getenv("AI_MAX_RETRIES"), 3),
        max_input_tokens=_int(os.getenv("AI_MAX_INPUT_TOKENS"), 8000),
        max_output_tokens=_int(os.getenv("AI_MAX_OUTPUT_TOKENS"), 1200),
        max_concurrent_requests=_int(os.getenv("AI_MAX_CONCURRENT_REQUESTS"), 3),
        daily_request_limit=_int(os.getenv("AI_DAILY_REQUEST_LIMIT"), 1000),
        daily_budget_usd=_float(os.getenv("AI_DAILY_BUDGET_USD"), 0.0),
        monthly_budget_usd=_float(os.getenv("AI_MONTHLY_BUDGET_USD"), 0.0),
        rag_enabled=_bool(os.getenv("RAG_ENABLED"), False),
        rag_top_k=_int(os.getenv("RAG_TOP_K"), 8),
        rag_max_context_tokens=_int(os.getenv("RAG_MAX_CONTEXT_TOKENS"), 4000),
        rag_rerank_enabled=_bool(os.getenv("RAG_RERANK_ENABLED"), False),
        cache_enabled=_bool(os.getenv("AI_CACHE_ENABLED"), True),
        trace_enabled=_bool(os.getenv("AI_TRACE_ENABLED"), False),
        mock_mode=provider == "mock",
    )


def get_ai_settings() -> AISettings:
    return load_ai_settings()


def validate_ai_settings(settings: AISettings) -> None:
    if not settings.enabled:
        return
    if settings.provider not in {"mock", "openai", "ollama", "openai-compatible"}:
        raise RuntimeError(f"AI_PROVIDER não suportado: {settings.provider}")
    if settings.provider != "mock" and not settings.api_key:
        raise RuntimeError("AI_API_KEY é obrigatória quando a IA está habilitada")
    if settings.embedding_dimensions <= 0:
        raise RuntimeError("EMBEDDING_DIMENSIONS deve ser maior que zero")
    if settings.rag_top_k <= 0:
        raise RuntimeError("RAG_TOP_K deve ser maior que zero")
