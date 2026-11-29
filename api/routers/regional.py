"""Endpoints de inteligência educacional regional."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.dependencies import get_session
from api.schemas import PageResponse, Pagination
from crawler.intelligence.taxonomy import CATEGORIES
from crawler.persistence.models import (
    Evento,
    Fonte,
    Oportunidade,
    ProcessoSeletivo,
    SocialPost,
    SocialProfile,
)
from crawler.persistence.repositories import (
    EventoRepository,
    FonteRepository,
    InstitutionRepository,
    OportunidadeRepository,
    ProcessoRepository,
    SocialPostRepository,
    SocialProfileRepository,
)
from crawler.regional.scope import load_region

router = APIRouter(prefix="/api/v1", tags=["regional"])


def _page(result) -> PageResponse:
    return PageResponse(
        data=result.data,
        pagination=Pagination(page=result.page, page_size=result.page_size, total=result.total, total_pages=result.total_pages),
    )


def _filtered_page(rows: list[dict[str, Any]], page: int, page_size: int) -> PageResponse:
    total = len(rows)
    start = (max(1, page) - 1) * page_size
    return PageResponse(
        data=rows[start : start + page_size],
        pagination=Pagination(page=max(1, page), page_size=page_size, total=total, total_pages=(total + page_size - 1) // page_size),
    )


def _rss(title: str, link: str, items: list[dict[str, Any]]) -> Response:
    def esc(value: Any) -> str:
        return str(value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    body = [f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{esc(title)}</title><link>{esc(link)}</link>']
    for item in items:
        body.append(
            "<item>"
            f"<title>{esc(item.get('titulo') or item.get('nome'))}</title>"
            f"<link>{esc(item.get('link_oficial') or item.get('url') or link)}</link>"
            f"<description>{esc(item.get('descricao') or item.get('resumo'))}</description>"
            f"<pubDate>{esc(item.get('inicio') or item.get('inscricoes_fim') or item.get('publicado_em'))}</pubDate>"
            "</item>"
        )
    body.append("</channel></rss>")
    return Response(content="".join(body), media_type="application/rss+xml; charset=utf-8")


@router.get("/eventos/proximos", response_model=PageResponse)
def eventos_proximos(session: Session = Depends(get_session), dias: int = Query(30, ge=1, le=365), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), municipio: str | None = None, gratuito: bool | None = None):
    result = EventoRepository(session).list_upcoming(
        days=dias,
        page=page,
        page_size=page_size,
        municipio=municipio,
        gratuito=gratuito,
    )
    return _page(result)


@router.get("/eventos/gratuitos", response_model=PageResponse)
def eventos_gratuitos(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), municipio: str | None = None):
    return _page(EventoRepository(session).list(page=page, page_size=page_size, gratuito=True, municipio=municipio, regional_scope="regional"))


@router.get("/eventos/comunidade", response_model=PageResponse)
def eventos_comunidade(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(EventoRepository(session).list(page=page, page_size=page_size, categoria="community_education", regional_scope="regional"))


@router.get("/oportunidades/abertas", response_model=PageResponse)
def oportunidades_abertas(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), municipio: str | None = None, gratuito: bool | None = None):
    return _page(OportunidadeRepository(session).list_open(page=page, page_size=page_size, municipio=municipio, gratuito=gratuito, regional_scope="regional"))


@router.get("/oportunidades/recentes", response_model=PageResponse)
def oportunidades_recentes(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, sort="atualizado_em", order="desc", regional_scope="regional"))


@router.get("/processos-seletivos/abertos", response_model=PageResponse)
def processos_abertos(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(ProcessoRepository(session).list(page=page, page_size=page_size, situacao="aberto", regional_scope="regional"))


@router.get("/instituicoes/{instituicao_id}/eventos", response_model=PageResponse)
def instituicao_eventos(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(EventoRepository(session).list(page=page, page_size=page_size, instituicao_id=instituicao_id, regional_scope="regional"))


@router.get("/instituicoes/{instituicao_id}/oportunidades", response_model=PageResponse)
def instituicao_oportunidades(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, instituicao_id=instituicao_id, regional_scope="regional"))


@router.get("/instituicoes/{instituicao_id}/fontes", response_model=PageResponse)
def instituicao_fontes(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    InstitutionRepository(session).get(instituicao_id)
    return _page(FonteRepository(session).list(page=page, page_size=page_size, instituicao_id=instituicao_id))


@router.get("/municipios/{municipio}/eventos", response_model=PageResponse)
def municipio_eventos(municipio: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(EventoRepository(session).list(page=page, page_size=page_size, municipio=municipio, regional_scope="regional"))


@router.get("/municipios/{municipio}/oportunidades", response_model=PageResponse)
def municipio_oportunidades(municipio: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(OportunidadeRepository(session).list(page=page, page_size=page_size, municipio=municipio, regional_scope="regional"))


@router.get("/calendario/regional", response_model=PageResponse)
def calendario_regional(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200)):
    return _page(EventoRepository(session).list(page=page, page_size=page_size, sort="inicio", order="asc", regional_scope="regional"))


@router.get("/intelligence/overview")
def intelligence_overview(session: Session = Depends(get_session)):
    def count(model) -> int:
        return int(session.scalar(select(func.count()).select_from(model)) or 0)

    return {
        "region": load_region().nome,
        "eventos": count(Evento),
        "oportunidades": count(Oportunidade),
        "processos_seletivos": count(ProcessoSeletivo),
        "perfis_sociais": count(SocialProfile),
        "publicacoes_sociais": count(SocialPost),
        "categorias": sorted(CATEGORIES),
    }


@router.get("/intelligence/coverage")
def intelligence_coverage(session: Session = Depends(get_session)):
    from crawler.quality.states import normalize_source_status

    rows = session.scalars(select(Fonte)).all()
    statuses = [normalize_source_status(row.status) for row in rows]
    return {
        "fontes_cadastradas": len(rows),
        "fontes_ativas": sum(1 for status in statuses if status in {"healthy", "no_news"}),
        "fontes_saudaveis": statuses.count("healthy"),
        "fontes_sem_novidades": statuses.count("no_news"),
        "fontes_bloqueadas": statuses.count("blocked"),
        "fontes_indisponiveis": sum(1 for status in statuses if status in {"unavailable", "error"}),
        "municipios": load_region().municipios,
    }


@router.get("/intelligence/opportunities")
def intelligence_opportunities(session: Session = Depends(get_session)):
    rows = session.scalars(select(Oportunidade.tipo, func.count(Oportunidade.id)).group_by(Oportunidade.tipo)).all()
    return {tipo: total for tipo, total in rows}


@router.get("/intelligence/educational-trends")
def intelligence_trends(session: Session = Depends(get_session)):
    rows = session.scalars(select(Evento.categoria, func.count(Evento.id)).group_by(Evento.categoria)).all()
    return {categoria: total for categoria, total in rows}


@router.get("/social/profiles", response_model=PageResponse)
def social_profiles(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    return _page(SocialProfileRepository(session).list(page=page, page_size=page_size))


@router.get("/social/posts", response_model=PageResponse)
def social_posts(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), regional_scope: str | None = None):
    return _page(SocialPostRepository(session).list(page=page, page_size=page_size, regional_scope=regional_scope))


@router.get("/feeds/eventos.xml")
def feed_eventos(session: Session = Depends(get_session)):
    rows = EventoRepository(session).list(page=1, page_size=50, regional_scope="regional").data
    return _rss("Eventos educacionais — Vale do Ribeira", "/api/v1/feeds/eventos.xml", rows)


@router.get("/feeds/vestibulares.xml")
def feed_vestibulares(session: Session = Depends(get_session)):
    rows = ProcessoRepository(session).list(page=1, page_size=50, regional_scope="regional").data
    return _rss("Vestibulares — Vale do Ribeira", "/api/v1/feeds/vestibulares.xml", rows)


@router.get("/feeds/bolsas.xml")
def feed_bolsas(session: Session = Depends(get_session)):
    rows = OportunidadeRepository(session).list(page=1, page_size=50, tipo="bolsa", regional_scope="regional").data
    return _rss("Bolsas — Vale do Ribeira", "/api/v1/feeds/bolsas.xml", rows)


@router.get("/feeds/instituicoes/{instituicao_id}.xml")
def feed_instituicao(instituicao_id: str, session: Session = Depends(get_session)):
    rows = EventoRepository(session).list(page=1, page_size=50, instituicao_id=instituicao_id, regional_scope="regional").data
    return _rss(f"Instituição {instituicao_id}", f"/api/v1/feeds/instituicoes/{instituicao_id}.xml", rows)


@router.get("/feeds/municipios/{municipio}.xml")
def feed_municipio(municipio: str, session: Session = Depends(get_session)):
    rows = EventoRepository(session).list(page=1, page_size=50, municipio=municipio, regional_scope="regional").data
    return _rss(f"Município {municipio}", f"/api/v1/feeds/municipios/{municipio}.xml", rows)


@router.get("/calendarios/regional.ics")
def calendario_ics(session: Session = Depends(get_session)):
    rows = EventoRepository(session).list(page=1, page_size=200, sort="inicio", order="asc", regional_scope="regional").data
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Rota Education API//PT"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for row in rows:
        if not row.get("inicio"):
            continue
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{row['id']}@rota-education",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{row['inicio'].replace('-', '')}",
            f"SUMMARY:{row.get('titulo') or ''}",
            f"LOCATION:{row.get('public_location') or row.get('municipio') or ''}",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return Response(content="\r\n".join(lines), media_type="text/calendar; charset=utf-8")