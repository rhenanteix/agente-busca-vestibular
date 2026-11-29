"""Tratamento padronizado de erros (RFC 9457)."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from crawler.observability import get_logger, request_id_var

from .schemas import Problem

logger = get_logger(__name__)


def _problem(status: int, title: str, detail: str | None, request: Request, errors=None) -> JSONResponse:
    body = Problem(
        title=title,
        status=status,
        detail=detail,
        instance=str(request.url.path),
        request_id=request_id_var.get(),
        errors=errors,
    )
    return JSONResponse(
        status_code=status,
        content=body.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers={"X-Request-ID": request_id_var.get()},
    )


def install_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return _problem(
            422,
            "Erro de validação",
            "Parâmetros inválidos",
            request,
            [{"field": ".".join(str(p) for p in e.get("loc", [])), "message": e.get("msg", "")} for e in exc.errors()],
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException):
        return _problem(exc.status_code, str(exc.detail), None, request)

    @app.exception_handler(Exception)
    async def generic_handler(request: Request, exc: Exception):
        logger.exception("Erro não tratado: %s", type(exc).__name__)
        return _problem(500, "Erro interno", "Não foi possível processar a requisição", request)