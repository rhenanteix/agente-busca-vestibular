"""Endpoints administrativos protegidos por API key."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.dependencies import get_session
from api.schemas import JobOut, PageResponse, Pagination
from api.security import require_admin
from crawler.ai.config import get_ai_settings
from crawler.ai.costs import budget_exceeded
from crawler.ai.indexing import index_document_by_url, index_pending_documents
from crawler.jobs import create_job
from crawler.persistence.models import Documento, Execucao, Fonte, Revisao
from crawler.persistence.repositories import FonteRepository, JobRepository
from crawler.services.review import apply_review

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _page(result) -> PageResponse:
    return PageResponse(
        data=result.data,
        pagination=Pagination(page=result.page, page_size=result.page_size, total=result.total, total_pages=result.total_pages),
    )


@router.get("/fontes", response_model=PageResponse)
def list_fontes(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), status: str | None = None):
    return _page(FonteRepository(session).list(page=page, page_size=page_size, sort=sort, order=order, status=status))


@router.get("/fontes/health")
def fontes_health(session: Session = Depends(get_session)):
    rows = session.scalars(select(Fonte).order_by(Fonte.nome)).all()
    return [
        {
            "id": f.id,
            "nome": f.nome,
            "url": f.url,
            "status": f.status,
            "falhas_consecutivas": f.falhas_consecutivas,
            "ultima_execucao": f.ultima_execucao.isoformat() if f.ultima_execucao else None,
            "ultima_execucao_sucesso": f.ultima_execucao_sucesso.isoformat() if f.ultima_execucao_sucesso else None,
            "atualizado_em": f.atualizado_em.isoformat() if f.atualizado_em else None,
        }
        for f in rows
    ]


@router.get("/fontes/{fonte_id}")
def get_fonte(fonte_id: str, session: Session = Depends(get_session)):
    item = FonteRepository(session).get(fonte_id)
    if not item:
        raise HTTPException(status_code=404, detail="Fonte não encontrada")
    return item


@router.get("/execucoes", response_model=PageResponse)
def list_execucoes(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    total = len(session.scalars(select(Execucao)).all())
    rows = session.scalars(select(Execucao).order_by(Execucao.inicio.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    data = [{c.name: getattr(r, c.name) for c in Execucao.__table__.columns} for r in rows]
    return PageResponse(data=data, pagination=Pagination(page=page, page_size=page_size, total=total, total_pages=(total + page_size - 1) // page_size))


@router.get("/execucoes/{execucao_id}")
def get_execucao(execucao_id: int, session: Session = Depends(get_session)):
    row = session.get(Execucao, execucao_id)
    if not row:
        raise HTTPException(status_code=404, detail="Execução não encontrada")
    return {c.name: getattr(row, c.name) for c in Execucao.__table__.columns}


@router.post("/crawl", status_code=status.HTTP_202_ACCEPTED, response_model=JobOut)
def create_crawl_job(fonte: str | None = None, session: Session = Depends(get_session)):
    job = create_job(session, tipo="crawl", fonte=fonte, prioridade=1)
    session.commit()
    return JobOut(id=job.id, tipo=job.tipo, status=job.status, fonte=job.fonte, tentativas=job.tentativas)


@router.post("/ai/index")
def index_ai_documents(
    documento_id: str | None = None,
    limit: int = Query(20, ge=1, le=200),
    session: Session = Depends(get_session),
):
    settings = get_ai_settings()
    if budget_exceeded(session, settings.daily_budget_usd, settings.monthly_budget_usd):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Orçamento de IA excedido")
    if documento_id:
        documento = session.get(Documento, documento_id)
        if not documento:
            raise HTTPException(status_code=404, detail="Documento não encontrado")
        result = index_document_by_url(session, documento, settings)
    else:
        result = index_pending_documents(session, settings, limit=limit)
    session.commit()
    return result


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: str, session: Session = Depends(get_session)):
    item = JobRepository(session).get(job_id)
    if not item:
        raise HTTPException(status_code=404, detail="Job não encontrado")
    return JobOut(**item)


@router.get("/revisoes")
def list_revisoes(session: Session = Depends(get_session), status: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    stmt = select(Revisao).order_by(Revisao.criado_em.desc())
    if status:
        stmt = stmt.where(Revisao.status == status)
    total = len(session.scalars(stmt).all())
    rows = session.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return PageResponse(
        data=[{c.name: getattr(r, c.name) for c in Revisao.__table__.columns} for r in rows],
        pagination=Pagination(page=page, page_size=page_size, total=total, total_pages=(total + page_size - 1) // page_size),
    )


def _review(session: Session, event_id: str, action: str, observacao: str = ""):
    try:
        evento = apply_review(session, event_id, action, observation=observacao)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    session.commit()
    return {c.name: getattr(evento, c.name) for c in evento.__table__.columns}


@router.post("/eventos/{event_id}/confirmar")
def confirmar(event_id: str, observacao: str = "", session: Session = Depends(get_session)):
    return _review(session, event_id, "confirmar", observacao)


@router.post("/eventos/{event_id}/cancelar")
def cancelar(event_id: str, observacao: str = "", session: Session = Depends(get_session)):
    return _review(session, event_id, "cancelar", observacao)


@router.post("/eventos/{event_id}/publicar")
def publicar(event_id: str, observacao: str = "", session: Session = Depends(get_session)):
    return _review(session, event_id, "publicar", observacao)


@router.post("/eventos/{event_id}/ocultar")
def ocultar(event_id: str, observacao: str = "", session: Session = Depends(get_session)):
    return _review(session, event_id, "ocultar", observacao)