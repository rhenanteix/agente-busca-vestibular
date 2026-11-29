"""Endpoints educacionais públicos da Fase 4."""
from __future__ import annotations

import hashlib
import json

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.dependencies import get_session
from api.schemas import PageResponse, Pagination
from crawler.changes import list_changes
from crawler.datasets import DATASETS, dataset_manifest, render_dataset
from crawler.persistence.models import Campus, Documento, Fonte, Institution, Oportunidade
from crawler.persistence.repositories import (
    DocumentoRepository,
    NoticiaRepository,
    OportunidadeRepository,
    ProcessoRepository,
    ProgramaRepository,
)

router = APIRouter(prefix="/api/v1", tags=["education"])


def _page(result) -> PageResponse:
    return PageResponse(
        data=result.data,
        pagination=Pagination(page=result.page, page_size=result.page_size, total=result.total, total_pages=result.total_pages),
    )


def _etag(payload: str) -> str:
    return '"' + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32] + '"'


def _not_modified(if_none_match: str | None, etag: str) -> Response | None:
    if if_none_match and if_none_match == etag:
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": "public, max-age=60"})
    return None


@router.get("/processos-seletivos", response_model=PageResponse)
def list_processos_seletivos(
    session: Session = Depends(get_session),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    sort: str | None = Query(None),
    order: str = Query("asc"),
    instituicao_id: str | None = None,
    ano: int | None = None,
    semestre: int | None = None,
    situacao: str | None = None,
):
    return _page(ProcessoRepository(session).list(page=page, page_size=page_size, sort=sort, order=order, instituicao_id=instituicao_id, ano=ano, semestre=semestre, situacao=situacao))


@router.get("/retificacoes", response_model=PageResponse)
def list_retificacoes(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    result = DocumentoRepository(session).list(page=page, page_size=page_size, tipo="retificacao")
    if not result.data:
        result = DocumentoRepository(session).list(page=page, page_size=page_size, tipo="retificação")
    return _page(result)


@router.get("/oportunidades", response_model=PageResponse)
def list_oportunidades(
    session: Session = Depends(get_session),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    sort: str | None = Query(None),
    order: str = Query("asc"),
    instituicao_id: str | None = None,
    tipo: str | None = None,
    categoria: str | None = None,
    area: str | None = None,
    modalidade: str | None = None,
    gratuito: bool | None = None,
    situacao: str | None = None,
):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, sort=sort, order=order, instituicao_id=instituicao_id, tipo=tipo, categoria=categoria, area=area, modalidade=modalidade, gratuito=gratuito, situacao=situacao))


@router.get("/auxilios", response_model=PageResponse)
def list_auxilios(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, tipo="auxilio_estudantil"))


@router.get("/pesquisas", response_model=PageResponse)
def list_pesquisas(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, tipo="iniciacao_cientifica"))


@router.get("/extensao", response_model=PageResponse)
def list_extensao(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, tipo="extensao"))


@router.get("/estagios", response_model=PageResponse)
def list_estagios(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, tipo="estagio"))


@router.get("/concursos", response_model=PageResponse)
def list_concursos(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, tipo="concurso"))


@router.get("/programas", response_model=PageResponse)
def list_programas(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), instituicao_id: str | None = None, tipo: str | None = None, categoria: str | None = None, area: str | None = None, gratuito: bool | None = None):
    return _page(ProgramaRepository(session).list(page=page, page_size=page_size, instituicao_id=instituicao_id, tipo=tipo, categoria=categoria, area=area, gratuito=gratuito))


@router.get("/noticias", response_model=PageResponse)
def list_noticias(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), instituicao_id: str | None = None, categoria: str | None = None):
    return _page(NoticiaRepository(session).list(page=page, page_size=page_size, instituicao_id=instituicao_id, categoria=categoria))


@router.get("/municipios")
def list_municipios(session: Session = Depends(get_session)):
    rows = session.scalars(select(Institution.cidade, Institution.estado, func.count(Institution.id)).where(Institution.cidade.is_not(None)).group_by(Institution.cidade, Institution.estado)).all()
    return [{"cidade": cidade, "estado": estado, "instituicoes": total} for cidade, estado, total in rows]


@router.get("/indicadores")
def indicadores(session: Session = Depends(get_session)):
    def count(model) -> int:
        return int(session.scalar(select(func.count()).select_from(model)) or 0)

    return {
        "instituicoes": count(Institution),
        "campi": count(Campus),
        "oportunidades": count(Oportunidade),
        "documentos": count(Documento),
        "fontes": count(Fonte),
    }


@router.get("/metadata/coverage")
def metadata_coverage(session: Session = Depends(get_session)):
    return {
        "instituicoes": int(session.scalar(select(func.count()).select_from(Institution)) or 0),
        "municipios": len(session.scalars(select(Institution.cidade).where(Institution.cidade.is_not(None))).all()),
        "oportunidades": int(session.scalar(select(func.count()).select_from(Oportunidade)) or 0),
        "datasets": list(DATASETS),
    }


@router.get("/metadata/freshness")
def metadata_freshness(session: Session = Depends(get_session)):
    rows = session.scalars(select(Institution.atualizado_em).order_by(Institution.atualizado_em.desc()).limit(1)).all()
    return {"last_institution_update": rows[0].isoformat() if rows and rows[0] else None}


@router.get("/metadata/sources")
def metadata_sources(session: Session = Depends(get_session)):
    rows = session.scalars(select(Fonte).order_by(Fonte.nome)).all()
    return [{"id": r.id, "nome": r.nome, "url": r.url, "status": r.status} for r in rows]


@router.get("/metadata/version")
def metadata_version():
    return {"api": "v1", "project": "Rota Education API", "phase": 5}


@router.get("/datasets")
def list_datasets(session: Session = Depends(get_session), if_none_match: str | None = Header(None)):
    manifest = dataset_manifest(session)
    payload = json.dumps(manifest, ensure_ascii=False, sort_keys=True)
    etag = _etag(payload)
    cached = _not_modified(if_none_match, etag)
    if cached:
        return cached
    return Response(content=payload, media_type="application/json", headers={"ETag": etag, "Cache-Control": "public, max-age=60"})


@router.get("/datasets/{dataset_id}")
def get_dataset(dataset_id: str, session: Session = Depends(get_session), fmt: str = Query("json"), if_none_match: str | None = Header(None)):
    if dataset_id not in DATASETS:
        return Response(status_code=404, content='{"detail":"Dataset não encontrado"}', media_type="application/json")
    content, media_type = render_dataset(session, dataset_id, fmt)
    etag = _etag(content)
    cached = _not_modified(if_none_match, etag)
    if cached:
        return cached
    headers = {"ETag": etag, "Cache-Control": "public, max-age=60", "Content-Disposition": f'attachment; filename="{dataset_id}.{fmt}"'}
    return Response(content=content, media_type=media_type, headers=headers)


@router.get("/datasets/{dataset_id}/latest")
def latest_dataset(dataset_id: str, session: Session = Depends(get_session)):
    return get_dataset(dataset_id, session)


@router.get("/changes")
def changes(session: Session = Depends(get_session), since: str | None = None, limit: int = Query(100, ge=1, le=1000), if_none_match: str | None = Header(None)):
    rows = list_changes(session, since=since, limit=limit)
    payload = json.dumps(rows, ensure_ascii=False, default=str)
    etag = _etag(payload)
    cached = _not_modified(if_none_match, etag)
    if cached:
        return cached
    return Response(content=payload, media_type="application/json", headers={"ETag": etag, "Cache-Control": "no-cache"})