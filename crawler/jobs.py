"""Fila persistente de jobs com aquisição atômica."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .persistence.models import Job

STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
STATUS_COMPLETED = "completed"
STATUS_PARTIAL = "partial"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def create_job(
    session: Session,
    tipo: str,
    fonte: str | None = None,
    prioridade: int = 3,
    idempotencia_key: str | None = None,
    limite_tentativas: int = 3,
) -> Job:
    if idempotencia_key:
        existing = session.scalar(select(Job).where(Job.idempotencia_key == idempotencia_key))
        if existing:
            return existing
    job = Job(
        id=str(uuid.uuid4()),
        tipo=tipo,
        fonte=fonte,
        prioridade=prioridade,
        status=STATUS_PENDING,
        limite_tentativas=limite_tentativas,
        idempotencia_key=idempotencia_key,
        proxima_tentativa=_agora(),
    )
    session.add(job)
    session.flush()
    return job


def claim_job(session: Session, worker_id: str = "worker-1") -> Job | None:
    now = _agora()
    stmt = (
        select(Job)
        .where(
            Job.status == STATUS_PENDING,
            (Job.proxima_tentativa.is_(None)) | (Job.proxima_tentativa <= now),
        )
        .order_by(Job.prioridade.desc(), Job.criado_em.asc())
        .limit(1)
    )
    if session.get_bind().dialect.name == "postgresql":
        stmt = stmt.with_for_update(skip_locked=True)
    job = session.scalar(stmt)
    if not job:
        return None
    job.status = STATUS_RUNNING
    job.tentativas += 1
    job.iniciado_em = now
    job.heartbeat_em = now
    job.lease_em = now + timedelta(minutes=10)
    session.flush()
    return job


def renew_lease(session: Session, job_id: str, worker_id: str = "worker-1") -> None:
    job = session.get(Job, job_id)
    if job and job.status == STATUS_RUNNING:
        job.heartbeat_em = _agora()
        job.lease_em = _agora() + timedelta(minutes=10)
        session.flush()


def complete_job(session: Session, job_id: str, resultado: dict | None = None) -> None:
    job = session.get(Job, job_id)
    if not job:
        return
    job.status = STATUS_COMPLETED
    job.resultado = resultado or {}
    job.finalizado_em = _agora()
    job.erro = None
    session.flush()


def fail_job(session: Session, job_id: str, erro: str, retry: bool = True) -> None:
    job = session.get(Job, job_id)
    if not job:
        return
    job.erro = (erro or "")[:500]
    job.finalizado_em = _agora()
    if retry and job.tentativas < job.limite_tentativas:
        job.status = STATUS_PENDING
        job.proxima_tentativa = _agora() + timedelta(minutes=2 ** job.tentativas)
    else:
        job.status = STATUS_FAILED
    session.flush()


def recover_abandoned(session: Session, lease_minutes: int = 15) -> int:
    limite = _agora() - timedelta(minutes=lease_minutes)
    rows = session.scalars(
        select(Job).where(Job.status == STATUS_RUNNING, Job.lease_em < limite)
    ).all()
    for job in rows:
        job.status = STATUS_PENDING
        job.proxima_tentativa = _agora()
        job.lease_em = None
    session.flush()
    return len(rows)