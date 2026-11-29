"""Controle de custos e orçamento de IA."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..persistence.models import AIUsage

PRICES: dict[str, float] = {}


def estimate_cost(provider: str, model: str, input_tokens: int, output_tokens: int) -> float:
    key = f"{provider}:{model}"
    price = PRICES.get(key, 0.0)
    return round((input_tokens + output_tokens) * price, 6)


def record_usage(
    session: Session,
    *,
    provider: str,
    model: str,
    operacao: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    embeddings: int = 0,
    document_id: str | None = None,
    job_id: str | None = None,
    session_id: str | None = None,
    cache_hit: bool = False,
) -> AIUsage:
    row = AIUsage(
        provider=provider,
        model=model,
        operacao=operacao,
        document_id=document_id,
        job_id=job_id,
        session_id=session_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        embeddings=embeddings,
        requisicoes=1,
        custo_estimado=estimate_cost(provider, model, input_tokens, output_tokens),
        cache_hit=int(cache_hit),
        criado_em=datetime.now(timezone.utc),
    )
    session.add(row)
    session.flush()
    return row


def budget_exceeded(session: Session, daily_limit: float, monthly_limit: float) -> bool:
    now = datetime.now(timezone.utc)
    today = (
        session.scalar(
            select(func.coalesce(func.sum(AIUsage.custo_estimado), 0.0)).where(
                AIUsage.criado_em >= now - timedelta(days=1)
            )
        )
        or 0.0
    )
    month = (
        session.scalar(
            select(func.coalesce(func.sum(AIUsage.custo_estimado), 0.0)).where(
                AIUsage.criado_em >= now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            )
        )
        or 0.0
    )
    return (daily_limit > 0 and today >= daily_limit) or (
        monthly_limit > 0 and month >= monthly_limit
    )


def usage_summary(session: Session) -> dict:
    total = session.scalar(select(func.coalesce(func.sum(AIUsage.custo_estimado), 0.0))) or 0.0
    requests = session.scalar(select(func.count(AIUsage.id))) or 0
    tokens = (
        session.scalar(
            select(func.coalesce(func.sum(AIUsage.input_tokens + AIUsage.output_tokens), 0))
        )
        or 0
    )
    return {"requests": int(requests), "tokens": int(tokens), "estimated_cost_usd": float(total)}
