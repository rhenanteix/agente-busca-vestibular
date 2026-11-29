"""Feed incremental de alterações educacionais."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .persistence.models import (
    Bolsa,
    Course,
    Documento,
    Evento,
    Institution,
    Noticia,
    Oportunidade,
    ProcessoSeletivo,
    Programa,
)

SOURCES = (
    ("institution", Institution),
    ("course", Course),
    ("admission", ProcessoSeletivo),
    ("document", Documento),
    ("scholarship", Bolsa),
    ("opportunity", Oportunidade),
    ("program", Programa),
    ("event", Evento),
    ("news", Noticia),
)


def list_changes(session: Session, since: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    changes: list[dict[str, Any]] = []
    since_dt = datetime.fromisoformat(since) if since else None
    for entity_type, model in SOURCES:
        stmt = select(model)
        if since_dt:
            stmt = stmt.where(model.atualizado_em > since_dt)
        for row in session.scalars(stmt.limit(limit)).all():
            changes.append(
                {
                    "entity_type": entity_type,
                    "entity_id": row.id,
                    "event": "cancelled" if getattr(row, "situacao", "") in {"cancelado", "removido"} else "updated",
                    "updated_at": row.atualizado_em.isoformat() if row.atualizado_em else None,
                    "data": {c.name: getattr(row, c.name) for c in model.__table__.columns},
                }
            )
    changes.sort(key=lambda item: item["updated_at"] or "", reverse=True)
    return changes[:limit]