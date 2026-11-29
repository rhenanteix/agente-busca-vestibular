"""Routers da API."""
from .admin import router as admin_router
from .ai import router as ai_router
from .education import router as education_router
from .health import router as health_router
from .public import router as public_router
from .regional import router as regional_router
from .transparency import router as transparency_router

__all__ = [
    "admin_router",
    "ai_router",
    "education_router",
    "health_router",
    "public_router",
    "regional_router",
    "transparency_router",
]