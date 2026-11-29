"""Endpoints públicos de transparência e qualidade dos dados."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.dependencies import get_session
from crawler.changes import list_changes
from crawler.persistence.models import Evento
from crawler.quality.service import (
    CoverageService,
    DataQualityService,
    FreshnessEvaluator,
    ProvenanceValidator,
    SourceHealthService,
)
from crawler.quality.snapshots import latest_snapshot, list_snapshots
from crawler.quality.states import normalize_source_status

router = APIRouter(prefix="/api/v1", tags=["transparency"])

METHODOLOGY = {
    "scope": "Vale do Ribeira",
    "verification_status": [
        "human_verified",
        "automatically_validated",
        "pending_review",
        "estimated",
        "conflicting",
        "unverified",
    ],
    "lifecycle_status": ["upcoming", "ongoing", "completed", "cancelled", "unknown"],
    "freshness_status": ["fresh", "aging", "stale", "unknown"],
    "source_status": ["healthy", "no_news", "blocked", "unavailable", "error", "partial", "stale", "unknown"],
    "rules": [
        "Ausência de novidade não é falha.",
        "Sucesso do workflow não implica sucesso de todas as fontes.",
        "Confiança de LLM não é probabilidade real de acerto.",
        "URL ou título não promovem registro legado a verificado.",
        "Evidência precisa sustentar o valor publicado.",
        "Dados antigos permanecem no histórico, sem aparecer como vigentes.",
        "Bloqueios de robots.txt não são contornados.",
        "Mocks não são apresentados como integração real.",
    ],
    "limitations": [
        "Provedores reais de Instagram, OCR e transcrição dependem de configuração externa.",
        "Códigos IBGE e novas fontes exigem validação oficial.",
        "Snapshots estáticos não substituem a API em produção.",
    ],
}


@router.get("/transparency/summary")
def transparency_summary(session: Session = Depends(get_session), regional: bool = Query(True)):
    report = DataQualityService(session).summary(regional_only=regional)
    report["latest_snapshot"] = latest_snapshot(session)
    return report


@router.get("/transparency/quality")
def transparency_quality(session: Session = Depends(get_session), regional: bool = Query(True)):
    return DataQualityService(session).report(regional_only=regional)


@router.get("/transparency/coverage")
def transparency_coverage(session: Session = Depends(get_session), regional: bool = Query(True)):
    return {
        "scope": "regional" if regional else "all",
        "institutions": CoverageService.matrix(session, regional_only=regional),
    }


@router.get("/transparency/freshness")
def transparency_freshness(session: Session = Depends(get_session)):
    return FreshnessEvaluator.rows(session)


@router.get("/transparency/sources")
def transparency_sources(session: Session = Depends(get_session), status: str | None = None):
    rows = SourceHealthService.rows(session)
    if status:
        rows = [row for row in rows if row["source_status"] == normalize_source_status(status)]
    return {"data": rows, "total": len(rows)}


@router.get("/transparency/history")
def transparency_history(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return list_snapshots(session, page=page, page_size=page_size)


@router.get("/transparency/updates")
def transparency_updates(session: Session = Depends(get_session), since: str | None = None, limit: int = Query(100, ge=1, le=1000)):
    rows = list_changes(session, since=since, limit=limit)
    return {"data": rows, "total": len(rows), "limit": limit}


@router.get("/transparency/methodology")
def transparency_methodology():
    return METHODOLOGY


@router.get("/eventos/{evento_id}/evidencias")
def evento_evidencias(evento_id: str, session: Session = Depends(get_session)) -> dict[str, Any]:
    provenance = ProvenanceValidator.event(session, evento_id)
    if not provenance:
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    return provenance


@router.get("/eventos/{evento_id}/historico")
def evento_historico(evento_id: str, session: Session = Depends(get_session)) -> dict[str, Any]:
    if not session.get(Evento, evento_id):
        raise HTTPException(status_code=404, detail="Evento não encontrado")
    rows = ProvenanceValidator.history(session, evento_id)
    return {"data": rows, "total": len(rows)}