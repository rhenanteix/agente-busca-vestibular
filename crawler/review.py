"""Revisão local: python -m crawler.review --help."""
from __future__ import annotations

import argparse
import datetime as dt
import json

from .database import conectar
from .reliability import audit, now, record, validate_event

ACOES = {
    "confirmar": "conferido",
    "alterar": "alterado",
    "cancelar": "cancelado",
    "ocultar": None,
    "publicar": None,
}


def _datas_validas(inicio, fim):
    try:
        di = dt.date.fromisoformat(inicio) if inicio else None
        df = dt.date.fromisoformat(fim) if fim else None
    except ValueError as exc:
        raise ValueError("Datas devem estar no formato ISO YYYY-MM-DD") from exc
    if di and df and df < di:
        raise ValueError("Fim anterior ao início")
    return di, df


def review(
    con, event_id, action, observation="", institution=None, start=None, end=None,
    source=None, autor="revisor local",
):
    if action not in ACOES:
        raise ValueError("Ação não permitida: " + action)
    before = record(con, event_id)
    if not before:
        raise ValueError("Evento inexistente")
    if not observation.strip() and action in ("confirmar", "cancelar", "publicar"):
        raise ValueError("Informe a evidência oficial em --observacao")
    if source is not None:
        from urllib.parse import urlparse

        if urlparse(source).scheme != "https":
            raise ValueError("Fonte deve ser HTTPS")
    after = dict(before)
    if institution is not None:
        after["instituicao"] = institution
    if start:
        after["inicio"] = start
    if end:
        after["fim"] = end
    if start or end:
        di, df = _datas_validas(after["inicio"], after["fim"])
        if df < di:
            raise ValueError("Fim anterior ao início")
    if source:
        after["fonte_url"] = source
        after["url"] = source
    stamp = now()
    if action == "confirmar":
        after["status"] = "conferido"
        after["confianca"] = "conferido"
        after["verificado"] = 1
        after["publicado"] = 1
        after["ativo"] = 1
    elif action == "alterar":
        after["status"] = "alterado"
        after["confianca"] = after.get("confianca", "automatico")
        after["data_alterada_em"] = stamp
    elif action == "cancelar":
        after["status"] = "cancelado"
        after["confianca"] = "cancelado"
        after["verificado"] = 0
        after["ativo"] = 0
        after["publicado"] = 0
    elif action == "ocultar":
        after["ativo"] = 0
        after["publicado"] = 0
    elif action == "publicar":
        after["observacao"] = observation
        after["obs"] = observation
        after["ativo"] = 1
        after["publicado"] = 1
    after["observacao"] = observation or after.get("observacao", "")
    after["obs"] = observation or after.get("obs", "")
    after["revisado_em"] = stamp
    validate_event(after)
    with con:
        cols = [k for k in after if k != "id"]
        con.execute(
            "UPDATE eventos SET " + ",".join(k + "=?" for k in cols) + " WHERE id=?",  # noqa: S608  # nosec
            [after[k] for k in cols] + [event_id],
        )
        audit(con, event_id, action, before, after, stamp, autor)
    return after


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db")
    p.add_argument("--autor", default="revisor local", help="Autor da revisão")
    p.add_argument("acao", choices=list(ACOES) + ["listar", "historico"])
    p.add_argument("id", nargs="?")
    for opt in ("observacao", "instituicao", "inicio", "fim", "fonte"):
        p.add_argument("--" + opt)
    args = p.parse_args()
    with conectar(args.db) as con:
        if args.acao == "listar":
            rows = con.execute(
                "SELECT id FROM eventos WHERE ativo=1 AND status IN "
                "('automatico','previsao','alterado') ORDER BY inicio"
            ).fetchall()
            result = [record(con, r[0]) for r in rows]
        elif args.acao == "historico":
            if not args.id:
                raise ValueError("Informe o id do evento para o histórico")
            result = [
                dict(zip(("id", "acao", "antes", "depois", "criado_em", "autor"), r, strict=False))
                for r in con.execute(
                    "SELECT id,acao,antes,depois,criado_em,autor FROM historico "
                    "WHERE evento_id=? ORDER BY id",
                    (args.id,),
                )
            ]
        else:
            result = review(
                con, args.id, args.acao, args.observacao or "", args.instituicao,
                args.inicio, args.fim, args.fonte, args.autor,
            )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()