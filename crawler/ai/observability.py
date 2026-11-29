"""Métricas de observabilidade da camada de IA."""

from __future__ import annotations

import time

try:
    from prometheus_client import Counter, Histogram
except ImportError:  # pragma: no cover
    Counter = Histogram = None

if Counter is not None:
    AI_CALLS = Counter("rota_ai_calls_total", "Chamadas de IA", ["provider", "operation", "status"])
    AI_TOKENS = Counter("rota_ai_tokens_total", "Tokens de IA", ["provider", "direction"])
    AI_LATENCY = Histogram("rota_ai_latency_seconds", "Latência de IA", ["provider", "operation"])
    AI_RETRIEVAL = Counter("rota_ai_retrieval_total", "Recuperações RAG", ["mode", "status"])
else:  # pragma: no cover
    AI_CALLS = AI_TOKENS = AI_LATENCY = AI_RETRIEVAL = None


def observe_ai(provider: str, operation: str, status: str, started: float) -> None:
    if AI_CALLS is None:
        return
    AI_CALLS.labels(provider=provider, operation=operation, status=status).inc()
    AI_LATENCY.labels(provider=provider, operation=operation).observe(time.perf_counter() - started)


def observe_tokens(provider: str, input_tokens: int, output_tokens: int) -> None:
    if AI_TOKENS is None:
        return
    AI_TOKENS.labels(provider=provider, direction="input").inc(input_tokens)
    AI_TOKENS.labels(provider=provider, direction="output").inc(output_tokens)


def observe_retrieval(mode: str, status: str) -> None:
    if AI_RETRIEVAL is None:
        return
    AI_RETRIEVAL.labels(mode=mode, status=status).inc()
