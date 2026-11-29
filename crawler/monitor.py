"""Execuções e saúde persistente das fontes, com timestamps ISO UTC."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .reliability import now

STATUS_OK = "OK"
STATUS_SEM_NOVIDADES = "SEM_NOVIDADES"
STATUS_OPCIONAL = "FONTE_OPCIONAL_AUSENTE"
STATUS_ROBOTS = "BLOQUEADO_POR_ROBOTS"
STATUS_TIMEOUT = "TIMEOUT"
STATUS_SSL = "SSL_ERROR"
STATUS_HTTP = "HTTP_ERROR"
STATUS_PARSE = "PARSE_ERROR"
STATUS_PDF = "PDF_SEM_TEXTO"
STATUS_PARCIAL = "COLETA_PARCIAL"
STATUS_DESATUALIZADA = "FONTE_DESATUALIZADA"
STATUS_ERRO = "ERRO"


def setup(con):
    con.executescript(
        """CREATE TABLE IF NOT EXISTS execucoes (
      id INTEGER PRIMARY KEY, inicio TEXT, fim TEXT, duracao REAL, status TEXT,
      eventos INTEGER DEFAULT 0, novidades INTEGER DEFAULT 0, links INTEGER DEFAULT 0,
      falhas INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS fontes_estado (
      url TEXT PRIMARY KEY, nome TEXT, status TEXT, ultimo_sucesso TEXT, ultima_falha TEXT,
      falhas_consecutivas INTEGER DEFAULT 0, erro TEXT, atualizado_em TEXT,
      falha_maxima INTEGER DEFAULT 3, estrategia TEXT, ultimo_registro INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS fontes_execucoes (
      id INTEGER PRIMARY KEY, execucao_id INTEGER, url TEXT, inicio TEXT, fim TEXT,
      duracao REAL, status TEXT, eventos INTEGER, novidades INTEGER, links INTEGER,
      falhas INTEGER, erro TEXT);"""
    )
    existing = {r[1] for r in con.execute("PRAGMA table_info(fontes_estado)")}
    if "falha_maxima" not in existing:
        con.execute("ALTER TABLE fontes_estado ADD COLUMN falha_maxima INTEGER DEFAULT 3")
    if "estrategia" not in existing:
        con.execute("ALTER TABLE fontes_estado ADD COLUMN estrategia TEXT")
    if "ultimo_registro" not in existing:
        con.execute("ALTER TABLE fontes_estado ADD COLUMN ultimo_registro INTEGER DEFAULT 0")


def start(con):
    setup(con)
    with con:
        return con.execute(
            "INSERT INTO execucoes(inicio,status) VALUES(?,'EXECUTANDO')", (now(),)
        ).lastrowid


def _parse_iso(valor):
    if not valor:
        return None
    try:
        return dt.datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError:
        return None


def due(con, f):
    row = con.execute("SELECT atualizado_em FROM fontes_estado WHERE url=?", (f["url"],)).fetchone()
    if not row:
        return True
    atual = _parse_iso(now())
    anterior = _parse_iso(row[0])
    if atual is None or anterior is None:
        return True
    if anterior.tzinfo is None:
        anterior = anterior.replace(tzinfo=dt.timezone.utc)
    if atual.tzinfo is None:
        atual = atual.replace(tzinfo=dt.timezone.utc)
    return (atual - anterior).total_seconds() >= float(f.get("intervalo_coleta_horas", 0) or 0) * 3600


def error_status(error):
    import requests

    if error is None:
        return STATUS_OK
    if isinstance(error, requests.exceptions.SSLError):
        return STATUS_SSL
    if isinstance(error, requests.exceptions.Timeout):
        return STATUS_TIMEOUT
    text = str(error)
    mapa = {
        "BLOQUEADO POR ROBOTS": STATUS_ROBOTS,
        "BLOQUEADO_POR_ROBOTS": STATUS_ROBOTS,
        "HTML NÃO RECONHECIDO": STATUS_PARSE,
        "PARSE_ERROR": STATUS_PARSE,
        "PDF SEM TEXTO": STATUS_PDF,
        "PDF_SEM_TEXTO": STATUS_PDF,
        "HTTP": STATUS_HTTP,
        "COLETA_PARCIAL": STATUS_PARCIAL,
    }
    for chave, status in mapa.items():
        if chave in text:
            return status
    return STATUS_ERRO


def source(con, run, f, begin, events=0, news=0, links=0, error=None, estrategia=None):
    stamp = now()
    if error is not None and f.get("opcional"):
        status = STATUS_OPCIONAL
    else:
        status = error_status(error) if error is not None else (STATUS_OK if news else STATUS_SEM_NOVIDADES)
    message = (type(error).__name__ + ": " + str(error))[:250] if error is not None else ""
    begin_dt = _parse_iso(begin) or dt.datetime.now(dt.timezone.utc)
    stamp_dt = _parse_iso(stamp) or begin_dt
    with con:
        con.execute(
            """INSERT INTO fontes_estado(url,nome,status,ultimo_sucesso,ultima_falha,
            falhas_consecutivas,erro,atualizado_em,falha_maxima,estrategia,ultimo_registro)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(url) DO UPDATE SET status=excluded.status,
            ultimo_sucesso=COALESCE(excluded.ultimo_sucesso,fontes_estado.ultimo_sucesso),
            ultima_falha=COALESCE(excluded.ultima_falha,fontes_estado.ultima_falha),
            falhas_consecutivas=CASE WHEN excluded.ultima_falha IS NULL THEN 0
              ELSE fontes_estado.falhas_consecutivas+1 END,
            erro=excluded.erro,atualizado_em=excluded.atualizado_em,
            falha_maxima=excluded.falha_maxima,estrategia=excluded.estrategia,
            ultimo_registro=excluded.ultimo_registro""",
            (
                f["url"], f["nome"], status, None if error is not None else stamp,
                stamp if error is not None else None, int(error is not None), message,
                stamp, int(f.get("falha_maxima", 3)), estrategia or f.get("_estrategia", ""),
                events + links,
            ),
        )
        con.execute(
            "INSERT INTO fontes_execucoes(execucao_id,url,inicio,fim,duracao,status,eventos,"
            "novidades,links,falhas,erro) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                run, f["url"], begin, stamp, (stamp_dt - begin_dt).total_seconds(), status,
                events, news, links, int(error is not None), message,
            ),
        )


def finish(con, run, output: Path | None):
    stamp = now()
    with con:
        begin = con.execute("SELECT inicio FROM execucoes WHERE id=?", (run,)).fetchone()[0]
        counts = con.execute(
            "SELECT COALESCE(SUM(eventos),0),COALESCE(SUM(novidades),0),COALESCE(SUM(links),0),"
            "COALESCE(SUM(falhas),0) FROM fontes_execucoes WHERE execucao_id=?",
            (run,),
        ).fetchone()
        begin_dt = _parse_iso(begin)
        stamp_dt = _parse_iso(stamp)
        duracao = (stamp_dt - begin_dt).total_seconds() if begin_dt and stamp_dt else 0
        status = "PARCIAL" if counts[3] else "OK"
        con.execute(
            "UPDATE execucoes SET fim=?,duracao=?,status=?,eventos=?,novidades=?,links=?,falhas=? WHERE id=?",
            (stamp, duracao, status, *counts, run),
        )
    cur = con.execute("SELECT * FROM fontes_estado ORDER BY nome,url")
    rows = [dict(zip([c[0] for c in cur.description], r, strict=False)) for r in cur]
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        (output / "fontes.json").write_text(
            json.dumps({"atualizado_em": stamp, "fontes": rows}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (output / "fontes.txt").write_text(
            "\n".join(f"{r['status']} | {r['nome']} | {r['url']} | {r['erro']}" for r in rows),
            encoding="utf-8",
        )
    for r in rows:
        if r["falhas_consecutivas"] >= max(1, r["falha_maxima"]):
            print(
                f"::warning::Fonte com {r['falhas_consecutivas']} falhas consecutivas: "
                f"{r['nome']} ({r['status']})"
            )
    return rows