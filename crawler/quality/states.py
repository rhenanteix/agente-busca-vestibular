"""Estados determinísticos de qualidade e ciclo de vida."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

SOURCE_HEALTHY = "healthy"
SOURCE_NO_NEWS = "no_news"
SOURCE_BLOCKED = "blocked"
SOURCE_UNAVAILABLE = "unavailable"
SOURCE_ERROR = "error"
SOURCE_PARTIAL = "partial"
SOURCE_STALE = "stale"
SOURCE_UNKNOWN = "unknown"

SOURCE_STATUS_MAP = {
    "OK": SOURCE_HEALTHY,
    "SEM_NOVIDADES": SOURCE_NO_NEWS,
    "SEM NOVIDADES": SOURCE_NO_NEWS,
    "BLOQUEADO_POR_ROBOTS": SOURCE_BLOCKED,
    "TIMEOUT": SOURCE_UNAVAILABLE,
    "SSL_ERROR": SOURCE_UNAVAILABLE,
    "HTTP_ERROR": SOURCE_UNAVAILABLE,
    "FONTE_OPCIONAL_AUSENTE": SOURCE_UNAVAILABLE,
    "PARSE_ERROR": SOURCE_ERROR,
    "PDF_SEM_TEXTO": SOURCE_ERROR,
    "HTML NÃO RECONHECIDO": SOURCE_ERROR,
    "COLETA_PARCIAL": SOURCE_PARTIAL,
    "FONTE_DESATUALIZADA": SOURCE_STALE,
    "ERRO": SOURCE_ERROR,
}

VERIFICATION_HUMAN = "human_verified"
VERIFICATION_AUTO = "automatically_validated"
VERIFICATION_PENDING = "pending_review"
VERIFICATION_ESTIMATED = "estimated"
VERIFICATION_CONFLICTING = "conflicting"
VERIFICATION_UNVERIFIED = "unverified"

LIFECYCLE_UPCOMING = "upcoming"
LIFECYCLE_ONGOING = "ongoing"
LIFECYCLE_COMPLETED = "completed"
LIFECYCLE_CANCELLED = "cancelled"
LIFECYCLE_UNKNOWN = "unknown"

PUBLICATION_PUBLISHED = "published"
PUBLICATION_HIDDEN = "hidden"
PUBLICATION_CANCELLED = "cancelled"
PUBLICATION_DRAFT = "draft"

FRESHNESS_FRESH = "fresh"
FRESHNESS_AGING = "aging"
FRESHNESS_STALE = "stale"
FRESHNESS_UNKNOWN = "unknown"

CRITICAL_EVENT_FIELDS = {
    "inicio",
    "fim",
    "public_location",
    "online_url",
    "registration_url",
    "registration_start",
    "registration_end",
    "gratuito",
}


def normalize_source_status(raw: str | None) -> str:
    return SOURCE_STATUS_MAP.get(str(raw or "").strip().upper(), SOURCE_UNKNOWN)


def _as_date(value: Any) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def _as_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def evidence_present(record: dict[str, Any]) -> bool:
    evidence = record.get("evidencia")
    if isinstance(evidence, dict):
        has_url = bool(evidence.get("url") or evidence.get("source_url"))
        has_text = bool(evidence.get("trecho") or evidence.get("texto") or evidence.get("descricao"))
        if has_url and has_text:
            return True
    refs = record.get("source_references")
    if isinstance(refs, list):
        return any(
            isinstance(ref, dict) and (ref.get("url") or ref.get("source_url"))
            and (ref.get("trecho") or ref.get("texto") or ref.get("excerpt"))
            for ref in refs
        )
    return False


def missing_critical_evidence(record: dict[str, Any]) -> list[str]:
    evidence = record.get("evidencia") if isinstance(record.get("evidencia"), dict) else {}
    refs = record.get("source_references") if isinstance(record.get("source_references"), list) else []
    supported = set(evidence.keys())
    for ref in refs:
        if isinstance(ref, dict):
            supported.update(str(key) for key in ref.keys())
    return sorted(field for field in CRITICAL_EVENT_FIELDS if field in record and record[field] and field not in supported)


def verification_status(record: dict[str, Any]) -> str:
    confianca = str(record.get("confianca") or "").lower()
    if record.get("revisado_em") or confianca in {"conferido", "human_verified"}:
        return VERIFICATION_HUMAN
    if confianca == "previsao" or record.get("status") == "previsao":
        return VERIFICATION_ESTIMATED
    if confianca in {"conflitante", "conflicting"}:
        return VERIFICATION_CONFLICTING
    if not evidence_present(record) or missing_critical_evidence(record):
        return VERIFICATION_PENDING
    if confianca in {"automatico", "automatically_validated", ""}:
        return VERIFICATION_AUTO
    return VERIFICATION_UNVERIFIED


def lifecycle_status(record: dict[str, Any], today: date | None = None) -> str:
    today = today or date.today()
    status = str(record.get("status") or record.get("situacao") or "").lower()
    if record.get("cancelado") or status in {"cancelado", "cancelled", "cancelada"}:
        return LIFECYCLE_CANCELLED
    start = _as_date(record.get("inicio") or record.get("data_inicio") or record.get("inscricoes_inicio"))
    end = _as_date(record.get("fim") or record.get("data_fim") or record.get("inscricoes_fim"))
    if start and start > today:
        return LIFECYCLE_UPCOMING
    if start and end and start <= today <= end:
        return LIFECYCLE_ONGOING
    if end and end < today:
        return LIFECYCLE_COMPLETED
    if status in {"realizado", "completed", "encerrado"}:
        return LIFECYCLE_COMPLETED
    return LIFECYCLE_UNKNOWN


def publication_status(record: dict[str, Any]) -> str:
    raw = str(record.get("situacao_publicacao") or record.get("situacao") or "publicado").lower()
    if raw in {"cancelado", "cancelled", "cancelada"}:
        return PUBLICATION_CANCELLED
    if raw in {"oculto", "hidden", "privado"}:
        return PUBLICATION_HIDDEN
    if raw in {"rascunho", "draft", "previsto"}:
        return PUBLICATION_DRAFT
    return PUBLICATION_PUBLISHED


def freshness_status(value: Any, today: date | None = None) -> str:
    parsed = _as_datetime(value)
    if not parsed:
        return FRESHNESS_UNKNOWN
    today = today or datetime.now(timezone.utc).date()
    age = (today - parsed.date()).days
    if age < 0:
        return FRESHNESS_UNKNOWN
    if age <= 7:
        return FRESHNESS_FRESH
    if age <= 30:
        return FRESHNESS_AGING
    return FRESHNESS_STALE