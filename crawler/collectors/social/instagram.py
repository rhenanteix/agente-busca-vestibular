"""Provedores autorizados de Instagram."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Protocol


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
    name = "meta_business_discovery"
    available = False
    reason = "Requer aplicativo Meta aprovado, token e permissões institucionais."

    def fetch(self, profile: dict[str, Any], *, limit: int = 30) -> list[InstagramPost]:
        raise RuntimeError(self.reason)


class AuthorizedAccountProvider:
    name = "authorized_account"
    available = False
    reason = "Requer conta profissional autorizada e permissões de leitura."

    def fetch(self, profile: dict[str, Any], *, limit: int = 30) -> list[InstagramPost]:
        raise RuntimeError(self.reason)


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