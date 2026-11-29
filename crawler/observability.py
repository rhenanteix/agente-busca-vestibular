"""Logging estruturado e métricas operacionais."""
from __future__ import annotations

import json
import logging
import os
import sys
import time
import uuid
from contextvars import ContextVar

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
job_id_var: ContextVar[str] = ContextVar("job_id", default="-")

try:
    from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
except ImportError:  # pragma: no cover - dependência opcional em runtime mínimo
    CONTENT_TYPE_LATEST = "text/plain"
    Counter = Histogram = None
    generate_latest = None


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)),
            "level": record.levelname,
            "service": os.getenv("OTEL_SERVICE_NAME", "rota-ai"),
            "environment": os.getenv("APP_ENV", "development"),
            "request_id": request_id_var.get(),
            "job_id": job_id_var.get(),
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["error"] = str(record.exc_info[1])
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str | None = None) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel((level or os.getenv("LOG_LEVEL", "INFO")).upper())


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def new_request_id() -> str:
    value = uuid.uuid4().hex
    request_id_var.set(value)
    return value


def set_job_id(job_id: str) -> None:
    job_id_var.set(job_id)


if Counter is not None:
    HTTP_REQUESTS = Counter("rota_http_requests_total", "Total de requisições HTTP", ["method", "path", "status"])
    HTTP_LATENCY = Histogram("rota_http_latency_seconds", "Latência HTTP", ["method", "path"])
    COLLECTIONS = Counter("rota_collections_total", "Total de coletas", ["status"])
    JOBS = Counter("rota_jobs_total", "Total de jobs", ["status"])
    CACHE = Counter("rota_cache_total", "Resultados de cache", ["result"])
else:  # pragma: no cover
    HTTP_REQUESTS = HTTP_LATENCY = COLLECTIONS = JOBS = CACHE = None


def observe_http(method: str, path: str, status: int, started: float) -> None:
    if HTTP_REQUESTS is None:
        return
    HTTP_REQUESTS.labels(method=method, path=path, status=str(status)).inc()
    HTTP_LATENCY.labels(method=method, path=path).observe(time.perf_counter() - started)


def metrics_payload() -> tuple[bytes, str]:
    if generate_latest is None:
        return b"# metrics unavailable\n", "text/plain"
    return generate_latest(), CONTENT_TYPE_LATEST