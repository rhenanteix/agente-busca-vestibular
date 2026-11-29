"""Snapshots de qualidade e histórico de transparência."""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..persistence.models import Evento, Oportunidade, QualitySnapshot
from .service import QualityReportGenerator
from .states import SOURCE_BLOCKED, SOURCE_HEALTHY, SOURCE_NO_NEWS, SOURCE_UNAVAILABLE


def _iso(value: Any) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else (str(value) if value else None)


def _row(row: QualitySnapshot) -> dict[str, Any]:
    return {
        "id": row.id,
        "run_id": row.run_id,
        "schema_version": row.schema_version,
        "commit_sha": row.commit_sha,
        "generated_at": _iso(row.generated_at),
        "data_reference_at": _iso(row.data_reference_at),
        "sources_evaluated": row.sources_evaluated,
        "sources_succeeded": row.sources_succeeded,
        "sources_failed": row.sources_failed,
        "records_new": row.records_new,
        "records_changed": row.records_changed,
        "records_cancelled": row.records_cancelled,
        "records_reviewed": row.records_reviewed,
        "metrics": row.metrics,
        "checksum": row.checksum,
    }


def build_snapshot(session: Session, *, regional_only: bool = True) -> dict[str, Any]:
    report = QualityReportGenerator.generate(session, regional_only=regional_only)
    checksum = QualityReportGenerator.checksum(report)
    metrics = report["metrics"]
    data_reference = session.scalar(select(func.max(Evento.atualizado_em)))
    if not data_reference:
        data_reference = session.scalar(select(func.max(Oportunidade.atualizado_em)))
    source_status = report["source_status"]
    return {
        "id": str(uuid.uuid4()),
        "run_id": os.getenv("GITHUB_RUN_ID") or str(uuid.uuid4()),
        "schema_version": "1.0",
        "commit_sha": os.getenv("GITHUB_SHA") or os.getenv("SOURCE_VERSION"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_reference_at": _iso(data_reference),
        "sources_evaluated": metrics["fontes_cadastradas"],
        "sources_succeeded": source_status.get(SOURCE_HEALTHY, 0) + source_status.get(SOURCE_NO_NEWS, 0),
        "sources_failed": source_status.get(SOURCE_BLOCKED, 0) + source_status.get(SOURCE_UNAVAILABLE, 0) + source_status.get("error", 0),
        "records_new": 0,
        "records_changed": 0,
        "records_cancelled": 0,
        "records_reviewed": metrics["registros_revisados"],
        "metrics": report,
        "checksum": checksum,
        "notes": [
            "Snapshot gerado a partir do banco atual.",
            "Sem snapshot anterior, novos/alterados/cancelados ficam em zero.",
            "Última coleta, última verificação e última publicação são campos distintos.",
        ],
    }


def save_snapshot(session: Session, snapshot: dict[str, Any]) -> QualitySnapshot:
    row = QualitySnapshot(
        id=snapshot["id"],
        run_id=snapshot["run_id"],
        schema_version=snapshot["schema_version"],
        commit_sha=snapshot["commit_sha"],
        generated_at=datetime.now(timezone.utc),
        data_reference_at=datetime.fromisoformat(snapshot["data_reference_at"]) if snapshot.get("data_reference_at") else None,
        sources_evaluated=snapshot["sources_evaluated"],
        sources_succeeded=snapshot["sources_succeeded"],
        sources_failed=snapshot["sources_failed"],
        records_new=snapshot["records_new"],
        records_changed=snapshot["records_changed"],
        records_cancelled=snapshot["records_cancelled"],
        records_reviewed=snapshot["records_reviewed"],
        metrics=snapshot["metrics"],
        checksum=snapshot["checksum"],
    )
    session.add(row)
    session.flush()
    return row


def list_snapshots(session: Session, *, page: int = 1, page_size: int = 20) -> dict[str, Any]:
    page = max(1, page)
    page_size = max(1, min(page_size, 200))
    total = int(session.scalar(select(func.count()).select_from(QualitySnapshot)) or 0)
    rows = session.scalars(
        select(QualitySnapshot).order_by(QualitySnapshot.generated_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "data": [_row(row) for row in rows],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size,
        },
    }


def latest_snapshot(session: Session) -> dict[str, Any] | None:
    row = session.scalar(select(QualitySnapshot).order_by(QualitySnapshot.generated_at.desc()).limit(1))
    return _row(row) if row else None