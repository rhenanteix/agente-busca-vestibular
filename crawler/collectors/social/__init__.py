"""Coletores sociais autorizados."""
from .instagram import (
    AuthorizedAccountProvider,
    InstagramCollector,
    MetaBusinessDiscoveryProvider,
    MockInstagramProvider,
    create_provider,
)

__all__ = [
    "AuthorizedAccountProvider",
    "InstagramCollector",
    "MetaBusinessDiscoveryProvider",
    "MockInstagramProvider",
    "create_provider",
]
