"""Autenticação por API key para rotas administrativas."""
from __future__ import annotations

import secrets

from fastapi import Depends, Header, HTTPException, status

from .config import Settings
from .dependencies import get_settings


def _compare(provided: str, expected: str) -> bool:
    return bool(expected) and secrets.compare_digest(provided, expected)


def require_admin(
    x_api_key: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> str:
    if not settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ADMIN_API_KEY não configurada",
        )
    if not x_api_key or not _compare(x_api_key, settings.admin_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key administrativa inválida",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    return x_api_key


def require_integration(
    x_api_key: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> str:
    if not settings.integration_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="INTEGRATION_API_KEY não configurada",
        )
    if not x_api_key or not _compare(x_api_key, settings.integration_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key de integração inválida",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    return x_api_key