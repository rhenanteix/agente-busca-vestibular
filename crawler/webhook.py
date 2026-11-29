"""Webhook com payload estruturado versionado (v1) e compatibilidade com o formato antigo."""
import json
import os
import time
from urllib.parse import urlparse

import requests

WEBHOOK_TIMEOUT = 20
WEBHOOK_MAX_RETRIES = 2  # tentativas totais = 1 inicial + 2 retries


def _cabecalho(token):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + token
    return h


def payload_estruturado(evento, items, gerado_em=None):
    """Monta payload versionado v1.

    evento: 'snapshot' | 'created' | 'updated' | 'cancelled' | 'removed'
    items: lista de dicionários de evento (estrutura do export)
    """
    if gerado_em is None:
        from datetime import datetime as _dt
        gerado_em = _dt.now().isoformat(timespec="seconds")
    return {
        "version": 1,
        "evento": evento,
        "gerado_em": gerado_em,
        "items": items,
    }


def payload_alterado(antes, depois, autor="crawler", gerado_em=None):
    """Payload separado para alteração de evento (antes/depois)."""
    from datetime import datetime as _dt
    return {
        "version": 1,
        "evento": "updated",
        "gerado_em": gerado_em or _dt.now().isoformat(timespec="seconds"),
        "antes": antes,
        "depois": depois,
        "autor": autor,
    }


def enviar_webhook(url, token, payload, timeout=WEBHOOK_TIMEOUT, max_retries=WEBHOOK_MAX_RETRIES):
    """Envia payload para o webhook com timeout, retry limitado e tratamento de erro.

    Nunca lança exceção que interrompa o crawler; apenas imprime o resultado.
    Protege contra reenvio total: se max_retries esgotar, avisa e segue.
    Não loga token nem segredos.
    """
    if not url:
        return False
    if urlparse(url).scheme not in ("http", "https"):
        print("Webhook URL inválida (ignorado):", url[:40])
        return False
    h = _cabecalho(token)
    dados = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    ultimo = None
    for tentativa in range(1, max_retries + 2):
        try:
            rr = requests.post(url, data=dados, headers=h, timeout=timeout)
            print(f"Webhook: HTTP {rr.status_code} (tentativa {tentativa})")
            return rr.ok
        except Exception as e:  # noqa
            ultimo = e
            print(f"Webhook falhou (tentativa {tentativa}): {type(e).__name__}")
            if tentativa < max_retries + 1:
                time.sleep(1.5 * tentativa)
    print("Webhook: reenvio esgotado após", max_retries + 1, "tentativas; seguindo sem publicar.")
    return False


def enviar_webhook_snapshot(url, token, items):
    """Compatibilidade: envia snapshot usando payload estruturado v1,
    mas mantém a lista como items (formato antigo preservado dentro do snapshot)."""
    return enviar_webhook(url, token, payload_estruturado("snapshot", items))


def enviar_webhook_lista_antiga(url, token, items):
    """Formato antigo: POST direto da lista JSON (sem envelopamento v1)."""
    if not url:
        return False
    if urlparse(url).scheme not in ("http", "https"):
        print("Webhook URL inválida (ignorado):", url[:40])
        return False
    h = _cabecalho(token)
    dados = json.dumps(items, ensure_ascii=False).encode("utf-8")
    ultimo = None
    for tentativa in range(1, WEBHOOK_MAX_RETRIES + 2):
        try:
            rr = requests.post(url, data=dados, headers=h, timeout=WEBHOOK_TIMEOUT)
            print(f"Webhook (antigo): HTTP {rr.status_code} (tentativa {tentativa})")
            return rr.ok
        except Exception as e:  # noqa
            ultimo = e
            if tentativa < WEBHOOK_MAX_RETRIES + 1:
                time.sleep(1.5 * tentativa)
    print("Webhook (antigo): reenvio esgotado; seguindo sem publicar.")
    return False
