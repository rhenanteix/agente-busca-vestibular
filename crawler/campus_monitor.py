"""Monitoramento unificado com o schema de crawler.monitor."""
from __future__ import annotations

import datetime as dt
import sqlite3

from .campus_database import inicializar_campus_db
from .common import DB_PATH
from .monitor import finish, source, start
from .reliability import now

TABELAS = (
    "campus_cursos",
    "campus_editais",
    "campus_calendarios",
    "campus_eventos",
    "campus_bolsas",
    "campus_vestibular",
)


def _parse(valor):
    if not valor:
        return None
    try:
        return dt.datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError:
        return None


def verificar_saude_campus(con: sqlite3.Connection = None) -> dict:
    con = con or sqlite3.connect(DB_PATH)
    inicializar_campus_db(con)
    relatorio = {
        "timestamp": now(),
        "tabelas": {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABELAS},  # noqa: S608  # nosec
        "instituicoes": {},
        "alertas": [],
    }
    insts = con.execute(
        """SELECT instituicao, COUNT(*) FROM (
            SELECT instituicao FROM campus_cursos
            UNION ALL SELECT instituicao FROM campus_editais
            UNION ALL SELECT instituicao FROM campus_calendarios
            UNION ALL SELECT instituicao FROM campus_eventos
            UNION ALL SELECT instituicao FROM campus_bolsas
            UNION ALL SELECT instituicao FROM campus_vestibular)
        GROUP BY instituicao"""
    ).fetchall()
    for inst, total in insts:
        relatorio["instituicoes"][inst] = total
        ult = con.execute(
            "SELECT MAX(atualizado_em) FROM campus_cursos WHERE instituicao=?", (inst,)
        ).fetchone()[0]
        dt_ult = _parse(ult)
        if dt_ult and dt.datetime.now(dt.timezone.utc) - dt_ult > dt.timedelta(days=7):
            relatorio["alertas"].append(
                {"instituicao": inst, "tipo": "dados_desatualizados", "mensagem": f"Última atualização: {ult}"}
            )
    return relatorio


def monitorar_fontes_campus(con: sqlite3.Connection, resultados: list) -> dict:
    run = start(con)
    resumo = {
        "run_id": run, "timestamp": now(), "fontes": [],
        "total_eventos": 0, "total_editais": 0, "erros": 0,
    }
    for r in resultados:
        nome = r.get("fonte", "Desconhecida")
        eventos = int(r.get("eventos", 0) or 0)
        editais = int(r.get("editais", 0) or 0)
        erro = r.get("erro")
        resumo["fontes"].append(
            {"nome": nome, "eventos": eventos, "editais": editais, "erro": str(erro) if erro else None}
        )
        resumo["total_eventos"] += eventos
        resumo["total_editais"] += editais
        resumo["erros"] += int(erro is not None)
        source(
            con, run,
            {"nome": nome, "url": r.get("url") or f"campus://{nome}", "opcional": r.get("opcional", False)},
            r.get("inicio") or now(), events=eventos, news=0, links=editais, error=erro,
            estrategia=r.get("estrategia"),
        )
    finish(con, run, None)
    return resumo


def gerar_relatorio_monitor(con: sqlite3.Connection, dias: int = 7) -> dict:
    desde = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dias)).isoformat()
    rows = con.execute(
        "SELECT id,inicio,fim,status,eventos,novidades,links,falhas FROM execucoes "
        "WHERE inicio >= ? ORDER BY inicio DESC", (desde,)
    ).fetchall()
    cols = ("id", "inicio", "fim", "status", "eventos", "novidades", "links", "falhas")
    runs = [dict(zip(cols, r, strict=False)) for r in rows]
    por_fonte = con.execute(
        "SELECT nome, COUNT(*) AS execucoes, SUM(eventos) AS total_eventos, "
        "SUM(links) AS total_links, SUM(falhas) AS erros FROM fontes_execucoes "
        "WHERE inicio >= ? GROUP BY nome", (desde,)
    ).fetchall()
    cols_fonte = ("nome", "execucoes", "total_eventos", "total_links", "erros")
    return {
        "periodo_dias": dias,
        "total_execucoes": len(runs),
        "execucoes_com_erro": sum(1 for r in runs if (r.get("falhas") or 0) > 0),
        "total_eventos_coletados": sum(r.get("eventos") or 0 for r in runs),
        "total_links_coletados": sum(r.get("links") or 0 for r in runs),
        "por_fonte": [dict(zip(cols_fonte, r, strict=False)) for r in por_fonte],
        "execucoes_recentes": runs[:10],
    }