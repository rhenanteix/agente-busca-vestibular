"""Expansão e validação de fontes.

A validação é conservadora: falhas de configuração são erros do chamador e
devem terminar com código de saída diferente de zero. Indisponibilidade de
sites é representada por exceções de rede durante a coleta, não por uma
configuração inválida.
"""
from __future__ import annotations

import hashlib
import math
import re
from string import Formatter
from typing import Any
from urllib.parse import urlparse

from .common import quote_plus

ESCOPOS = {"regional", "nacional", "estadual"}
CATEGORIAS = {"educacao", "faculdade", "local"}
CONFIANCAS = {"automatico", "previsao"}
TIPOS_FONTE = {"html", "rss", "pdf", "json", "api"}


class ConfigError(ValueError):
    """Erro de configuração com mensagem pronta para o usuário."""


def gnews(nome, escopo, categoria, consulta, filtro=None):
    q = quote_plus(consulta + " when:90d")
    return {
        "nome": nome,
        "escopo": escopo,
        "categoria": categoria,
        "tipo": "rss",
        "filtro": filtro,
        "ignorar_robots": False,
        "url": f"https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419",
    }


def _numero_nao_negativo(fonte: dict, chave: str, nome: str) -> None:
    if chave not in fonte:
        return
    valor = fonte[chave]
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor) or valor < 0:
        raise ConfigError(f"Valor inválido em {chave!r} da fonte {nome!r}")


def _validar_url(url: str, nome: str, exigir_https: bool = False) -> None:
    try:
        parsed = urlparse(url)
    except Exception as exc:
        raise ConfigError(f"URL inválida em {nome!r}: {exc}") from exc
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ConfigError(f"URL inválida em {nome!r}: use http(s) e um domínio válido")
    if parsed.username or parsed.password:
        raise ConfigError(f"URL com credenciais embutidas não é permitida em {nome!r}")
    if exigir_https and parsed.scheme != "https":
        raise ConfigError(f"HTTPS exigido em {nome!r}")


def _validar_regex(fonte: dict, chave: str, nome: str) -> None:
    valor = fonte.get(chave)
    if valor:
        try:
            re.compile(valor)
        except re.error as exc:
            raise ConfigError(f"Regex inválido em {chave!r} da fonte {nome!r}: {exc}") from exc


def validar_config(cfg: dict) -> dict:
    """Valida o formato legado e as fontes expandidas.

    Mantém ``fonte_id`` estável e preenche o campo quando ausente. Não acessa
    rede, não abre banco e não envia notificações.
    """
    if not isinstance(cfg, dict):
        raise ConfigError("fontes.json deve conter um objeto JSON")
    fontes = cfg.get("fontes")
    if not isinstance(fontes, list):
        raise ConfigError("fontes deve ser uma lista")
    if not fontes:
        raise ConfigError("fontes.json não contém fontes")

    municipios = cfg.get("municipios", [])
    if not isinstance(municipios, list) or any(not isinstance(m, str) or not m.strip() for m in municipios):
        raise ConfigError("municipios deve ser uma lista de nomes não vazios")

    seen_urls: set[str] = set()
    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    for indice, fonte in enumerate(fontes):
        if not isinstance(fonte, dict):
            raise ConfigError(f"Fonte #{indice + 1} deve ser um objeto")
        nome = fonte.get("nome")
        if not isinstance(nome, str) or not nome.strip():
            raise ConfigError(f"Fonte #{indice + 1}: nome é obrigatório")
        if nome in seen_names:
            raise ConfigError(f"Nome de fonte duplicado: {nome!r}")
        seen_names.add(nome)
        if fonte.get("escopo") not in ESCOPOS:
            raise ConfigError(f"Escopo inválido em {nome!r}: use regional, nacional ou estadual")
        if fonte.get("categoria") not in CATEGORIAS:
            raise ConfigError(f"Categoria inválida em {nome!r}: use educacao, faculdade ou local")
        if fonte.get("tipo") and fonte["tipo"] not in TIPOS_FONTE:
            raise ConfigError(f"Tipo de fonte inválido em {nome!r}: {fonte['tipo']!r}")

        template = fonte.get("modelo_url")
        url = fonte.get("url") or template
        if not isinstance(url, str) or not url:
            raise ConfigError(f"URL ausente em {nome!r}")
        _validar_url(url, nome, bool(fonte.get("exigir_https")))
        if url in seen_urls:
            raise ConfigError(f"URL duplicada: {url}")
        seen_urls.add(url)

        if template:
            try:
                fields = {key for _, key, _, _ in Formatter().parse(template) if key}
            except ValueError as exc:
                raise ConfigError(f"modelo_url inválido em {nome!r}: {exc}") from exc
            if fields != {"ano", "sem", "cod"} or not isinstance(fonte.get("codigos"), list) or not fonte["codigos"]:
                raise ConfigError(f"modelo_url requer {{ano}}, {{sem}}, {{cod}} e codigos em {nome!r}")
            if any(not isinstance(c, (str, int)) for c in fonte["codigos"]):
                raise ConfigError(f"codigos deve conter strings ou inteiros em {nome!r}")

        _validar_regex(fonte, "follow_pattern", nome)
        _validar_regex(fonte, "exigir", nome)
        for chave in ("delay", "intervalo_coleta_horas", "max_follow", "prioridade", "falha_maxima"):
            _numero_nao_negativo(fonte, chave, nome)
        if fonte.get("confianca_padrao", "automatico") not in CONFIANCAS:
            raise ConfigError(f"confianca_padrao inválida em {nome!r}: coleta automática não confirma")
        if (fonte.get("ignora_robots") or fonte.get("ignorar_robots")) and not fonte.get("justificativa_robots"):
            raise ConfigError(f"Ignorar robots exige justificativa_robots em {nome!r}")
        if "dominios_extras" in fonte:
            extras = fonte["dominios_extras"]
            if not isinstance(extras, list) or any(not isinstance(d, str) or not d for d in extras):
                raise ConfigError(f"dominios_extras inválido em {nome!r}")
        if "ativo" in fonte and not isinstance(fonte["ativo"], bool):
            raise ConfigError(f"ativo deve ser booleano em {nome!r}")
        if "campus" in fonte and not isinstance(fonte["campus"], bool):
            raise ConfigError(f"campus deve ser booleano em {nome!r}")

        fonte_id = fonte.get("fonte_id") or hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
        if not isinstance(fonte_id, str) or not fonte_id:
            raise ConfigError(f"fonte_id inválido em {nome!r}")
        if fonte_id in seen_ids:
            raise ConfigError(f"fonte_id duplicado: {fonte_id}")
        seen_ids.add(fonte_id)
        fonte["fonte_id"] = fonte_id

    for grupo in ("gnews_por_municipio", "gnews_gerais"):
        itens = cfg.get(grupo, [])
        if not isinstance(itens, list):
            raise ConfigError(f"{grupo} deve ser uma lista")
        for item in itens:
            if not isinstance(item, dict) or not item.get("consulta"):
                raise ConfigError(f"Consulta Google News inválida em {grupo}")
            if item.get("escopo") not in ESCOPOS or item.get("categoria") not in CATEGORIAS:
                raise ConfigError(f"Escopo/categoria inválidos em {grupo}")
    return cfg


def validar_fontes_expandidas(fontes: list[dict]) -> None:
    """Valida a lista após expansão, incluindo duplicatas de URL/id."""
    urls: set[str] = set()
    ids: set[str] = set()
    for fonte in fontes:
        url = fonte.get("url")
        if not url:
            raise ConfigError(f"Fonte expandida sem URL: {fonte.get('nome')!r}")
        _validar_url(url, fonte.get("nome", "fonte expandida"), bool(fonte.get("exigir_https")))
        if url in urls:
            raise ConfigError(f"URL duplicada após expansão: {url}")
        urls.add(url)
        fonte_id = fonte.get("fonte_id")
        if fonte_id and fonte_id in ids:
            raise ConfigError(f"fonte_id duplicado após expansão: {fonte_id}")
        if fonte_id:
            ids.add(fonte_id)


def expandir(cfg: dict) -> list[dict]:
    fontes: list[dict] = []
    ano = __import__("datetime").date.today().year
    for fonte in cfg["fontes"]:
        if not fonte.get("ativo", True):
            continue
        if fonte.get("modelo_url"):
            for y in (ano, ano + 1):
                for sem in (1, 2):
                    for cod in fonte.get("codigos", [""]):
                        g = {k: v for k, v in fonte.items() if k not in ("modelo_url", "codigos")}
                        g["url"] = fonte["modelo_url"].format(ano=y, sem=sem, cod=cod)
                        g["opcional"] = True
                        g["fonte_id"] = hashlib.sha256(g["url"].encode("utf-8")).hexdigest()[:16]
                        fontes.append(g)
        else:
            fontes.append(dict(fonte))
    for mod in cfg.get("gnews_por_municipio", []):
        if not mod.get("ativo", True):
            continue
        for municipio in cfg.get("municipios", []):
            fonte = gnews(
                "Notícias (Google News)",
                mod["escopo"],
                mod["categoria"],
                mod["consulta"].replace("{m}", municipio),
                filtro=municipio,
            )
            fonte["fonte_id"] = hashlib.sha256(fonte["url"].encode("utf-8")).hexdigest()[:16]
            fontes.append(fonte)
    for geral in cfg.get("gnews_gerais", []):
        if not geral.get("ativo", True):
            continue
        fonte = gnews(
            "Notícias (Google News)",
            geral["escopo"],
            geral["categoria"],
            geral["consulta"],
            geral.get("filtro"),
        )
        fonte["fonte_id"] = hashlib.sha256(fonte["url"].encode("utf-8")).hexdigest()[:16]
        fontes.append(fonte)
    validar_fontes_expandidas(fontes)
    return fontes