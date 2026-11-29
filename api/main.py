"""Aplicação FastAPI da Rota AI 2.0."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from crawler.observability import configure_logging

from .config import load_settings, validate_settings
from .exceptions import install_exception_handlers
from .middleware import RateLimitMiddleware, RequestContextMiddleware
from .routers import (
    admin_router,
    ai_router,
    education_router,
    health_router,
    public_router,
    regional_router,
    transparency_router,
)


def create_app() -> FastAPI:
    settings = load_settings()
    validate_settings(settings)
    configure_logging(settings.log_level)
    app = FastAPI(
        title=settings.app_name,
        version="2.4.0",
        description="API pública e administrativa da Rota Universitária",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(RateLimitMiddleware, settings=settings)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
        )
    install_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(transparency_router)
    app.include_router(regional_router)
    app.include_router(public_router)
    app.include_router(education_router)
    app.include_router(ai_router)
    app.include_router(admin_router)
    return app


app = create_app()