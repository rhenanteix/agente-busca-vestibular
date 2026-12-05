"""Agente escolar: coleta, classifica e (opcionalmente) persiste.

Uso (dry-run, sem banco e sem escrever nada):

    python scripts/agente_escolar.py --dry-run

Persistência (precisa de ``DATABASE_URL`` e das tabelas migradas):

    python scripts/agente_escolar.py --persist

Sem ``INSTAGRAM_ACCESS_TOKEN`` e ``INSTAGRAM_BUSINESS_ACCOUNT_ID``,
o provedor real fica indisponível e a rotina usa o provedor
sintético, deixando claro no resumo. A saída é JSON no stdout
(ou no arquivo de ``--saida``) com título, tipo, prazo, confiança
e links — nunca com tokens.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from crawler.collectors.social.instagram import InstagramCollector, create_provider  # noqa: E402
from crawler.intelligence.agente_escolar import analisar_post, filtrar_novos  # noqa: E402
from crawler.intelligence.deduplication import content_hash  # noqa: E402
from crawler.regional.social_profiles import listar_perfis, upsert_social_profiles  # noqa: E402


def _resumo_por_perfil(perfil: dict, resultado: dict, classificacoes: list) -> dict:
    return {
        "username": perfil["username"],
        "instituicao": perfil["nome"],
        "municipio": perfil["municipio"],
        "status": resultado["status"],
        "posts_coletados": len(resultado.get("posts", [])),
        "novos": len(classificacoes),
        "itens": [
            {
                "titulo": item.titulo,
                "tipo": item.tipo,
                "tipos": item.tipos,
                "data_limite": item.data_limite.isoformat() if item.data_limite else None,
                "data_evento": item.data_evento.isoformat() if item.data_evento else None,
                "vagas": item.vagas,
                "link_oficial": item.link_oficial,
                "confianca": item.confianca,
                "precisa_revisao": item.precisa_revisao,
                "permalink": item.permalink,
            }
            for item in classificacoes
        ],
    }


def rodar(*, limit: int, provedor: str, persist: bool) -> dict:
    from crawler.persistence.database import create_db_engine, session_scope
    from crawler.persistence.models import Evento, Revisao, SocialPost

    provider = create_provider(provedor)
    collector = InstagramCollector(provider)
    perfis = listar_perfis()
    resumo: dict = {
        "provedor": provider.name,
        "provedor_disponivel": provider.available,
        "persist": persist,
        "perfis": [],
    }
    if not provider.available:
        resumo["aviso"] = (
            "Provedor real indisponível sem INSTAGRAM_ACCESS_TOKEN e "
            "INSTAGRAM_BUSINESS_ACCOUNT_ID; usando provedor sintético."
        )

    engine = None
    if persist:
        engine = create_db_engine()
        with session_scope(engine) as session:
            upsert_social_profiles(session)

    total_novos = 0
    for perfil in perfis:
        resultado = collector.collect(perfil, limit=limit)
        classificacoes = [
            analisar_post(post, perfil) for post in resultado.get("posts", [])
        ]
        existentes: list[dict] = []
        if persist and engine is not None:
            with session_scope(engine) as session:
                existentes = [
                    {
                        "external_id": row.external_id,
                        "url": row.permalink,
                        "title": None,
                        "start_date": None,
                    }
                    for row in session.query(SocialPost)
                    .filter_by(profile_id=perfil["id"])
                    .all()
                ]
        novos, _duplicados = filtrar_novos(classificacoes, existentes)
        total_novos += len(novos)

        if persist and engine is not None and novos:
            with session_scope(engine) as session:
                for item in novos:
                    evento = item.to_evento_dict()
                    if session.get(Evento, evento["id"]) is None:
                        session.add(Evento(**evento))
                    if session.get(SocialPost, f"spost-{item.external_id}") is None:
                        session.add(
                            SocialPost(
                                id=f"spost-{item.external_id}",
                                profile_id=perfil["id"],
                                external_id=item.external_id,
                                permalink=item.permalink,
                                caption=item.caption or None,
                                published_at=item.published_at,
                                media_type=None,
                                content_hash=content_hash(item.permalink or item.titulo),
                                raw_excerpt=item.titulo,
                                extraction_status="classificado",
                                regional_scope=evento["regional_scope"],
                            )
                        )
                    if item.precisa_revisao:
                        session.add(
                            Revisao(
                                evento_id=evento["id"],
                                evidencia=evento["evidencia"],
                                motivo=item.revisao_motivo(),
                                status="pendente",
                            )
                        )
        resumo["perfis"].append(_resumo_por_perfil(perfil, resultado, novos))

    resumo["total_novos"] = total_novos
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--provedor", default="auto")
    parser.add_argument("--persist", action="store_true", help="Grava no banco (padrão: dry-run)")
    parser.add_argument("--dry-run", action="store_true", help="Não grava no banco (padrão)")
    parser.add_argument("--saida", type=Path, default=None)
    args = parser.parse_args()
    persist = args.persist and not args.dry_run
    resumo = rodar(limit=args.limit, provedor=args.provedor, persist=persist)
    texto = json.dumps(resumo, ensure_ascii=False, indent=2)
    if args.saida:
        args.saida.write_text(texto + "\n", encoding="utf-8")
    else:
        print(texto)


if __name__ == "__main__":
    main()
