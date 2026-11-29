"""Gera snapshots estáticos de transparência a partir dos artefatos publicáveis."""
from __future__ import annotations

import json
import shutil
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from crawler.quality.states import (  # noqa: E402
    FRESHNESS_AGING,
    FRESHNESS_FRESH,
    FRESHNESS_STALE,
    FRESHNESS_UNKNOWN,
    SOURCE_BLOCKED,
    SOURCE_HEALTHY,
    SOURCE_NO_NEWS,
    SOURCE_UNAVAILABLE,
    evidence_present,
    freshness_status,
    normalize_source_status,
    verification_status,
)

DOCS = ROOT / "docs"
DATA = DOCS / "data"
REGION = json.loads((ROOT / "config" / "regions" / "vale-do-ribeira.json").read_text(encoding="utf-8"))
REGION_NAMES = {name.lower() for name in REGION["municipios"]}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _iso(value: str | None) -> str | None:
    return value or None


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    fontes_doc = _load(DOCS / "fontes.json")
    fontes = fontes_doc.get("fontes", [])
    eventos = _load(DOCS / "eventos.json")
    regionais = [
        row for row in eventos
        if str(row.get("escopo") or "").lower() == "regional"
        or str(row.get("cidade") or "").lower() in REGION_NAMES
    ]
    source_status = Counter(normalize_source_status(row.get("status")) for row in fontes)
    verification = Counter(verification_status(row) for row in regionais)
    freshness = Counter(freshness_status(row.get("atualizado_em")) for row in regionais)
    generated_at = datetime.now(timezone.utc).isoformat()
    data_reference = max((row.get("atualizado_em") or "" for row in fontes + eventos), default=None)
    quality = {
        "mode": "static_snapshot",
        "source": "docs/fontes.json e docs/eventos.json",
        "scope": "regional",
        "generated_at": generated_at,
        "data_reference_at": _iso(data_reference),
        "metrics": {
            "institutions_total": len({row.get("instituicao") for row in regionais if row.get("instituicao")}),
            "institutions_public": None,
            "institutions_private": None,
            "campi": None,
            "municipios": len({str(row.get("cidade")).lower() for row in regionais if row.get("cidade") and str(row.get("cidade")).lower() in REGION_NAMES}),
            "cursos": None,
            "eventos": len(regionais),
            "vestibulares": None,
            "bolsas": None,
            "editais": None,
            "oportunidades_abertas": None,
            "fontes_cadastradas": len(fontes),
            "fontes_monitoradas": sum(1 for row in fontes if row.get("ultimo_sucesso")),
            "fontes_saudaveis": source_status[SOURCE_HEALTHY],
            "fontes_sem_novidades": source_status[SOURCE_NO_NEWS],
            "fontes_bloqueadas": source_status[SOURCE_BLOCKED],
            "fontes_indisponiveis": source_status[SOURCE_UNAVAILABLE],
            "registros": len(regionais),
            "registros_com_evidencias": sum(1 for row in regionais if evidence_present(row)),
            "registros_revisados": sum(1 for row in regionais if row.get("revisado_em")),
            "registros_validados_automaticamente": verification["automatically_validated"],
            "registros_pendentes": verification["pending_review"],
            "registros_desatualizados": freshness[FRESHNESS_STALE],
            "registros_conflitantes": verification["conflicting"],
            "duplicidades_detectadas": None,
            "ultima_coleta_bem_sucedida": max((row.get("ultimo_sucesso") or "" for row in fontes), default=None),
        },
        "verification": dict(verification),
        "source_status": dict(source_status),
        "freshness": {
            "distribution": {
                FRESHNESS_FRESH: freshness[FRESHNESS_FRESH],
                FRESHNESS_AGING: freshness[FRESHNESS_AGING],
                FRESHNESS_STALE: freshness[FRESHNESS_STALE],
                FRESHNESS_UNKNOWN: freshness[FRESHNESS_UNKNOWN],
            },
            "last_collection": max((row.get("ultimo_sucesso") or "" for row in fontes), default=None),
            "last_publication": max((row.get("atualizado_em") or "" for row in eventos), default=None),
            "last_verification": None,
        },
        "limitations": [
            "Snapshot estático dos artefatos legados; não é consulta ao PostgreSQL.",
            "Métricas sem fonte disponível retornam null.",
            "Provedores reais de Instagram e OCR não estão configurados.",
        ],
    }
    coverage = []
    for institution in sorted({row.get("instituicao") for row in regionais if row.get("instituicao")}):
        rows = [row for row in regionais if row.get("instituicao") == institution]
        coverage.append({
            "institution": institution,
            "city": rows[0].get("cidade"),
            "categories": {
                "cursos": None,
                "vestibulares": None,
                "editais": None,
                "eventos": len(rows),
                "bolsas": None,
                "pesquisa": None,
                "extensao": None,
                "noticias": None,
                "calendarios": None,
                "instagram": None,
            },
            "total": len(rows),
        })
    sources = []
    for row in fontes:
        sources.append({
            "id": row.get("nome"),
            "nome": row.get("nome"),
            "url": row.get("url"),
            "raw_status": row.get("status"),
            "source_status": normalize_source_status(row.get("status")),
            "ultimo_sucesso": row.get("ultimo_sucesso"),
            "ultima_falha": row.get("ultima_falha"),
            "erro": row.get("erro"),
        })
    updates = sorted(
        [
            {
                "id": row.get("id"),
                "title": row.get("titulo"),
                "updated_at": row.get("data_alterada_em") or row.get("atualizado_em"),
                "url": row.get("fonte_url"),
            }
            for row in eventos
        ],
        key=lambda item: item.get("updated_at") or "",
        reverse=True,
    )[:30]
    (DATA / "quality.json").write_text(json.dumps(quality, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "coverage.json").write_text(json.dumps({"scope": "regional", "institutions": coverage}, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "freshness.json").write_text(json.dumps(quality["freshness"], ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "sources.json").write_text(json.dumps({"data": sources, "total": len(sources)}, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "updates.json").write_text(json.dumps({"data": updates, "total": len(updates)}, ensure_ascii=False, indent=2), encoding="utf-8")
    transparency = DOCS / "transparency"
    transparency.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "website" / "transparency" / "index.html", transparency / "index.html")
    shutil.copyfile(ROOT / "website" / "index.html", DOCS / "index.html")
    shutil.copytree(ROOT / "website" / "assets", DOCS / "assets", dirs_exist_ok=True)
    print(DATA)


if __name__ == "__main__":
    main()