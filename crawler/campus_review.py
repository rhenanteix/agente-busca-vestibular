"""Revisão dos dados de campus sem sobrescrever registros revisados."""
from __future__ import annotations

import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .campus_database import carregar_tudo_campus
from .common import BASE, csv_seguro

REVIEW_DIR = BASE / "revisao_campus"
TIPOS = ("cursos", "editais", "calendarios", "eventos", "bolsas", "vestibular")


def _safe_name(inst):
    return inst.lower().replace(" ", "_").replace(".", "").replace("/", "_")


def agrupar_por_instituicao(dados: dict) -> dict:
    insts = {}
    for key in TIPOS:
        for item in dados.get(key, []):
            inst = item["instituicao"]
            insts.setdefault(inst, {k: [] for k in TIPOS})[key].append(item)
    return insts


def gerar_planilha_revisao(con: sqlite3.Connection, instituicao: str = None):
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    dados = carregar_tudo_campus(con, instituicao)
    for inst, inst_dados in agrupar_por_instituicao(dados).items():
        rows = []
        for key in TIPOS:
            for item in inst_dados[key]:
                rows.append({
                    "tipo_registro": key[:-1] if key.endswith("s") else key,
                    "id": item["id"],
                    "instituicao": inst,
                    "titulo": item.get("nome") or item.get("titulo") or item.get("edicao") or "",
                    "detalhes": item.get("descricao") or item.get("duracao") or "",
                    "url_fonte": item.get("url_fonte") or item.get("url_pdf") or item.get("url") or item.get("edital_url") or "",
                    "status_atual": "automatico",
                    "status_novo": "",
                    "observacao": item.get("observacao", ""),
                    "revisor": "",
                    "data_revisao": "",
                })
        if rows:
            path = REVIEW_DIR / f"revisao_{_safe_name(inst)}.csv"
            with path.open("w", newline="", encoding="utf-8-sig") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
                w.writeheader()
                for row in rows:
                    w.writerow({k: csv_seguro(v) for k, v in row.items()})
            print(f"Planilha de revisão gerada: {path} ({len(rows)} itens)")
    return REVIEW_DIR


def aplicar_revisao(con: sqlite3.Connection, csv_path: Path):
    with csv_path.open(encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    atualizados = 0
    mapa = {
        "curso": "campus_cursos", "edital": "campus_editais",
        "calendario": "campus_calendarios", "evento": "campus_eventos",
        "bolsa": "campus_bolsas", "vestibular": "campus_vestibular",
    }
    with con:
        for row in rows:
            if not row.get("status_novo") or row["status_novo"] == row["status_atual"]:
                continue
            tabela = mapa.get(row["tipo_registro"])
            if not tabela:
                continue
            con.execute(
                f"UPDATE {tabela} SET atualizado_em=?, observacao=? WHERE id=?",  # noqa: S608  # nosec
                (agora, row.get("observacao", ""), row["id"]),
            )
            atualizados += 1
    print(f"Revisão aplicada: {atualizados} registros atualizados")
    return atualizados


def listar_pendentes(con: sqlite3.Connection, instituicao: str = None) -> list:
    dados = carregar_tudo_campus(con, instituicao)
    pendentes = []
    for inst, inst_dados in agrupar_por_instituicao(dados).items():
        for key in TIPOS:
            for item in inst_dados[key]:
                pendentes.append({
                    "instituicao": inst,
                    "tipo": key,
                    "id": item["id"],
                    "titulo": item.get("nome") or item.get("titulo") or item.get("edicao") or "N/A",
                    "url": item.get("url_fonte") or item.get("url_pdf") or item.get("url") or item.get("edital_url") or "",
                })
    return pendentes