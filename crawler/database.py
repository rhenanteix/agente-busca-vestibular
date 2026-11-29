import csv
import hashlib
import json
import sqlite3

from .common import BASE, DB_PATH, norm
from .reliability import (
    audit,
    identity,
    identity_aliases,
    migrate,
    record,
    registrar_pendencia,
    validate_event,
)


def conectar(path=None):
    con = sqlite3.connect(path or DB_PATH)
    con.execute(
        """CREATE TABLE IF NOT EXISTS eventos(
        id TEXT PRIMARY KEY, escopo TEXT, instituicao TEXT, tipo TEXT, titulo TEXT,
        inicio TEXT, fim TEXT, url TEXT, verificado INTEGER DEFAULT 0, obs TEXT,
        primeira_vez TEXT, ultima_vez TEXT)"""
    )
    con.execute(
        """CREATE TABLE IF NOT EXISTS documentos(
        id TEXT PRIMARY KEY, instituicao TEXT, titulo TEXT, tipo TEXT, url TEXT,
        pub TEXT, primeira_vez TEXT, ultima_vez TEXT)"""
    )
    migrate(con)
    return con


def chave(e):
    extra = norm(e["titulo"])[:50] if e["instituicao"].startswith("Notícias") else ""
    return hashlib.sha1(
        f"{norm(e['instituicao'])}|{e['tipo']}|{e['inicio']}|{e['fim']}|{extra}".encode(),
        usedforsecurity=False,
    ).hexdigest()[:16]


def _status_inicial(e):
    return e.get("status") or (
        "previsao"
        if e.get("obs", "").startswith("PREVISÃO")
        else "conferido"
        if e.get("verificado")
        else "automatico"
    )


def _registrar_alias(con, ident, e, agora):
    for alias in identity_aliases(e):
        con.execute(
            "INSERT OR IGNORE INTO eventos_aliases(alias,evento_id,criado_em) VALUES(?,?,?)",
            (alias, ident, agora),
        )


def salvar(con, eventos, agora):
    novos = []
    with con:
        for original in eventos:
            e = dict(original)
            validate_event(e)
            ident = identity(e)
            matches = con.execute("SELECT id FROM eventos WHERE identidade=?", (ident,)).fetchall()
            old = record(con, matches[0][0]) if len(matches) == 1 else None
            if not old:
                exact = [record(con, r[0]) for r in matches]
                old = next(
                    (r for r in exact if (r["inicio"], r["fim"]) == (e["inicio"], e["fim"])),
                    None,
                )
            if old:
                key = old["id"]
                changed = (old["inicio"], old["fim"]) != (e["inicio"], e["fim"])
                if changed and e.get("_base"):
                    continue
                if changed and old["status"] != "cancelado" and old["ativo"] and old.get("revisado_em"):
                    registrar_pendencia(
                        con,
                        key,
                        {
                            "inicio": e["inicio"],
                            "fim": e["fim"],
                            "fonte_url": e.get("fonte_url", e["url"]),
                            "trecho": e.get("trecho", e["titulo"]),
                        },
                        "divergencia_coleta_revisada",
                        agora,
                    )
                    audit(con, key, "divergencia_revisao", record(con, key), e, agora)
                    continue
                if changed and old["status"] != "cancelado" and old["ativo"]:
                    obs_val = e.get("observacao", e.get("obs", ""))
                    con.execute(
                        "UPDATE eventos SET inicio=?,fim=?,status='alterado',confianca='automatico',"
                        "verificado=0,data_alterada_em=?,ultima_verificacao=?,ultima_vez=?,trecho=?,"
                        "fonte_titulo=?,observacao=?,evidencia=? WHERE id=?",
                        (
                            e["inicio"], e["fim"], agora, agora, agora,
                            e.get("trecho", e["titulo"]), e["titulo"], obs_val,
                            json.dumps(e.get("evidencia", {}), ensure_ascii=False, default=str), key,
                        ),
                    )
                    audit(con, key, "data_alterada", old, record(con, key), agora)
                    _registrar_alias(con, ident, e, agora)
                    novos.append(dict(e, status="alterado", anterior={"inicio": old["inicio"], "fim": old["fim"]}))
                elif not changed:
                    con.execute(
                        "UPDATE eventos SET ultima_vez=?,ultima_verificacao=? WHERE id=?",
                        (agora, agora, key),
                    )
                continue
            key = hashlib.sha256((ident + e["inicio"] + e["fim"]).encode()).hexdigest()[:16]
            status = _status_inicial(e)
            values = dict(
                id=key, escopo=e["escopo"], instituicao=e["instituicao"], tipo=e["tipo"],
                titulo=e["titulo"], inicio=e["inicio"], fim=e["fim"], url=e["url"],
                verificado=int(status == "conferido"), obs=e.get("obs", ""),
                primeira_vez=agora, ultima_vez=agora, status=status, confianca=status,
                fonte_url=e.get("fonte_url", e["url"]), fonte_titulo=e.get("fonte_titulo", e["titulo"]),
                primeira_verificacao=agora, ultima_verificacao=agora,
                observacao=e.get("observacao", e.get("obs", "")), ativo=1,
                identidade=ident, trecho=e.get("trecho", e["titulo"]), ano=int(e["inicio"][:4]),
                publicado=1, situacao_temporal="futuro",
                evidencia=json.dumps(e.get("evidencia", {}), ensure_ascii=False, default=str),
                id_oficial=e.get("id_oficial", ""), edicao=e.get("edicao", ""),
                fase=e.get("fase", ""), curso=e.get("curso", ""), campus=e.get("campus", ""),
            )
            con.execute(
                f"INSERT INTO eventos ({','.join(values)}) VALUES ({','.join('?' for _ in values)})",  # noqa: S608  # nosec
                tuple(values.values()),
            )
            audit(con, key, "created", None, record(con, key), agora)
            _registrar_alias(con, ident, e, agora)
            novos.append(dict(e, status=status))
    return novos


def salvar_docs(con, docs, agora):
    novos = []
    for d in docs:
        if not d.get("url"):
            continue
        k = hashlib.sha1(d["url"].encode(), usedforsecurity=False).hexdigest()[:16]
        if con.execute("SELECT 1 FROM documentos WHERE id=?", (k,)).fetchone() is None:
            con.execute(
                "INSERT INTO documentos VALUES(?,?,?,?,?,?,?,?)",
                (k, d["instituicao"], d["titulo"], d["tipo"], d["url"], d.get("pub", ""), agora, agora),
            )
            novos.append(d)
        else:
            con.execute("UPDATE documentos SET ultima_vez=? WHERE id=?", (agora, k))
    con.commit()
    return novos


def carregar_base(con, agora):
    f = BASE / "eventos_base.csv"
    if not f.exists():
        return []
    with f.open(encoding="utf-8") as fh:
        eventos = []
        for r in csv.DictReader(fh):
            r["fim"] = r.get("fim") or r["inicio"]
            r["verificado"] = int(r.get("verificado") or 0)
            r["_base"] = True
            eventos.append(r)
    return salvar(con, eventos, agora)