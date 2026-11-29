"""Transporte HTTP centralizado.

Toda coleta externa passa por aqui para que limites de tamanho, redirects,
robots, rate limit, retry e proteção SSRF sejam aplicados de forma consistente.
"""
from __future__ import annotations

import ipaddress
import socket
import urllib.robotparser
import time
from collections import defaultdict
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests

from .common import DEFAULT_TIMEOUT, MAX_PDF_MB, UA

_robots: dict[tuple, object] = {}
_rate_ultimo: dict[str, float] = defaultdict(float)
MAX_REDIRECTS = 5
CONNECT_TIMEOUT = 10


class HttpPolicyError(RuntimeError):
    pass


def _ips_publicos(host: str, port: int) -> list[ipaddress._BaseAddress]:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise HttpPolicyError(f"Não foi possível resolver {host}") from exc
    ips = []
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            continue
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
            or not ip.is_global
        ):
            raise HttpPolicyError(f"Destino interno bloqueado: {host}")
        ips.append(ip)
    if not ips:
        raise HttpPolicyError(f"Destino sem IP público: {host}")
    return ips


def validar_destino(url: str, fonte: Optional[dict] = None) -> None:
    fonte = fonte or {}
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HttpPolicyError("URL HTTP(S) válida é obrigatória")
    if parsed.username or parsed.password:
        raise HttpPolicyError("URL com credenciais não é permitida")
    host = parsed.hostname.lower()
    if host in ("localhost", "localhost.localdomain") or host.endswith((".local", ".internal", ".localhost")):
        raise HttpPolicyError(f"Destino interno bloqueado: {host}")
    if not fonte.get("ignorar_robots") and not fonte.get("ignora_robots"):
        _ips_publicos(host, parsed.port or (443 if parsed.scheme == "https" else 80))
    if fonte.get("exigir_https") and parsed.scheme != "https":
        raise HttpPolicyError("HTTPS exigido pela fonte")


def _rate_limit(url: str, fonte: dict) -> None:
    intervalo = float(fonte.get("delay", 0) or 0)
    if intervalo <= 0:
        return
    host = urlparse(url).netloc.lower()
    decorrido = time.monotonic() - _rate_ultimo[host]
    if decorrido < intervalo:
        time.sleep(intervalo - decorrido)
    _rate_ultimo[host] = time.monotonic()


def _ler_limitado(resp, limite: int) -> bytes:
    if limite <= 0:
        raise HttpPolicyError("Limite de download inválido")
    partes = []
    total = 0
    for chunk in resp.iter_content(chunk_size=65536):
        if not chunk:
            continue
        total += len(chunk)
        if total > limite:
            raise HttpPolicyError("Download excede limite permitido")
        partes.append(chunk)
    return b"".join(partes)


def _retry_after(resp, tentativa: int) -> float:
    valor = (resp.headers or {}).get("Retry-After") if resp is not None else None
    if valor:
        try:
            return max(0.0, min(float(valor), 60.0))
        except ValueError:
            pass
    return min(8.0, 0.75 * (2 ** (tentativa - 1))) + (0.15 * tentativa)


def baixar(
    url: str,
    verify: bool = True,
    tentativas: int = 3,
    user_agent: str = UA,
    fonte: Optional[dict] = None,
    max_bytes: Optional[int] = None,
    timeout: int = DEFAULT_TIMEOUT,
    allowed_content_types: Optional[tuple[str, ...]] = None,
) -> requests.Response:
    """Baixa uma URL com streaming, limite, redirects validados e retry.

    Não segue redirects automaticamente: cada destino é revalidado contra a
    política SSRF. Erros permanentes 4xx não são reenviados.
    """
    fonte = fonte or {}
    atual = url
    ultimo: Optional[Exception] = None
    limite = max_bytes if max_bytes is not None else MAX_PDF_MB * 1_000_000
    for tentativa in range(1, tentativas + 1):
        try:
            _rate_limit(atual, fonte)
            validar_destino(atual, fonte)
            resp = requests.get(
                atual,
                headers={"User-Agent": user_agent, "Accept-Language": "pt-BR,pt;q=0.9"},
                timeout=(CONNECT_TIMEOUT, timeout),
                verify=verify,
                stream=True,
                allow_redirects=False,
            )
            if resp.status_code in (301, 302, 303, 307, 308):
                destino = resp.headers.get("Location")
                resp.close()
                if not destino:
                    raise HttpPolicyError("Redirect sem Location")
                if tentativa >= tentativas:
                    raise HttpPolicyError("Limite de redirects excedido")
                atual = urljoin(atual, destino)
                continue
            if resp.status_code in (408, 429) or resp.status_code >= 500:
                ultimo = HttpPolicyError(f"HTTP {resp.status_code}")
                espera = _retry_after(resp, tentativa)
                resp.close()
                if tentativa < tentativas:
                    time.sleep(espera)
                    continue
                raise ultimo
            if resp.status_code >= 400:
                resp.close()
                raise HttpPolicyError(f"HTTP {resp.status_code}")
            ctype = (resp.headers or {}).get("Content-Type", "").lower()
            if allowed_content_types and ctype and not any(x in ctype for x in allowed_content_types):
                resp.close()
                raise HttpPolicyError(f"Content-Type não permitido: {ctype.split(';')[0]}")
            conteudo = _ler_limitado(resp, limite)
            resp._content = conteudo
            resp._content_consumed = True
            resp.close()
            return resp
        except (requests.exceptions.RequestException, HttpPolicyError) as exc:
            ultimo = exc
            if tentativa >= tentativas:
                break
            time.sleep(min(8.0, 0.75 * (2 ** (tentativa - 1))) + (0.15 * tentativa))
    if ultimo:
        raise ultimo
    raise HttpPolicyError("Falha HTTP sem detalhe")


def pode_acessar(url: str, fonte: Optional[dict] = None) -> bool:
    fonte = fonte or {}
    agent = fonte.get("user_agent", UA)
    parsed = urlparse(url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    key = (root, agent, bool(fonte.get("verify_ssl", True)))
    if key not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(
                root + "/robots.txt",
                headers={"User-Agent": agent},
                timeout=(CONNECT_TIMEOUT, 10),
                verify=fonte.get("verify_ssl", True),
            )
            if r.status_code in (401, 403):
                rp.parse(["User-agent: *", "Disallow: /"])
            elif r.status_code == 404:
                rp.parse([])
            else:
                r.raise_for_status()
                rp.parse(r.text.splitlines())
        except Exception:
            raise
        _robots[key] = rp
    rp = _robots[key]
    delay = rp.crawl_delay(agent)
    if delay:
        time.sleep(delay)
    return rp.can_fetch(agent, url)


def host(u: str) -> str:
    return urlparse(u).netloc.lower().removeprefix("www.")