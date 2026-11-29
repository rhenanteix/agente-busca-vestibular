"""Cache HTTP condicional com ETag, Last-Modified e hash de conteúdo."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import requests
from sqlalchemy.orm import Session

from .persistence.models import CacheEntry


@dataclass(slots=True)
class FetchResult:
    response: requests.Response | None
    not_modified: bool
    content_hash: str | None


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def content_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def get_entry(session: Session, url: str) -> CacheEntry | None:
    return session.get(CacheEntry, url)


def fetch(
    session: Session,
    url: str,
    fonte: dict | None = None,
    timeout: int = 30,
    max_bytes: int = 25_000_000,
    session_http: requests.Session | None = None,
) -> FetchResult:
    fonte = fonte or {}
    entry = get_entry(session, url)
    headers = {"User-Agent": fonte.get("user_agent", "AgendaValeRibeiraBot/2.0")}
    if entry:
        if entry.etag:
            headers["If-None-Match"] = entry.etag
        if entry.last_modified:
            headers["If-Modified-Since"] = entry.last_modified
    http = session_http or requests
    response = http.get(
        url,
        headers=headers,
        timeout=timeout,
        verify=fonte.get("verify_ssl", True),
        allow_redirects=True,
    )
    if response.status_code == 304:
        if entry:
            entry.atualizado_em = _agora()
            entry.expires_em = _agora() + timedelta(hours=float(fonte.get("cache_ttl_horas", 24)))
        session.flush()
        return FetchResult(response=response, not_modified=True, content_hash=entry.hash_conteudo if entry else None)

    response.raise_for_status()
    content = response.content
    if len(content) > max_bytes:
        raise ValueError("Resposta excede limite de bytes")
    digest = content_hash(content)
    old_hash = entry.hash_conteudo if entry else None
    etag = response.headers.get("ETag")
    last_modified = response.headers.get("Last-Modified")
    ttl = float(fonte.get("cache_ttl_horas", 24))
    if entry is None:
        entry = CacheEntry(url=url)
        session.add(entry)
    entry.etag = etag
    entry.last_modified = last_modified
    entry.hash_conteudo = digest
    entry.status_code = response.status_code
    entry.content_type = response.headers.get("Content-Type")
    entry.atualizado_em = _agora()
    entry.expires_em = _agora() + timedelta(hours=ttl)
    session.flush()
    unchanged = old_hash == digest and not etag and not last_modified
    return FetchResult(response=response, not_modified=unchanged, content_hash=digest)