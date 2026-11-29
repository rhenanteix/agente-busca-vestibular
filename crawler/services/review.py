"""Revisão humana sobre eventos persistidos no PostgreSQL."""
from __future__ import annotations

from datetime import date, datetime, timezone
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from ..persistence.models import Evento, Historico

ACOES = {"confirmar", "alterar", "cancelar", "ocultar", "publicar"}


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _datas_validas(inicio: str | None, fim: str | None) -> None:
    try:
        di = date.fromisoformat(inicio) if inicio else None
        df = date.fromisoformat(fim) if fim else None
    except ValueError as exc:
        raise ValueError("Datas devem estar no formato ISO YYYY-MM-DD") from exc
    if di and df and df < di:
        raise ValueError("Fim anterior ao início")


def _json_value(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def _snapshot(evento: Evento) -> dict:
    return {
        c.name: _json_value(getattr(evento, c.name))
        for c in Evento.__table__.columns
    }


def apply_review(
    session: Session,
    event_id: str,
    action: str,
    observation: str = "",
    institution: str | None = None,
    start: str | None = None,
    end: str | None = None,
    source: str | None = None,
    autor: str = "revisor local",
) -> Evento:
    if action not in ACOES:
        raise ValueError(f"Ação não permitida: {action}")
    evento = session.get(Evento, event_id)
    if not evento:
        raise ValueError("Evento inexistente")
    if not observation.strip() and action in ("confirmar", "cancelar", "publicar"):
        raise ValueError("Informe a evidência oficial em observacao")
    if source is not None and urlparse(source).scheme != "https":
        raise ValueError("Fonte deve ser HTTPS")

    before = _snapshot(evento)
    if institution is not None:
        evento.instituicao_id = institution
    if start:
        evento.inicio = start
    if end:
        evento.fim = end
    if start or end:
        _datas_validas(evento.inicio, evento.fim)
    if source:
        evento.fonte_id = source

    stamp = _agora()
    if action == "confirmar":
        evento.status = "conferido"
        evento.confianca = "conferido"
        evento.situacao_publicacao = "publicado"
    elif action == "alterar":
        evento.status = "alterado"
        evento.confianca = evento.confianca or "automatico"
    elif action == "cancelar":
        evento.status = "cancelado"
        evento.confianca = "cancelado"
        evento.situacao_publicacao = "cancelado"
    elif action == "ocultar":
        evento.situacao_publicacao = "oculto"
    elif action == "publicar":
        evento.situacao_publicacao = "publicado"
    evento.atualizado_em = stamp
    evento.ultima_verificacao = stamp

    after = _snapshot(evento)
    session.add(
        Historico(
            evento_id=event_id,
            acao=action,
            antes=before,
            depois=after,
            criado_em=stamp,
            autor=autor,
        )
    )
    session.flush()
    return evento