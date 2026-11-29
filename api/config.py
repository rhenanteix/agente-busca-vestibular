"""Configuração da API e dos workers."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(slots=True)
class Settings:
    app_name: str
    app_env: str
    debug: bool
    database_url: str
    db_pool_size: int
    db_max_overflow: int
    cors_origins: list[str]
    admin_api_key: str
    integration_api_key: str
    rate_limit_enabled: bool
    rate_limit_requests: int
    rate_limit_window_seconds: int
    log_level: str
    log_format: str
    crawler_concurrency: int
    crawler_timeout: int
    crawler_max_retries: int


def _bool(value: str | None, default: bool = False) -> bool:
    return str(value or default).lower() in {"1", "true", "yes", "on"}


@lru_cache
def load_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "Rota AI"),
        app_env=os.getenv("APP_ENV", "development"),
        debug=_bool(os.getenv("DEBUG"), False),
        database_url=os.getenv("DATABASE_URL", "").strip(),
        db_pool_size=int(os.getenv("DATABASE_POOL_SIZE", "5")),
        db_max_overflow=int(os.getenv("DATABASE_MAX_OVERFLOW", "10")),
        cors_origins=[o.strip() for o in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()],
        admin_api_key=os.getenv("ADMIN_API_KEY", "").strip(),
        integration_api_key=os.getenv("INTEGRATION_API_KEY", "").strip(),
        rate_limit_enabled=_bool(os.getenv("RATE_LIMIT_ENABLED"), True),
        rate_limit_requests=int(os.getenv("RATE_LIMIT_REQUESTS", "120")),
        rate_limit_window_seconds=int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        log_format=os.getenv("LOG_FORMAT", "json"),
        crawler_concurrency=int(os.getenv("CRAWLER_CONCURRENCY", "3")),
        crawler_timeout=int(os.getenv("CRAWLER_TIMEOUT", "30")),
        crawler_max_retries=int(os.getenv("CRAWLER_MAX_RETRIES", "3")),
    )


def validate_settings(settings: Settings) -> None:
    if settings.app_env == "production":
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL é obrigatória em produção")
        if not settings.admin_api_key:
            raise RuntimeError("ADMIN_API_KEY é obrigatória em produção")
        if settings.debug:
            raise RuntimeError("DEBUG não pode estar ativo em produção")