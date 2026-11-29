"""Ponto de entrada CLI com pipeline unificado e modos seguros."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from .campus_database import (
    inicializar_campus_db,
    salvar_bolsas,
    salvar_calendarios,
    salvar_cursos,
    salvar_editais,
    salvar_eventos_campus,
    salvar_vestibular,
)
from .campus_export import exportar_campus
from .campus_sources import get_source_for_config
from .common import BASE, CIDADE_FONTE, DB_PATH, MUNICIPIOS, SAIDA, utc_now
from .config import ConfigError, expandir, validar_config
from .database import carregar_base, conectar, salvar, salvar_docs
from .export import exportar
from .extraction import processar_fonte
from .monitor import due, finish, source, start
from .notify import notificar
from .reliability import now


def _carregar_config(caminho):
    cfg = json.loads(Path(caminho).read_text(encoding="utf-8"))
    return validar_config(cfg)


def _selecionar(fontes, only=None, sem_noticias=False):
    if only:
        fontes = [f for f in fontes if only.lower() in f["nome"].lower()]
    if sem_noticias:
        fontes = [f for f in fontes if not f["nome"].startswith("Notícias")]
    return fontes


def _processar_campus(con, fonte, hoje, agora):
    adapter = get_source_for_config(fonte)
    if adapter is None:
        return None
    data = adapter.coletar()
    inicializar_campus_db(con)
    salvar_cursos(con, data.cursos, agora)
    salvar_editais(con, data.editais, agora)
    salvar_calendarios(con, data.calendarios, agora)
    salvar_eventos_campus(con, data.eventos, agora)
    salvar_bolsas(con, data.bolsas, agora)
    salvar_vestibular(con, data.vestibular, agora)
    return {
        "fonte": fonte["nome"], "url": fonte["url"],
        "eventos": len(data.eventos), "editais": len(data.editais),
        "estrategia": fonte.get("_estrategia", "campus"),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Agenda Universitária - Vale do Ribeira")
    ap.add_argument("--check", action="store_true", help="valida acesso e extração sem gravar")
    ap.add_argument("--all", action="store_true", help="inclui eventos encerrados na exportação")
    ap.add_argument("--only")
    ap.add_argument("--sem-noticias", action="store_true")
    ap.add_argument("--campus", action="store_true", help="coleta somente fontes campus")
    ap.add_argument("--health", action="store_true", help="diagnóstico de saúde das fontes")
    ap.add_argument("--validate-config", action="store_true", help="apenas valida fontes.json")
    ap.add_argument("--dry-run", action="store_true", help="não grava banco, exports ou notificações")
    ap.add_argument("--alerta-dias", type=int, default=7)
    ap.add_argument("--reset", action="store_true", help="apaga o banco local (não use em produção)")
    ap.add_argument("--fontes", default=str(BASE / "fontes.json"))
    args = ap.parse_args(argv)

    try:
        cfg = _carregar_config(args.fontes)
    except (OSError, json.JSONDecodeError, ConfigError) as exc:
        print(f"Configuração inválida: {exc}", file=sys.stderr)
        return 2
    if args.validate_config:
        print(f"Configuração válida: {len(cfg['fontes'])} fontes declaradas.")
        return 0

    MUNICIPIOS[:] = cfg.get("municipios", [])
    CIDADE_FONTE.update({f["nome"]: f["cidade"] for f in cfg["fontes"] if f.get("cidade")})
    if args.reset and DB_PATH.exists():
        DB_PATH.unlink()

    hoje = dt.date.today()
    agora = utc_now()
    fontes = _selecionar(expandir(cfg), args.only, args.sem_noticias)
    if args.campus:
        fontes = [f for f in fontes if f.get("campus")]
    if args.health:
        con = conectar()
        try:
            rows = con.execute(
                "SELECT nome,url,status,falhas_consecutivas,erro,ultimo_sucesso,ultima_falha "
                "FROM fontes_estado ORDER BY nome"
            ).fetchall()
            print(json.dumps([
                dict(zip(("nome", "url", "status", "falhas", "erro", "ultimo_sucesso", "ultima_falha"), r, strict=False))
                for r in rows
            ], ensure_ascii=False, indent=2))
        finally:
            con.close()
        return 0

    if args.check or args.dry_run:
        falhas = 0
        for fonte in fontes:
            rotulo = fonte["nome"][:44]
            try:
                ev, docs = processar_fonte(fonte, hoje)
                print(f"[OK ] {rotulo:<44} {len(ev):>3} datas {len(docs):>3} links")
            except Exception as exc:
                if fonte.get("opcional"):
                    print(f"[-- ] {rotulo:<44} opcional ausente: {type(exc).__name__}")
                else:
                    falhas += 1
                    print(f"[ERR] {rotulo:<44} {type(exc).__name__}: {str(exc)[:80]}")
        return 1 if falhas else 0

    con = conectar()
    run = None
    try:
        run = start(con)
        novos = carregar_base(con, agora)
        docs_novos, falhas, resultados_campus = [], 0, []
        for fonte in fontes:
            rotulo = fonte["nome"] if not fonte["nome"].startswith("Notícias") else (
                f"Notícias: {fonte.get('filtro') or fonte['url'][45:80]}"
            )
            begin = now()
            if not due(con, fonte):
                print(f"[-- ] {rotulo[:44]:<44} fora do intervalo de coleta")
                continue
            try:
                campus = _processar_campus(con, fonte, hoje, agora) if fonte.get("campus") else None
                if campus:
                    resultados_campus.append(campus)
                    source(con, run, fonte, begin, events=campus["eventos"], links=campus["editais"])
                    print(f"[OK ] {rotulo[:44]:<44} campus {campus['eventos']} eventos")
                    continue
                ev, docs = processar_fonte(fonte, hoje)
                n_fonte = salvar(con, ev, agora)
                novos += n_fonte
                d_fonte = salvar_docs(con, docs, agora)
                docs_novos += d_fonte
                print(f"[OK ] {rotulo[:44]:<44} {len(ev):>3} datas {len(docs):>3} links")
                source(con, run, fonte, begin, events=len(ev), news=len(n_fonte), links=len(d_fonte))
            except Exception as exc:
                if fonte.get("opcional"):
                    print(f"[-- ] {rotulo[:44]:<44} não existe (normal): {type(exc).__name__}")
                    source(con, run, fonte, begin, error=RuntimeError("fonte opcional ausente"))
                    continue
                falhas += 1
                print(f"[ERR] {rotulo[:44]:<44} {type(exc).__name__}: {str(exc)[:80]}")
                source(con, run, fonte, begin, error=exc)
        rows, docs, pp = exportar(con, hoje, args.all, args.alerta_dias)
        exportar_campus(con, hoje)
        notificar([e for e in novos if e["fim"] >= hoje.isoformat()], pp, docs_novos)
        print(
            f"\n{len(rows)} eventos | {len(docs)} editais/links | {len(novos)} eventos novos | "
            f"{len(docs_novos)} links novos | {falhas} fontes com erro -> {SAIDA}/"
        )
    finally:
        con.close()
        if run is not None:
            try:
                con = conectar()
                try:
                    finish(con, run, SAIDA)
                finally:
                    con.close()
            except Exception as exc:
                print(f"Falha ao finalizar execução: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())