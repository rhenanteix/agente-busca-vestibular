"""Healthchecks liveness e readiness."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text

from api.dependencies import get_engine, get_settings
from api.schemas import HealthOut
from crawler.observability import metrics_payload

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
def health(settings=Depends(get_settings)):
    return HealthOut(status="ok", service=settings.app_name, environment=settings.app_env)


@router.get("/health/live", response_model=HealthOut)
def live(settings=Depends(get_settings)):
    return HealthOut(status="ok", service=settings.app_name, environment=settings.app_env)


@router.get("/health/ready", response_model=HealthOut)
def ready(engine=Depends(get_engine), settings=Depends(get_settings)):
    checks = {}
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
        status = "ok"
    except Exception as exc:
        checks["database"] = f"error: {type(exc).__name__}"
        status = "error"
    return HealthOut(status=status, service=settings.app_name, environment=settings.app_env, checks=checks)


@router.get("/metrics")
def metrics():
    payload, content_type = metrics_payload()
    return Response(content=payload, media_type=content_type)