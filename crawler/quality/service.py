"""Serviços determinísticos de qualidade e transparência dos dados."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..intelligence.deduplication import normalize_title
from ..persistence.models import (
    Bolsa,
    Calendario,
    Campus,
    Course,
    Documento,
    Evento,
    Fonte,
    Institution,
    Noticia,
    Oportunidade,
    ProcessoSeletivo,
    SocialProfile,
)
from ..regional.scope import load_region
from .states import (
    FRESHNESS_AGING,
    FRESHNESS_FRESH,
    FRESHNESS_STALE,
    FRESHNESS_UNKNOWN,
    SOURCE_BLOCKED,
    SOURCE_HEALTHY,
    SOURCE_NO_NEWS,
    SOURCE_UNAVAILABLE,
    VERIFICATION_AUTO,
    VERIFICATION_HUMAN,
    VERIFICATION_PENDING,
    evidence_present,
    freshness_status,
    lifecycle_status,
    normalize_source_status,
    publication_status,
    verification_status,
)

METRIC_DEFINITIONS = {
    "institutions_total": {"denominator": None, "period": "snapshot", "criteria": "Instituições regionais cadastradas."},
    "institutions_public": {"denominator": "institutions_total", "period": "snapshot", "criteria": "Natureza pública."},
    "institutions_private": {"denominator": "institutions_total", "period": "snapshot", "criteria": "Natureza privada."},
    "campi": {"denominator": "institutions_total", "period": "snapshot", "criteria": "Campi cadastrados."},
    "municipios": {"denominator": 23, "period": "snapshot", "criteria": "Municípios distintos com instituição regional."},
    "cursos": {"denominator": "institutions_total", "period": "snapshot", "criteria": "Cursos cadastrados."},
    "eventos": {"denominator": None, "period": "snapshot", "criteria": "Eventos regionais publicados."},
    "vestibulares": {"denominator": None, "period": "snapshot", "criteria": "Processos seletivos regionais."},
    "bolsas": {"denominator": None, "period": "snapshot", "criteria": "Bolsas regionais."},
    "editais": {"denominator": None, "period": "snapshot", "criteria": "Documentos regionais."},
    "oportunidades_abertas": {"denominator": "oportunidades", "period": "today", "criteria": "Inscrições fim >= hoje e publicação ativa."},
    "fontes_cadastradas": {"denominator": None, "period": "snapshot", "criteria": "Fontes cadastradas."},
    "fontes_monitoradas": {"denominator": "fontes_cadastradas", "period": "snapshot", "criteria": "Fontes com ultima_execucao."},
    "fontes_saudaveis": {"denominator": "fontes_cadastradas", "period": "snapshot", "criteria": "Status normalizado healthy."},
    "fontes_sem_novidades": {"denominator": "fontes_cadastradas", "period": "snapshot", "criteria": "Status normalizado no_news; ausência de novidade não é falha."},
    "fontes_bloqueadas": {"denominator": "fontes_cadastradas", "period": "snapshot", "criteria": "Bloqueio por robots.txt."},
    "fontes_indisponiveis": {"denominator": "fontes_cadastradas", "period": "snapshot", "criteria": "Timeout, HTTP, SSL ou ausência opcional."},
    "registros_com_evidencias": {"denominator": "registros", "period": "snapshot", "criteria": "Eventos e oportunidades com evidência e trecho."},
    "registros_revisados": {"denominator": "registros", "period": "snapshot", "criteria": "revisado_em ou confiança conferida."},
    "registros_validados_automaticamente": {"denominator": "registros", "period": "snapshot", "criteria": "verification_status automatically_validated."},
    "registros_pendentes": {"denominator": "registros", "period": "snapshot", "criteria": "verification_status pending_review."},
    "registros_desatualizados": {"denominator": "registros", "period": "30d", "criteria": "atualizado_em mais antigo que 30 dias."},
    "registros_conflitantes": {"denominator": "registros", "period": "snapshot", "criteria": "verification_status conflicting."},
    "duplicidades_detectadas": {"denominator": "registros", "period": "snapshot", "criteria": "Grupos com mesmo título normalizado e data."},
    "ultima_coleta_bem_sucedida": {"denominator": None, "period": "snapshot", "criteria": "Máximo ultima_execucao_sucesso das fontes."},
}


def _iso(value: Any) -> str | None:
    return value.isoformat() if isinstance(value, datetime) else (str(value) if value else None)


def _row(row: Any) -> dict[str, Any]:
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


def _in_region(row: Any, region_names: set[str]) -> bool:
    city = str(getattr(row, "municipio", None) or getattr(row, "cidade", None) or "").strip()
    return city.lower() in region_names


class SourceHealthService:
    @staticmethod
    def normalize(raw: str | None) -> str:
        return normalize_source_status(raw)

    @staticmethod
    def rows(session: Session) -> list[dict[str, Any]]:
        rows = session.scalars(select(Fonte).order_by(Fonte.nome)).all()
        out = []
        for row in rows:
            item = _row(row)
            item["source_status"] = normalize_source_status(row.status)
            item["raw_status"] = row.status
            out.append(item)
        return out


class FreshnessEvaluator:
    @staticmethod
    def evaluate(value: Any) -> str:
        return freshness_status(value)

    @staticmethod
    def rows(session: Session) -> dict[str, Any]:
        events = session.scalars(select(Evento)).all()
        opportunities = session.scalars(select(Oportunidade)).all()
        records = [_row(row) for row in [*events, *opportunities]]
        distribution = {FRESHNESS_FRESH: 0, FRESHNESS_AGING: 0, FRESHNESS_STALE: 0, FRESHNESS_UNKNOWN: 0}
        for record in records:
            distribution[freshness_status(record.get("atualizado_em"))] += 1
        last_collection = session.scalar(select(func.max(Fonte.ultima_execucao_sucesso)))
        last_publication = session.scalar(select(func.max(Evento.atualizado_em)))
        last_verification = session.scalar(select(func.max(Evento.ultima_verificacao)))
        return {
            "distribution": distribution,
            "last_collection": _iso(last_collection),
            "last_publication": _iso(last_publication),
            "last_verification": _iso(last_verification),
            "criteria": "fresh <= 7 dias; aging <= 30 dias; stale > 30 dias; unknown sem data válida.",
        }


class CoverageService:
    CATEGORIES = [
        "cursos",
        "vestibulares",
        "editais",
        "eventos",
        "bolsas",
        "pesquisa",
        "extensao",
        "noticias",
        "calendarios",
        "instagram",
    ]

    @staticmethod
    def matrix(session: Session, *, regional_only: bool = True) -> list[dict[str, Any]]:
        region_names = {name.lower() for name in load_region().municipios}
        institutions = session.scalars(select(Institution).order_by(Institution.nome_oficial)).all()
        rows = []
        for institution in institutions:
            city = str(institution.cidade or "").lower()
            if regional_only and city not in region_names and institution.abrangencia != "regional":
                continue
            counts = {category: 0 for category in CoverageService.CATEGORIES}
            counts["cursos"] = int(session.scalar(select(func.count()).select_from(Course).where(Course.instituicao_id == institution.id)) or 0)
            counts["vestibulares"] = int(session.scalar(select(func.count()).select_from(ProcessoSeletivo).where(ProcessoSeletivo.instituicao_id == institution.id)) or 0)
            counts["editais"] = int(session.scalar(select(func.count()).select_from(Documento).where(Documento.instituicao_id == institution.id)) or 0)
            counts["eventos"] = int(session.scalar(select(func.count()).select_from(Evento).where(Evento.instituicao_id == institution.id)) or 0)
            counts["bolsas"] = int(session.scalar(select(func.count()).select_from(Bolsa).where(Bolsa.instituicao_id == institution.id)) or 0)
            counts["pesquisa"] = int(session.scalar(select(func.count()).select_from(Oportunidade).where(Oportunidade.instituicao_id == institution.id, Oportunidade.tipo == "iniciacao_cientifica")) or 0)
            counts["extensao"] = int(session.scalar(select(func.count()).select_from(Oportunidade).where(Oportunidade.instituicao_id == institution.id, Oportunidade.tipo == "extensao")) or 0)
            counts["noticias"] = int(session.scalar(select(func.count()).select_from(Noticia).where(Noticia.instituicao_id == institution.id)) or 0)
            counts["calendarios"] = int(session.scalar(select(func.count()).select_from(Calendario).where(Calendario.instituicao_id == institution.id)) or 0)
            counts["instagram"] = int(session.scalar(select(func.count()).select_from(SocialProfile).where(SocialProfile.instituicao_id == institution.id, SocialProfile.platform == "instagram")) or 0)
            rows.append({
                "institution_id": institution.id,
                "institution": institution.nome_oficial,
                "city": institution.cidade,
                "natureza": institution.natureza,
                "site_oficial": institution.site_oficial,
                "categories": counts,
                "total": sum(counts.values()),
            })
        return rows


class ProvenanceValidator:
    @staticmethod
    def event(session: Session, evento_id: str) -> dict[str, Any] | None:
        row = session.get(Evento, evento_id)
        if not row:
            return None
        data = _row(row)
        evidence = data.get("evidencia") or {}
        refs = data.get("source_references") or []
        return {
            "event_id": row.id,
            "source_id": row.fonte_id,
            "institution_id": row.instituicao_id,
            "source_url": (evidence or {}).get("url") if isinstance(evidence, dict) else None,
            "source_type": row.fonte.tipo_coletor if row.fonte else None,
            "published_at": _iso(row.atualizado_em),
            "collected_at": _iso(row.atualizado_em),
            "last_verified_at": _iso(row.ultima_verificacao),
            "content_hash": (evidence or {}).get("sha256") if isinstance(evidence, dict) else None,
            "version": 1,
            "excerpt": (evidence or {}).get("trecho") if isinstance(evidence, dict) else None,
            "page": (evidence or {}).get("pagina") if isinstance(evidence, dict) else None,
            "extraction_method": (evidence or {}).get("metodo") if isinstance(evidence, dict) else None,
            "source_references": refs,
            "verification_status": verification_status(data),
            "lifecycle_status": lifecycle_status(data),
            "publication_status": publication_status(data),
        }

    @staticmethod
    def history(session: Session, evento_id: str) -> list[dict[str, Any]]:
        from ..persistence.models import Historico

        rows = session.scalars(
            select(Historico).where(Historico.evento_id == evento_id).order_by(Historico.criado_em.desc())
        ).all()
        return [
            {
                "id": row.id,
                "action": row.acao,
                "before": row.antes,
                "after": row.depois,
                "created_at": _iso(row.criado_em),
                "author": row.autor,
            }
            for row in rows
        ]


class DataQualityService:
    def __init__(self, session: Session):
        self.session = session

    def _duplicates(self, rows: list[dict[str, Any]]) -> int:
        groups: dict[tuple[str, str], int] = {}
        for row in rows:
            key = (normalize_title(row.get("titulo")), str(row.get("inicio") or row.get("inscricoes_fim") or ""))
            groups[key] = groups.get(key, 0) + 1
        return sum(1 for count in groups.values() if count > 1)

    def report(self, *, regional_only: bool = True) -> dict[str, Any]:
        region_names = {name.lower() for name in load_region().municipios}
        institutions = self.session.scalars(select(Institution).order_by(Institution.nome_oficial)).all()
        if regional_only:
            institutions = [row for row in institutions if str(row.cidade or "").lower() in region_names or row.abrangencia == "regional"]
        institution_ids = {row.id for row in institutions}
        events = [row for row in self.session.scalars(select(Evento)).all() if not regional_only or _in_region(row, region_names)]
        opportunities = [row for row in self.session.scalars(select(Oportunidade)).all() if not regional_only or _in_region(row, region_names)]
        processes = [row for row in self.session.scalars(select(ProcessoSeletivo)).all() if not regional_only or _in_region(row, region_names)]
        courses = [row for row in self.session.scalars(select(Course)).all() if not regional_only or row.instituicao_id in institution_ids]
        bolsas = [row for row in self.session.scalars(select(Bolsa)).all() if not regional_only or row.instituicao_id in institution_ids]
        documentos = [row for row in self.session.scalars(select(Documento)).all() if not regional_only or row.instituicao_id in institution_ids]
        campi = [row for row in self.session.scalars(select(Campus)).all() if not regional_only or row.instituicao_id in institution_ids]
        sources = SourceHealthService.rows(self.session)
        source_counts = {key: 0 for key in [SOURCE_HEALTHY, SOURCE_NO_NEWS, SOURCE_BLOCKED, SOURCE_UNAVAILABLE, "error", "partial", "stale", "unknown"]}
        for source in sources:
            source_counts[source["source_status"]] = source_counts.get(source["source_status"], 0) + 1
        records = [_row(row) for row in [*events, *opportunities]]
        today = date.today().isoformat()
        open_opportunities = [row for row in opportunities if (row.inscricoes_fim or "") >= today and row.situacao in {"publicado", "ativo", "aberto"}]
        verification = {key: 0 for key in [VERIFICATION_HUMAN, VERIFICATION_AUTO, VERIFICATION_PENDING, "estimated", "conflicting", "unverified"]}
        for record in records:
            verification[verification_status(record)] = verification.get(verification_status(record), 0) + 1
        stale = sum(1 for record in records if freshness_status(record.get("atualizado_em")) == FRESHNESS_STALE)
        with_evidence = sum(1 for record in records if evidence_present(record))
        reviewed = sum(1 for record in records if record.get("revisado_em") or record.get("confianca") == "conferido")
        last_collection = self.session.scalar(select(func.max(Fonte.ultima_execucao_sucesso)))
        metrics = {
            "institutions_total": len(institutions),
            "institutions_public": sum(1 for row in institutions if row.natureza == "publica"),
            "institutions_private": sum(1 for row in institutions if row.natureza == "privada"),
            "campi": len(campi),
            "municipios": len({str(row.cidade).lower() for row in institutions if row.cidade}),
            "cursos": len(courses),
            "eventos": len(events),
            "vestibulares": len(processes),
            "bolsas": len(bolsas),
            "editais": len(documentos),
            "oportunidades": len(opportunities),
            "oportunidades_abertas": len(open_opportunities),
            "fontes_cadastradas": len(sources),
            "fontes_monitoradas": sum(1 for row in sources if row.get("ultima_execucao")),
            "fontes_saudaveis": source_counts[SOURCE_HEALTHY],
            "fontes_sem_novidades": source_counts[SOURCE_NO_NEWS],
            "fontes_bloqueadas": source_counts[SOURCE_BLOCKED],
            "fontes_indisponiveis": source_counts[SOURCE_UNAVAILABLE],
            "registros": len(records),
            "registros_com_evidencias": with_evidence,
            "registros_revisados": reviewed,
            "registros_validados_automaticamente": verification[VERIFICATION_AUTO],
            "registros_pendentes": verification[VERIFICATION_PENDING],
            "registros_desatualizados": stale,
            "registros_conflitantes": verification["conflicting"],
            "duplicidades_detectadas": self._duplicates(records),
            "ultima_coleta_bem_sucedida": _iso(last_collection),
        }
        return {
            "scope": "regional" if regional_only else "all",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "metrics": metrics,
            "metric_definitions": METRIC_DEFINITIONS,
            "verification": verification,
            "source_status": source_counts,
            "freshness": FreshnessEvaluator.rows(self.session),
            "coverage": CoverageService.matrix(self.session, regional_only=regional_only),
            "limitations": [
                "Indicadores calculados sobre o banco atual; ausência de dados retorna zero ou null.",
                "Mocks e provedores não configurados não são contados como integração real.",
                "Confiança declarada por LLM não é probabilidade de acerto.",
            ],
        }

    def summary(self, *, regional_only: bool = True) -> dict[str, Any]:
        report = self.report(regional_only=regional_only)
        return {
            "scope": report["scope"],
            "generated_at": report["generated_at"],
            "metrics": report["metrics"],
            "verification": report["verification"],
            "source_status": report["source_status"],
            "freshness": report["freshness"],
            "limitations": report["limitations"],
        }


class QualityReportGenerator:
    @staticmethod
    def generate(session: Session, *, regional_only: bool = True) -> dict[str, Any]:
        return DataQualityService(session).report(regional_only=regional_only)

    @staticmethod
    def checksum(report: dict[str, Any]) -> str:
        payload = json.dumps(report, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()