"""Provedores autorizados de Instagram.

Somente leitura de perfis públicos de instituições, com conta
profissional autorizada e aplicativo Meta aprovado. Nenhum token é
guardado no repositório: o acesso real usa as variáveis de ambiente
``INSTAGRAM_ACCESS_TOKEN`` e ``INSTAGRAM_BUSINESS_ACCOUNT_ID``.

Sem essas variáveis, os provedores reais ficam indisponíveis e o
coletor continua usando o provedor sintético (``mock``), que não
acessa a rede. Nenhuma tentativa de contornar limites do Instagram
é feita aqui: a coleta usa a Graph API oficial, com paginação,
retry limitado em 429/5xx e checkpoint incremental no coletor.
"""
from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass
from typing import Any, Protocol

import requests

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"
GRAPH_TIMEOUT_SECONDS = 30
GRAPH_MAX_ATTEMPTS = 3

MEDIA_FIELDS = "id,caption,media_type,media_url,permalink,timestamp"
_MEDIA_TYPE_MAP = {
    "CAROUSEL_ALBUM": "carousel",
    "IMAGE": "image",
    "REELS": "reel",
    "VIDEO": "video",
}


def _map_media_type(raw: str | None) -> str:
    return _MEDIA_TYPE_MAP.get((raw or "").upper(), (raw or "post").lower())


class _GraphClient:
    """Cliente mínimo da Instagram Graph API (somente leitura)."""

    def __init__(self, token: str, business_account_id: str):
        self._token = token
        self._account_id = business_account_id

    def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        query = {**params, "access_token": self._token}
        last_error: Exception | None = None
        for attempt in range(GRAPH_MAX_ATTEMPTS):
            try:
                response = requests.get(
                    f"{GRAPH_BASE_URL}/{path.lstrip('/')}",
                    params=query,
                    timeout=GRAPH_TIMEOUT_SECONDS,
                )
            except requests.RequestException as exc:
                last_error = exc
                time.sleep(2**attempt)
                continue
            if response.status_code in {429, 500, 502, 503, 504}:
                last_error = RuntimeError(
                    f"Instagram Graph API respondeu HTTP {response.status_code}"
                )
                time.sleep(2**attempt)
                continue
            if response.status_code != 200:
                # Nunca incluir o token nem o corpo bruto na mensagem.
                raise RuntimeError(
                    f"Instagram Graph API respondeu HTTP {response.status_code}"
                )
            return response.json()
        raise RuntimeError(
            f"Instagram Graph API indisponível após {GRAPH_MAX_ATTEMPTS} tentativas: "
            f"{last_error}"
        )

    def own_media(self, *, limit: int) -> list[dict[str, Any]]:
        """Mídia da própria conta profissional autorizada."""
        items: list[dict[str, Any]] = []
        params: dict[str, Any] = {"fields": MEDIA_FIELDS, "limit": min(limit, 50)}
        path = f"{self._account_id}/media"
        while path and len(items) < limit:
            payload = self._get(path, params)
            items.extend(payload.get("data") or [])
            paging = payload.get("paging") or {}
            nxt = paging.get("next")
            if not nxt:
                break
            # A URL de paginação já traz o token; nunca registrá-la.
            path = nxt.replace(GRAPH_BASE_URL + "/", "")
            params = {}
        return items[:limit]

    def business_discovery_media(self, username: str, *, limit: int) -> list[dict[str, Any]]:
        """Mídia de outra conta business/creator via Business Discovery.

        Disponível apenas para contas business ou creator públicas e
        exige que o aplicativo Meta tenha a permissão
        ``instagram_business_discovery`` aprovada.
        """
        items: list[dict[str, Any]] = []
        fields = (
            f"business_discovery.username({username})"
            f"{{id,media.limit({min(limit, 50)}){{{MEDIA_FIELDS}}}}}"
        )
        payload = self._get(self._account_id, {"fields": fields})
        media = (payload.get("business_discovery") or {}).get("media") or {}
        items.extend(media.get("data") or [])
        while len(items) < limit:
            paging = media.get("paging") or {}
            nxt = paging.get("next")
            if not nxt:
                break
            path = nxt.replace(GRAPH_BASE_URL + "/", "")
            media = self._get(path, {})
            items.extend(media.get("data") or [])
        return items[:limit]


def _client_from_env() -> _GraphClient | None:
    token = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
    account_id = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", "").strip()
    if not token or not account_id:
        return None
    return _GraphClient(token, account_id)


def _to_post(raw: dict[str, Any]) -> InstagramPost:
    caption = raw.get("caption")
    media_url = raw.get("media_url")
    return InstagramPost(
        external_id=str(raw.get("id")),
        permalink=raw.get("permalink"),
        caption=caption,
        published_at=raw.get("timestamp"),
        media_type=_map_media_type(raw.get("media_type")),
        image_urls=[media_url] if media_url else [],
        raw_excerpt=(caption or "")[:200] or None,
    )


@dataclass(slots=True)
class InstagramPost:
    external_id: str
    permalink: str | None
    caption: str | None
    published_at: str | None
    media_type: str
    image_urls: list[str]
    raw_excerpt: str | None = None


class InstagramProvider(Protocol):
    name: str
    available: bool
    reason: str

    def fetch(self, profile: dict[str, Any], *, limit: int = 30) -> list[InstagramPost]:
        ...


class MockInstagramProvider:
    name = "mock"
    available = True
    reason = "Provedor sintético para testes."

    def fetch(self, profile: dict[str, Any], *, limit: int = 30) -> list[InstagramPost]:
        return [
            InstagramPost(
                external_id=f"{profile.get('username', 'perfil')}-1",
                permalink="https://instagram.com/p/mock",
                caption="Oficina gratuita de tecnologia em Registro",
                published_at="2026-11-29T12:00:00-03:00",
                media_type="carousel",
                image_urls=["https://example.org/1.jpg", "https://example.org/2.jpg"],
            )
        ][:limit]


class ManualSubmissionProvider:
    name = "manual"
    available = True
    reason = "Submissão autorizada pela instituição."

    def fetch(self, profile: dict[str, Any], *, limit: int = 30) -> list[InstagramPost]:
        return []


class MetaBusinessDiscoveryProvider:
    """Lê perfis business/creator de outras instituições.

    Disponível somente com ``INSTAGRAM_ACCESS_TOKEN`` e
    ``INSTAGRAM_BUSINESS_ACCOUNT_ID`` configurados e com a permissão
    ``instagram_business_discovery`` aprovada no aplicativo Meta.
    """

    name = "meta_business_discovery"

    @property
    def available(self) -> bool:
        return _client_from_env() is not None

    @property
    def reason(self) -> str:
        if self.available:
            return "Provedor real via Business Discovery."
        return (
            "Requer INSTAGRAM_ACCESS_TOKEN e INSTAGRAM_BUSINESS_ACCOUNT_ID, "
            "com aplicativo Meta aprovado e permissão instagram_business_discovery."
        )

    def fetch(self, profile: dict[str, Any], *, limit: int = 30) -> list[InstagramPost]:
        client = _client_from_env()
        if client is None:
            raise RuntimeError(self.reason)
        username = str(profile.get("username") or "").strip()
        if not username:
            raise ValueError("Perfil sem username para Business Discovery")
        raw_posts = client.business_discovery_media(username, limit=limit)
        return [_to_post(raw) for raw in raw_posts]


class AuthorizedAccountProvider:
    """Lê a mídia da própria conta profissional autorizada.

    Disponível somente com ``INSTAGRAM_ACCESS_TOKEN`` e
    ``INSTAGRAM_BUSINESS_ACCOUNT_ID`` configurados.
    """

    name = "authorized_account"

    @property
    def available(self) -> bool:
        return _client_from_env() is not None

    @property
    def reason(self) -> str:
        if self.available:
            return "Provedor real da conta autorizada."
        return (
            "Requer INSTAGRAM_ACCESS_TOKEN e INSTAGRAM_BUSINESS_ACCOUNT_ID, "
            "com conta profissional autorizada e permissões de leitura."
        )

    def fetch(self, profile: dict[str, Any], *, limit: int = 30) -> list[InstagramPost]:
        client = _client_from_env()
        if client is None:
            raise RuntimeError(self.reason)
        raw_posts = client.own_media(limit=limit)
        return [_to_post(raw) for raw in raw_posts]


def create_provider(name: str = "auto") -> InstagramProvider:
    """Escolhe o provedor pelo nome ou pelo ambiente.

    ``auto`` usa o Business Discovery quando o token está configurado
    (é ele que lê os perfis das instituições) e o provedor sintético
    caso contrário, preservando o modo demo sem chaves.
    """
    wanted = (name or "auto").lower()
    if wanted in {"auto", "meta_business_discovery", "business_discovery"}:
        provider = MetaBusinessDiscoveryProvider()
        if provider.available:
            return provider
        if wanted != "auto":
            return provider
        return MockInstagramProvider()
    if wanted == "authorized_account":
        return AuthorizedAccountProvider()
    if wanted == "manual":
        return ManualSubmissionProvider()
    return MockInstagramProvider()


class InstagramCollector:
    def __init__(self, provider: InstagramProvider | None = None):
        self.provider = provider or MockInstagramProvider()
        self.checkpoint: dict[str, str] = {}

    def collect(self, profile: dict[str, Any], *, limit: int = 30) -> dict[str, Any]:
        if not self.provider.available:
            return {"profile": profile.get("username"), "status": "unavailable", "reason": self.provider.reason, "posts": []}
        posts = self.provider.fetch(profile, limit=limit)
        new_posts = []
        seen = self.checkpoint.get(profile.get("username", ""))
        for post in posts:
            if seen and post.external_id == seen:
                break
            new_posts.append(post)
        if new_posts:
            self.checkpoint[profile.get("username", "")] = new_posts[0].external_id
        return {"profile": profile.get("username"), "status": "ok", "posts": [asdict(p) for p in new_posts]}
