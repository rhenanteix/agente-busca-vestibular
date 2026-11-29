"""Middlewares de segurança, rate limit e rastreamento."""
from __future__ import annotations

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from crawler.observability import new_request_id, observe_http

from .config import Settings
from .dependencies import get_settings

_hits: dict[str, deque[float]] = defaultdict(deque)


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or new_request_id()
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        observe_http(request.method, path, response.status_code, started)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, settings: Settings | None = None):
        super().__init__(app)
        self.settings = settings or get_settings()

    async def dispatch(self, request: Request, call_next):
        if not self.settings.rate_limit_enabled:
            return await call_next(request)
        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        bucket = _hits[client]
        while bucket and bucket[0] <= now - self.settings.rate_limit_window_seconds:
            bucket.popleft()
        if len(bucket) >= self.settings.rate_limit_requests:
            return JSONResponse(
                status_code=429,
                content={
                    "type": "about:blank",
                    "title": "Limite de requisições excedido",
                    "status": 429,
                    "request_id": getattr(request.state, "request_id", "-"),
                },
                media_type="application/problem+json",
                headers={"Retry-After": str(self.settings.rate_limit_window_seconds)},
            )
        bucket.append(now)
        return await call_next(request)