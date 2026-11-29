"""Engine e sessões SQLAlchemy 2.x."""
from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base


def database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL não configurada")
    return url


def create_db_engine(url: str | None = None, **kwargs) -> Engine:
    url = url or database_url()
    options = {"future": True, **kwargs}
    if url.startswith("sqlite:"):
        options["connect_args"] = {"check_same_thread": False}
    else:
        options["pool_size"] = int(os.getenv("DATABASE_POOL_SIZE", "5"))
        options["max_overflow"] = int(os.getenv("DATABASE_MAX_OVERFLOW", "10"))
        options["pool_pre_ping"] = True
    return create_engine(url, **options)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


@contextmanager
def session_scope(engine: Engine | None = None) -> Iterator[Session]:
    engine = engine or create_db_engine()
    factory = make_session_factory(engine)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def create_all_for_tests(engine: Engine) -> None:
    """Cria o schema apenas em bancos de teste isolados."""
    Base.metadata.create_all(engine)