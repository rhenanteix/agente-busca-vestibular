"""Webhook com payload v1, retry/backoff, idempotência e registro de falhas."""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

WEBHOOK_TIMEOUT = 20
WEBHOOK_MAX_RETRIES = 2
RETRY_STATUS = {408, 429}


def _agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _cabecalho(token, idempotencia=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + token
    if idempotencia:
        h["Idempotency-Key"] = idempotencia
    return h


def _url_permitida(url: str) -> bool:
    if not url:
        return False
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    if parsed.username or parsed.password:
        return False
    local = parsed.hostname.lower() in ("localhost", "127.0.0.1", "::1")
    if parsed.scheme == "http" and not (local or os.getenv("ALLOW_HTTP_WEBHOOK") == "1"):
        print("Webhook HTTP bloqueado em produção (use HTTPS ou ALLOW_HTTP_WEBHOOK=1 local).")
        return False
    return True


def payload_estruturado(evento, items, gerado_em=None):
    if evento not in ("snapshot", "created", "updated", "cancelled", "removed"):
        raise ValueError("Operação de webhook inválida")
    return {
        "version": 1,
        "evento": evento,
        "gerado_em": gerado_em or _agora(),
        "items": items,
    }


def payload_alterado(antes, depois, autor="crawler", gerado_em=None):
    return {
        "version": 1,
        "evento": "updated",
        "gerado_em": gerado_em or _agora(),
        "antes": antes,
        "depois": depois,
        "autor": autor,
    }


def idempotencia(payload) -> str:
    dados = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(dados.encode("utf-8")).hexdigest()[:32]


def _registrar(con, key, url, payload, status, tentativas, erro, agora):
    if con is None:
        return
    try:
        con.execute(
            """INSERT INTO webhook_entregas(idempotencia_key,url,payload_hash,status,tentativas,erro,criado_em,atualizado_em)
            VALUES(?,?,?,?,?,?,?,?)
            ON CONFLICT(idempotencia_key) DO UPDATE SET status=excluded.status,
            tentativas=excluded.tentativas,erro=excluded.erro,atualizado_em=excluded.atualizado_em""",
            (
                key,
                url,
                hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest(),
                status,
                tentativas,
                (erro or "")[:250],
                agora,
                agora,
            ),
        )
        con.commit()
    except Exception as exc:
        print(f"Falha ao registrar entrega de webhook: {type(exc).__name__}")


def _espera(resp, tentativa):
    if resp is not None:
        valor = (resp.headers or {}).get("Retry-After")
        if valor:
            try:
                return max(0.0, min(float(valor), 60.0))
            except ValueError:
                pass
    return min(8.0, 0.75 * (2 ** (tentativa - 1))) + 0.15 * tentativa


def enviar_webhook(
    url,
    token,
    payload,
    timeout=WEBHOOK_TIMEOUT,
    max_retries=WEBHOOK_MAX_RETRIES,
    con=None,
    idempotencia_key=None,
):
    """Envia sem interromper o crawler. Retorna True somente em 2xx."""
    if not _url_permitida(url):
        if url:
            print("Webhook URL inválida (ignorado).")
        return False
    key = idempotencia_key or idempotencia(payload)
    h = _cabecalho(token, key)
    dados = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
    ultimo = None
    for tentativa in range(1, max_retries + 2):
        try:
            rr = requests.post(url, data=dados, headers=h, timeout=(10, timeout))
            if rr.ok:
                print(f"Webhook: HTTP {rr.status_code} (tentativa {tentativa})")
                _registrar(con, key, url, payload, "entregue", tentativa, None, _agora())
                return True
            if rr.status_code in RETRY_STATUS or rr.status_code >= 500:
                ultimo = RuntimeError(f"HTTP {rr.status_code}")
                print(f"Webhook: HTTP {rr.status_code} (tentativa {tentativa})")
                if tentativa < max_retries + 1:
                    time.sleep(_espera(rr, tentativa))
                    continue
            else:
                print(f"Webhook: erro permanente HTTP {rr.status_code}; não reenviado.")
                _registrar(con, key, url, payload, "erro_permanente", tentativa, f"HTTP {rr.status_code}", _agora())
                return False
        except Exception as exc:
            ultimo = exc
            print(f"Webhook falhou (tentativa {tentativa}): {type(exc).__name__}")
            if tentativa < max_retries + 1:
                time.sleep(_espera(None, tentativa))
    print("Webhook: reenvio esgotado; seguindo sem publicar.")
    _registrar(con, key, url, payload, "pendente", max_retries + 1, str(ultimo), _agora())
    return False


def enviar_webhook_snapshot(url, token, items, con=None):
    return enviar_webhook(url, token, payload_estruturado("snapshot", items), con=con)


def enviar_webhook_lista_antiga(url, token, items, con=None):
    if not _url_permitida(url):
        return False
    return enviar_webhook(url, token, items, con=con)


def reprocessar_pendentes(con, url, token, limite=20):
    """Reenvia entregas persistentes pendentes/erro transitório."""
    if con is None:
        return 0
    rows = con.execute(
        "SELECT idempotencia_key,url,payload_hash FROM webhook_entregas "
        "WHERE status IN ('pendente','erro_transitorio') AND url=? LIMIT ?",
        (url, limite),
    ).fetchall()
    return sum(1 for key, _u, _h in rows if enviar_webhook(url, token, {"reprocessar": key}, con=con, idempotencia_key=key))