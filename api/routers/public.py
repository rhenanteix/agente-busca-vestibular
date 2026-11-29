"""Endpoints públicos v1."""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from api.dependencies import get_session
from api.schemas import PageResponse, Pagination
from crawler.common import csv_seguro
from crawler.persistence.models import (
    Bolsa,
    Course,
    Documento,
    Evento,
)
from crawler.persistence.repositories import (
    BolsaRepository,
    CalendarioRepository,
    CampusRepository,
    CourseRepository,
    DocumentoRepository,
    EventoRepository,
    InstitutionRepository,
    ProcessoRepository,
)

router = APIRouter(prefix="/api/v1", tags=["public"])


def _page(repo, page: int, page_size: int, sort: str | None, order: str, **filters: Any) -> PageResponse:
    result = repo.list(page=page, page_size=page_size, sort=sort, order=order, **filters)
    return PageResponse(
        data=result.data,
        pagination=Pagination(
            page=result.page,
            page_size=result.page_size,
            total=result.total,
            total_pages=result.total_pages,
        ),
    )


def _detail(repo, entity_id: str) -> dict[str, Any]:
    item = repo.get(entity_id)
    if not item:
        raise HTTPException(status_code=404, detail="Registro não encontrado")
    return item


@router.get("/instituicoes", response_model=PageResponse)
def list_instituicoes(
    session: Session = Depends(get_session),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    sort: str | None = Query(None),
    order: str = Query("asc"),
    cidade: str | None = None,
    estado: str | None = None,
    natureza: str | None = None,
    situacao: str | None = None,
):
    return _page(InstitutionRepository(session), page, page_size, sort, order, cidade=cidade, estado=estado, natureza=natureza, situacao=situacao)


@router.get("/instituicoes/{instituicao_id}")
def get_instituicao(instituicao_id: str, session: Session = Depends(get_session)):
    return _detail(InstitutionRepository(session), instituicao_id)


@router.get("/instituicoes/{instituicao_id}/campi", response_model=PageResponse)
def list_campi_instituicao(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc")):
    _detail(InstitutionRepository(session), instituicao_id)
    return _page(CampusRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id)


@router.get("/instituicoes/{instituicao_id}/cursos", response_model=PageResponse)
def list_cursos_instituicao(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc")):
    _detail(InstitutionRepository(session), instituicao_id)
    return _page(CourseRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id)


@router.get("/instituicoes/{instituicao_id}/vestibulares", response_model=PageResponse)
def list_vestibulares_instituicao(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc")):
    _detail(InstitutionRepository(session), instituicao_id)
    return _page(ProcessoRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id)


@router.get("/instituicoes/{instituicao_id}/editais", response_model=PageResponse)
def list_editais_instituicao(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc")):
    _detail(InstitutionRepository(session), instituicao_id)
    return _page(DocumentoRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id)


@router.get("/instituicoes/{instituicao_id}/bolsas", response_model=PageResponse)
def list_bolsas_instituicao(instituicao_id: str, session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc")):
    _detail(InstitutionRepository(session), instituicao_id)
    return _page(BolsaRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id)


@router.get("/campi", response_model=PageResponse)
def list_campi(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, cidade: str | None = None, estado: str | None = None):
    return _page(CampusRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, cidade=cidade, estado=estado)


@router.get("/campi/{campus_id}")
def get_campus(campus_id: str, session: Session = Depends(get_session)):
    return _detail(CampusRepository(session), campus_id)


@router.get("/cursos", response_model=PageResponse)
def list_cursos(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, campus_id: str | None = None, modalidade: str | None = None, turno: str | None = None, grau: str | None = None, situacao: str | None = None):
    return _page(CourseRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, campus_id=campus_id, modalidade=modalidade, turno=turno, grau=grau, situacao=situacao)


@router.get("/cursos/{curso_id}")
def get_curso(curso_id: str, session: Session = Depends(get_session)):
    return _detail(CourseRepository(session), curso_id)


@router.get("/vestibulares", response_model=PageResponse)
def list_vestibulares(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, ano: int | None = None, semestre: int | None = None, situacao: str | None = None):
    return _page(ProcessoRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, ano=ano, semestre=semestre, situacao=situacao)


@router.get("/vestibulares/{processo_id}")
def get_vestibular(processo_id: str, session: Session = Depends(get_session)):
    return _detail(ProcessoRepository(session), processo_id)


@router.get("/editais", response_model=PageResponse)
def list_editais(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, tipo: str | None = None, situacao: str | None = None):
    return _page(DocumentoRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, tipo=tipo, situacao=situacao)


@router.get("/editais/{documento_id}")
def get_edital(documento_id: str, session: Session = Depends(get_session)):
    return _detail(DocumentoRepository(session), documento_id)


@router.get("/bolsas", response_model=PageResponse)
def list_bolsas(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, categoria: str | None = None, situacao: str | None = None):
    return _page(BolsaRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, categoria=categoria, situacao=situacao)


@router.get("/bolsas/{bolsa_id}")
def get_bolsa(bolsa_id: str, session: Session = Depends(get_session)):
    return _detail(BolsaRepository(session), bolsa_id)


@router.get("/eventos", response_model=PageResponse)
def list_eventos(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, categoria: str | None = None, tipo: str | None = None, status: str | None = None, confianca: str | None = None, inicio: str | None = None, fim: str | None = None, atualizado_desde: str | None = None, municipio: str | None = None, regional_scope: str | None = None, gratuito: bool | None = None, area: str | None = None, subcategoria: str | None = None):
    return _page(EventoRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, categoria=categoria, tipo=tipo, status=status, confianca=confianca, inicio=inicio, fim=fim, atualizado_em=atualizado_desde, municipio=municipio, regional_scope=regional_scope, gratuito=gratuito, area=area, subcategoria=subcategoria)


@router.get("/eventos/{evento_id}")
def get_evento(evento_id: str, session: Session = Depends(get_session)):
    return _detail(EventoRepository(session), evento_id)


@router.get("/calendarios", response_model=PageResponse)
def list_calendarios(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, ano: int | None = None, semestre: int | None = None):
    return _page(CalendarioRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, ano=ano, semestre=semestre)


@router.get("/calendarios/{calendario_id}")
def get_calendario(calendario_id: str, session: Session = Depends(get_session)):
    return _detail(CalendarioRepository(session), calendario_id)


@router.get("/prazos", response_model=PageResponse)
def list_prazos(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), sort: str | None = Query(None), order: str = Query("asc"), instituicao_id: str | None = None, categoria: str | None = None, status: str | None = None):
    return _page(EventoRepository(session), page, page_size, sort, order, instituicao_id=instituicao_id, categoria=categoria, status=status)


@router.get("/prazos/proximos", response_model=PageResponse)
def proximos_prazos(session: Session = Depends(get_session), dias: int = Query(15, ge=1, le=365), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    hoje = dt.date.today()
    limite = (hoje + dt.timedelta(days=dias)).isoformat()
    result = EventoRepository(session).list(
        page=page,
        page_size=page_size,
        sort="fim",
        order="asc",
        fim=limite,
    )
    result.data = [r for r in result.data if (r.get("fim") or "") >= hoje.isoformat() and r.get("situacao_publicacao") != "cancelado"]
    result.total = len(result.data)
    result.total_pages = 1
    return PageResponse(data=result.data, pagination=Pagination(page=result.page, page_size=result.page_size, total=result.total, total_pages=result.total_pages))


@router.get("/prazos/inscricoes-abertas", response_model=PageResponse)
def inscricoes_abertas(session: Session = Depends(get_session), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200)):
    hoje = dt.date.today().isoformat()
    result = ProcessoRepository(session).list(page=page, page_size=page_size, sort="inscricoes_fim", order="asc")
    result.data = [r for r in result.data if (r.get("inscricoes_inicio") or "") <= hoje <= (r.get("inscricoes_fim") or "")]
    result.total = len(result.data)
    result.total_pages = 1
    return PageResponse(data=result.data, pagination=Pagination(page=result.page, page_size=result.page_size, total=result.total, total_pages=result.total_pages))


@router.get("/busca")
def busca(session: Session = Depends(get_session), q: str = Query(..., min_length=2, max_length=120), limit: int = Query(50, ge=1, le=200)):
    termo = f"%{q}%"
    eventos = session.scalars(
        select(Evento).where(or_(Evento.titulo.ilike(termo), Evento.descricao.ilike(termo))).limit(limit)
    ).all()
    cursos = session.scalars(select(Course).where(Course.nome.ilike(termo)).limit(limit)).all()
    documentos = session.scalars(select(Documento).where(Documento.titulo.ilike(termo)).limit(limit)).all()
    bolsas = session.scalars(select(Bolsa).where(Bolsa.nome.ilike(termo)).limit(limit)).all()
    return {
        "q": q,
        "eventos": [_dict(e) for e in eventos],
        "cursos": [_dict(c) for c in cursos],
        "documentos": [_dict(d) for d in documentos],
        "bolsas": [_dict(b) for b in bolsas],
    }


def _dict(row) -> dict[str, Any]:
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def _agenda_rows(session: Session) -> list[dict[str, Any]]:
    rows = session.scalars(
        select(Evento)
        .options(selectinload(Evento.instituicao), selectinload(Evento.fonte))
        .order_by(Evento.inicio, Evento.titulo)
    ).all()
    out = []
    for e in rows:
        out.append({
            "id": e.id,
            "titulo": e.titulo,
            "descricao": e.descricao or "",
            "categoria": e.categoria or e.tipo or "",
            "data_inicio": e.inicio,
            "data_fim": e.fim,
            "instituicao": e.instituicao.nome_oficial if e.instituicao else "",
            "cidade": e.instituicao.cidade if e.instituicao else "",
            "abrangencia": e.instituicao.abrangencia if e.instituicao else "",
            "link": e.fonte.url if e.fonte else "",
            "status": e.status,
            "confianca": e.confianca,
            "cancelado": int(e.status == "cancelado"),
            "situacao_publicacao": e.situacao_publicacao,
            "atualizado_em": e.atualizado_em.isoformat() if e.atualizado_em else "",
        })
    return out


@router.get("/agenda")
def agenda(session: Session = Depends(get_session)):
    return _agenda_rows(session)


@router.get("/agenda/export/json")
def agenda_json(session: Session = Depends(get_session)):
    return Response(content=json.dumps(_agenda_rows(session), ensure_ascii=False, indent=2), media_type="application/json")


@router.get("/agenda/export/csv")
def agenda_csv(session: Session = Depends(get_session)):
    rows = _agenda_rows(session)
    fields = list(rows[0].keys()) if rows else ["id"]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: csv_seguro(v) for k, v in row.items()})
    return Response(content=buf.getvalue(), media_type="text/csv; charset=utf-8")


def _ics_escape(value: str) -> str:
    return str(value or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")


@router.get("/agenda/export/ics")
def agenda_ics(session: Session = Depends(get_session)):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Agenda Vale do Ribeira//PT",
        "X-WR-CALNAME:Agenda Vale do Ribeira",
    ]
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for row in _agenda_rows(session):
        if not row["data_inicio"]:
            continue
        ini = dt.date.fromisoformat(row["data_inicio"])
        fim = dt.date.fromisoformat(row["data_fim"] or row["data_inicio"]) + dt.timedelta(days=1)
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{row['id']}@agenda-vale",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ini:%Y%m%d}",
            f"DTEND;VALUE=DATE:{fim:%Y%m%d}",
            f"SUMMARY:{_ics_escape(row['titulo'])}",
            f"DESCRIPTION:{_ics_escape(row['descricao'])}",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    return Response(content="\r\n".join(lines), media_type="text/calendar; charset=utf-8")