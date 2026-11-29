"""Dependências FastAPI."""
from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from crawler.persistence.database import create_db_engine, make_session_factory

from .config import Settings, load_settings


def get_settings() -> Settings:
    return load_settings()


def get_engine(settings: Settings = Depends(get_settings)) -> Engine:
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL não configurada")
    return create_db_engine(settings.database_url)


def get_session(engine: Engine = Depends(get_engine)) -> Iterator[Session]:
    factory = make_session_factory(engine)
    session = factory()
    try:
        yield session
    finally:
        session.close()