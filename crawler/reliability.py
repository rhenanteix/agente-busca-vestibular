"""Validação, identidade canônica e trilha de auditoria."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from urllib.parse import urlparse

STATUSES = {"conferido", "previsao", "automatico", "desatualizado", "cancelado", "alterado"}
STATUS_PUBLICACAO = {"publicado", "oculto", "cancelado"}
SITUACAO_TEMPORAL = {"futuro", "em_andamento", "encerrado", "sem_data"}
TYPES = {"isencao", "inscricao", "prova", "resultado", "matricula", "edital", "academico", "evento"}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _data(value, campo):
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{campo} deve ser ISO YYYY-MM-DD") from exc


def validate_event(e, today=None, horizon=800):
    today = today or dt.date.today()
    start, end = _data(e["inicio"], "inicio"), _data(e["fim"], "fim")
    if end < start:
        raise ValueError("Fim anterior ao início")
    if any(abs((d - today).days) > horizon for d in (start, end)):
        raise ValueError("Data fora da janela de 800 dias")
    if e.get("tipo") not in TYPES or not e.get("instituicao", "").strip():
        raise ValueError("Categoria e instituição são obrigatórias")
    if urlparse(e.get("fonte_url") or e.get("url", "")).scheme not in ("https", "http"):
        raise ValueError("Fonte HTTP(S) obrigatória")
    if e.get("status", "automatico") not in STATUSES:
        raise ValueError("Status inválido")
    if e.get("confianca", e.get("status", "automatico")) not in STATUSES:
        raise ValueError("Confiabilidade inválida")


def _canonico(e):
    from .common import norm
    from .dates import RE_RANGE_NUM, RE_RANGE_TXT, RE_SINGLE_NUM, RE_SINGLE_TXT

    titulo = e.get("titulo", "")
    for pattern in (RE_RANGE_NUM, RE_RANGE_TXT, RE_SINGLE_NUM, RE_SINGLE_TXT):
        titulo = pattern.sub("<data>", titulo)
    titulo = re.sub(r"\s+", " ", norm(titulo)).strip()
    instituicao = norm(e.get("instituicao", ""))
    tipo = norm(e.get("tipo", ""))
    edicao = norm(e.get("edicao", ""))
    ano = str(e.get("ano") or e.get("inicio", "")[:4] or "")
    fase = norm(e.get("fase", ""))
    curso = norm(e.get("curso", ""))
    campus = norm(e.get("campus", ""))
    oficial = norm(e.get("id_oficial", ""))
    return "|".join((instituicao, tipo, edicao, ano, fase, curso, campus, oficial, titulo))


def identity(e):
    return hashlib.sha256(_canonico(e).encode("utf-8")).hexdigest()


def identity_aliases(e):
    """Chaves secundárias para associar fontes/URLs sem mudar o ID persistente."""
    from .common import norm

    chaves = {identity(e)}
    titulo = re.sub(r"\s+", " ", norm(e.get("titulo", ""))).strip()
    chaves.add(hashlib.sha256(f"titulo|{norm(e.get('instituicao', ''))}|{titulo}".encode()).hexdigest())
    if e.get("url"):
        chaves.add(hashlib.sha256(f"url|{norm(e['url'])}".encode()).hexdigest())
    return chaves


def audit(con, event_id, action, before, after, timestamp, actor="crawler"):
    con.execute(
        "INSERT INTO historico(evento_id,acao,antes,depois,criado_em,autor) VALUES(?,?,?,?,?,?)",
        (
            event_id,
            action,
            json.dumps(before, ensure_ascii=False, default=str),
            json.dumps(after, ensure_ascii=False, default=str),
            timestamp,
            actor,
        ),
    )


def record(con, event_id):
    cur = con.execute("SELECT * FROM eventos WHERE id=?", (event_id,))
    row = cur.fetchone()
    return dict(zip([c[0] for c in cur.description], row, strict=False)) if row else None


def registrar_pendencia(con, event_id, evidencia, motivo, agora=None):
    agora = agora or now()
    con.execute(
        "INSERT INTO revisoes_pendentes(evento_id,evidencia,motivo,status,criado_em) VALUES(?,?,?,?,?)",
        (
            event_id,
            json.dumps(evidencia, ensure_ascii=False, default=str),
            motivo,
            "pendente",
            agora,
        ),
    )
    return con.execute("SELECT last_insert_rowid()").fetchone()[0]


def migrate(con):
    fields = {
        "status": "TEXT",
        "confianca": "TEXT",
        "fonte_url": "TEXT",
        "fonte_titulo": "TEXT",
        "primeira_verificacao": "TEXT",
        "ultima_verificacao": "TEXT",
        "data_alterada_em": "TEXT",
        "observacao": "TEXT DEFAULT ''",
        "ativo": "INTEGER DEFAULT 1",
        "identidade": "TEXT",
        "revisado_em": "TEXT",
        "trecho": "TEXT",
        "ano": "INTEGER",
        "publicado": "INTEGER DEFAULT 1",
        "situacao_temporal": "TEXT",
        "evidencia": "TEXT",
        "id_oficial": "TEXT",
        "edicao": "TEXT",
        "fase": "TEXT",
        "curso": "TEXT",
        "campus": "TEXT",
    }
    existing = {r[1] for r in con.execute("PRAGMA table_info(eventos)")}
    for name, sql in fields.items():
        if name not in existing:
            con.execute(f"ALTER TABLE eventos ADD COLUMN {name} {sql}")
    con.execute(
        """CREATE TABLE IF NOT EXISTS historico(
        id INTEGER PRIMARY KEY, evento_id TEXT, acao TEXT, antes TEXT, depois TEXT,
        criado_em TEXT, autor TEXT)"""
    )
    con.execute(
        """CREATE TABLE IF NOT EXISTS revisoes_pendentes(
        id INTEGER PRIMARY KEY, evento_id TEXT, evidencia TEXT, motivo TEXT,
        status TEXT, criado_em TEXT, resolvido_em TEXT, autor TEXT)"""
    )
    con.execute(
        """CREATE TABLE IF NOT EXISTS eventos_aliases(
        alias TEXT PRIMARY KEY, evento_id TEXT, criado_em TEXT)"""
    )
    con.execute(
        """CREATE TABLE IF NOT EXISTS webhook_entregas(
        idempotencia_key TEXT PRIMARY KEY, url TEXT, payload_hash TEXT,
        status TEXT, tentativas INTEGER DEFAULT 0, erro TEXT,
        criado_em TEXT, atualizado_em TEXT)"""
    )
    con.execute(
        """UPDATE eventos SET status=CASE WHEN obs LIKE 'PREVISÃO%' THEN 'previsao'
        WHEN verificado=1 THEN 'conferido' ELSE 'automatico' END WHERE status IS NULL"""
    )
    con.execute(
        """UPDATE eventos SET confianca=COALESCE(confianca,status),
        fonte_url=COALESCE(fonte_url,url), fonte_titulo=COALESCE(fonte_titulo,titulo),
        primeira_verificacao=COALESCE(primeira_verificacao,primeira_vez),
        ultima_verificacao=COALESCE(ultima_verificacao,ultima_vez),
        trecho=COALESCE(trecho,titulo),
        ano=COALESCE(ano,CAST(substr(inicio,1,4) AS INTEGER)),
        observacao=COALESCE(NULLIF(observacao,''),obs,''),
        publicado=CASE WHEN ativo=0 THEN 0 ELSE 1 END"""
    )
    for (key,) in con.execute("SELECT id FROM eventos WHERE identidade IS NULL").fetchall():
        con.execute("UPDATE eventos SET identidade=? WHERE id=?", (identity(record(con, key)), key))
    con.execute("CREATE INDEX IF NOT EXISTS eventos_identidade ON eventos(identidade)")
    con.execute("CREATE INDEX IF NOT EXISTS revisoes_pendentes_evento ON revisoes_pendentes(evento_id)")
    con.commit()