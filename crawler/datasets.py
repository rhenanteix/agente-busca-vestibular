"""Snapshots e manifestos de datasets educacionais."""
from __future__ import annotations

import csv
import hashlib
import io
import json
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
from .privacy import sanitize_row

DATASETS: dict[str, tuple[type, str]] = {
    "instituicoes": (Institution, "nome_oficial"),
    "cursos": (Course, "nome"),
    "vestibulares": (ProcessoSeletivo, "nome"),
    "editais": (Documento, "titulo"),
    "bolsas": (Bolsa, "nome"),
    "oportunidades": (Oportunidade, "titulo"),
    "programas": (Programa, "nome"),
    "eventos": (Evento, "titulo"),
    "noticias": (Noticia, "titulo"),
}


def _rows(session: Session, model: type, sort: str) -> list[dict[str, Any]]:
    rows = session.scalars(select(model).order_by(getattr(model, sort))).all()
    return [sanitize_row({c.name: getattr(row, c.name) for c in model.__table__.columns}) for row in rows]


def dataset_rows(session: Session, dataset_id: str) -> list[dict[str, Any]]:
    if dataset_id not in DATASETS:
        raise KeyError(dataset_id)
    model, sort = DATASETS[dataset_id]
    return _rows(session, model, sort)


def _jsonable(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _checksum(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def dataset_manifest(session: Session) -> list[dict[str, Any]]:
    manifest = []
    for dataset_id in DATASETS:
        rows = dataset_rows(session, dataset_id)
        payload = json.dumps(rows, ensure_ascii=False, sort_keys=True, default=_jsonable)
        manifest.append(
            {
                "id": dataset_id,
                "records": len(rows),
                "checksum_sha256": _checksum(payload),
                "formats": ["json", "csv", "jsonl"],
                "license": "Code: MIT; data: see source terms",
                "coverage": "Vale do Ribeira; expansível",
            }
        )
    return manifest


def render_dataset(session: Session, dataset_id: str, fmt: str = "json") -> tuple[str, str]:
    rows = dataset_rows(session, dataset_id)
    if fmt == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2, default=_jsonable), "application/json"
    if fmt == "jsonl":
        lines = [json.dumps(row, ensure_ascii=False, default=_jsonable) for row in rows]
        return "\n".join(lines), "application/x-ndjson"
    if fmt == "csv":
        fields = list(rows[0].keys()) if rows else ["id"]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _jsonable(v) for k, v in row.items()})
        return buf.getvalue(), "text/csv; charset=utf-8"
    raise ValueError(f"formato não suportado: {fmt}")