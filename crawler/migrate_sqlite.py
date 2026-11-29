"""Migração idempotente de SQLite legado para PostgreSQL.

Uso:
    python -m crawler.migrate_sqlite --source agenda.db --dry-run
    python -m crawler.migrate_sqlite --source agenda.db --batch-size 500 --verify
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .persistence.database import create_db_engine, make_session_factory
from .persistence.models import (
    Bolsa,
    Calendario,
    Course,
    Documento,
    Evento,
    EventoAlias,
    Execucao,
    Fonte,
    FonteExecucao,
    Historico,
    Institution,
    ProcessoSeletivo,
    Revisao,
    WebhookEntrega,
)

_BATCH_SIZE = 500


def _id(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


def _dt(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _json(value: Any) -> Any:
    if value is None or value == "":
        return None
    if isinstance(value, dict | list):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


def _rows(con: sqlite3.Connection, table: str) -> list[dict[str, Any]]:
    cur = con.execute(f"SELECT * FROM {table}")  # noqa: S608  # nosec
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, row, strict=False)) for row in cur]


def _table_exists(con: sqlite3.Connection, table: str) -> bool:
    return con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone() is not None


def _institution_id(nome: str) -> str:
    return _id("instituicao", nome)


def _merge(session: Session, model, values: dict[str, Any], batch: list) -> None:
    session.merge(model(**values))
    batch.append(model)
    if len(batch) >= _BATCH_SIZE:
        session.commit()
        batch.clear()


def _migrate_instituicoes(con, session, batch) -> None:
    nomes: set[str] = set()
    for table in ("eventos", "documentos", "campus_cursos", "campus_editais", "campus_calendarios", "campus_eventos", "campus_bolsas", "campus_vestibular"):
        if not _table_exists(con, table):
            continue
        for row in _rows(con, table):
            nome = row.get("instituicao")
            if nome:
                nomes.add(str(nome))
    for nome in sorted(nomes):
        _merge(session, Institution, {
            "id": _institution_id(nome),
            "nome_oficial": nome,
            "nome_abreviado": nome[:120],
            "cidade": None,
            "estado": None,
            "abrangencia": "regional",
            "situacao": "ativa",
        }, batch)


def _migrate_eventos(con, session, batch) -> None:
    if not _table_exists(con, "eventos"):
        return
    for row in _rows(con, "eventos"):
        _merge(session, Evento, {
            "id": row["id"],
            "instituicao_id": _institution_id(row["instituicao"]) if row.get("instituicao") else None,
            "categoria": row.get("tipo"),
            "tipo": row.get("tipo"),
            "titulo": row.get("titulo") or "",
            "descricao": row.get("obs") or row.get("observacao"),
            "inicio": row.get("inicio"),
            "fim": row.get("fim"),
            "status": row.get("status") or "automatico",
            "confianca": row.get("confianca") or row.get("status") or "automatico",
            "evidencia": _json(row.get("evidencia")),
            "situacao_publicacao": "cancelado" if row.get("status") == "cancelado" else ("oculto" if not row.get("ativo", 1) else "publicado"),
            "ultima_verificacao": _dt(row.get("ultima_verificacao")),
            "atualizado_em": _dt(row.get("ultima_verificacao")) or _dt(row.get("ultima_vez")),
        }, batch)


def _migrate_documentos(con, session, batch) -> None:
    if not _table_exists(con, "documentos"):
        return
    for row in _rows(con, "documentos"):
        _merge(session, Documento, {
            "id": row["id"],
            "instituicao_id": _institution_id(row["instituicao"]) if row.get("instituicao") else None,
            "titulo": row.get("titulo") or "",
            "tipo": row.get("tipo"),
            "url": row.get("url") or "",
            "data_publicacao": row.get("pub"),
            "data_coleta": _dt(row.get("primeira_vez")),
            "versao": 1,
            "situacao": "ativo",
            "atualizado_em": _dt(row.get("ultima_vez")),
        }, batch)


def _migrate_campus(con, session, batch) -> None:
    if _table_exists(con, "campus_cursos"):
        for row in _rows(con, "campus_cursos"):
            _merge(session, Course, {
                "id": row["id"],
                "instituicao_id": _institution_id(row["instituicao"]),
                "nome": row.get("nome") or "",
                "grau": row.get("grau"),
                "modalidade": row.get("modalidade"),
                "turno": row.get("turno"),
                "duracao": row.get("duracao"),
                "situacao": "ativo",
                "atualizado_em": _dt(row.get("atualizado_em")),
            }, batch)
    if _table_exists(con, "campus_bolsas"):
        for row in _rows(con, "campus_bolsas"):
            _merge(session, Bolsa, {
                "id": row["id"],
                "instituicao_id": _institution_id(row["instituicao"]),
                "nome": row.get("nome") or "",
                "categoria": row.get("tipo"),
                "descricao": row.get("descricao"),
                "valor": row.get("valor"),
                "requisitos": row.get("requisitos"),
                "inscricoes_fim": row.get("prazo_inscricao"),
                "link_oficial": row.get("edital_url"),
                "situacao": "previsto",
                "atualizado_em": _dt(row.get("atualizado_em")),
            }, batch)
    if _table_exists(con, "campus_calendarios"):
        for row in _rows(con, "campus_calendarios"):
            _merge(session, Calendario, {
                "id": row["id"],
                "instituicao_id": _institution_id(row["instituicao"]),
                "ano": int(row.get("ano") or 0),
                "semestre": int(row.get("semestre") or 0),
                "descricao": row.get("descricao"),
                "url_pdf": row.get("url_pdf"),
                "data_inicio": row.get("data_inicio"),
                "data_fim": row.get("data_fim"),
                "atualizado_em": _dt(row.get("atualizado_em")),
            }, batch)
    if _table_exists(con, "campus_vestibular"):
        for row in _rows(con, "campus_vestibular"):
            _merge(session, ProcessoSeletivo, {
                "id": row["id"],
                "instituicao_id": _institution_id(row["instituicao"]),
                "nome": row.get("edicao") or "Vestibular",
                "edicao": row.get("edicao"),
                "inscricoes_inicio": row.get("inscricoes_inicio"),
                "inscricoes_fim": row.get("inscricoes_fim"),
                "situacao": "previsto",
                "link_oficial": row.get("url"),
                "atualizado_em": _dt(row.get("atualizado_em")),
            }, batch)


def _migrate_fontes(con, session, batch) -> None:
    if not _table_exists(con, "fontes_estado"):
        return
    for row in _rows(con, "fontes_estado"):
        _merge(session, Fonte, {
            "id": _id("fonte", row.get("url") or ""),
            "nome": row.get("nome") or "",
            "url": row.get("url") or "",
            "status": row.get("status") or "OK",
            "falhas_consecutivas": int(row.get("falhas_consecutivas") or 0),
            "ultima_execucao": _dt(row.get("ultima_falha")) or _dt(row.get("atualizado_em")),
            "ultima_execucao_sucesso": _dt(row.get("ultimo_sucesso")),
            "atualizado_em": _dt(row.get("atualizado_em")),
        }, batch)


def _migrate_execucoes(con, session, batch) -> None:
    if _table_exists(con, "execucoes"):
        for row in _rows(con, "execucoes"):
            _merge(session, Execucao, {
                "id": row["id"],
                "inicio": _dt(row.get("inicio")),
                "fim": _dt(row.get("fim")),
                "duracao": row.get("duracao"),
                "status": row.get("status") or "EXECUTANDO",
                "eventos": int(row.get("eventos") or 0),
                "novidades": int(row.get("novidades") or 0),
                "links": int(row.get("links") or 0),
                "falhas": int(row.get("falhas") or 0),
            }, batch)
    if _table_exists(con, "fontes_execucoes"):
        for row in _rows(con, "fontes_execucoes"):
            _merge(session, FonteExecucao, {
                "id": row["id"],
                "execucao_id": row.get("execucao_id"),
                "url": row.get("url") or "",
                "inicio": _dt(row.get("inicio")),
                "fim": _dt(row.get("fim")),
                "duracao": row.get("duracao"),
                "status": row.get("status"),
                "eventos": int(row.get("eventos") or 0),
                "novidades": int(row.get("novidades") or 0),
                "links": int(row.get("links") or 0),
                "falhas": int(row.get("falhas") or 0),
                "erro": row.get("erro"),
            }, batch)
    if _table_exists(con, "historico"):
        for row in _rows(con, "historico"):
            _merge(session, Historico, {
                "id": row["id"],
                "evento_id": row.get("evento_id") or "",
                "acao": row.get("acao") or "",
                "antes": _json(row.get("antes")),
                "depois": _json(row.get("depois")),
                "criado_em": _dt(row.get("criado_em")),
                "autor": row.get("autor") or "crawler",
            }, batch)
    if _table_exists(con, "revisoes_pendentes"):
        for row in _rows(con, "revisoes_pendentes"):
            _merge(session, Revisao, {
                "id": row["id"],
                "evento_id": row.get("evento_id") or "",
                "evidencia": _json(row.get("evidencia")),
                "motivo": row.get("motivo") or "revisao",
                "status": row.get("status") or "pendente",
                "criado_em": _dt(row.get("criado_em")),
                "resolvido_em": _dt(row.get("resolvido_em")),
                "autor": row.get("autor"),
            }, batch)
    if _table_exists(con, "webhook_entregas"):
        for row in _rows(con, "webhook_entregas"):
            _merge(session, WebhookEntrega, {
                "idempotencia_key": row["idempotencia_key"],
                "url": row.get("url") or "",
                "payload_hash": row.get("payload_hash") or "",
                "status": row.get("status") or "",
                "tentativas": int(row.get("tentativas") or 0),
                "erro": row.get("erro"),
                "criado_em": _dt(row.get("criado_em")),
                "atualizado_em": _dt(row.get("atualizado_em")),
            }, batch)
    if _table_exists(con, "eventos_aliases"):
        for row in _rows(con, "eventos_aliases"):
            _merge(session, EventoAlias, {
                "alias": row["alias"],
                "evento_id": row.get("evento_id") or "",
                "criado_em": _dt(row.get("criado_em")),
            }, batch)


def _count(session: Session, model) -> int:
    return int(session.scalar(select(func.count()).select_from(model)) or 0)


def migrate(source: str, dry_run: bool = False, batch_size: int = 500, verify: bool = False) -> dict:
    global _BATCH_SIZE
    _BATCH_SIZE = max(1, batch_size)
    if not os.path.exists(source):
        raise FileNotFoundError(source)
    con = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    report: dict[str, Any] = {"source": source, "dry_run": dry_run, "tables": {}}
    try:
        if dry_run:
            for table in ("eventos", "documentos", "historico", "execucoes", "fontes_estado", "fontes_execucoes", "revisoes_pendentes", "webhook_entregas", "eventos_aliases", "campus_cursos", "campus_bolsas", "campus_calendarios", "campus_vestibular"):
                report["tables"][table] = len(_rows(con, table)) if _table_exists(con, table) else 0
            return report
        engine = create_db_engine()
        factory = make_session_factory(engine)
        with factory() as session:
            batch: list = []
            _migrate_instituicoes(con, session, batch)
            _migrate_eventos(con, session, batch)
            _migrate_documentos(con, session, batch)
            _migrate_campus(con, session, batch)
            _migrate_fontes(con, session, batch)
            _migrate_execucoes(con, session, batch)
            session.commit()
            if verify:
                report["target"] = {
                    "eventos": _count(session, Evento),
                    "documentos": _count(session, Documento),
                    "historico": _count(session, Historico),
                    "execucoes": _count(session, Execucao),
                    "fontes": _count(session, Fonte),
                    "fontes_execucoes": _count(session, FonteExecucao),
                    "revisoes": _count(session, Revisao),
                    "webhook_entregas": _count(session, WebhookEntrega),
                    "eventos_aliases": _count(session, EventoAlias),
                }
                report["source_counts"] = {
                    "eventos": len(_rows(con, "eventos")) if _table_exists(con, "eventos") else 0,
                    "documentos": len(_rows(con, "documentos")) if _table_exists(con, "documentos") else 0,
                    "historico": len(_rows(con, "historico")) if _table_exists(con, "historico") else 0,
                    "execucoes": len(_rows(con, "execucoes")) if _table_exists(con, "execucoes") else 0,
                    "fontes": len(_rows(con, "fontes_estado")) if _table_exists(con, "fontes_estado") else 0,
                    "fontes_execucoes": len(_rows(con, "fontes_execucoes")) if _table_exists(con, "fontes_execucoes") else 0,
                    "revisoes": len(_rows(con, "revisoes_pendentes")) if _table_exists(con, "revisoes_pendentes") else 0,
                    "webhook_entregas": len(_rows(con, "webhook_entregas")) if _table_exists(con, "webhook_entregas") else 0,
                    "eventos_aliases": len(_rows(con, "eventos_aliases")) if _table_exists(con, "eventos_aliases") else 0,
                }
        return report
    finally:
        con.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="agenda.db")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    report = migrate(args.source, args.dry_run, args.batch_size, args.verify)
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())