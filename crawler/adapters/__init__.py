"""Adaptadores extensíveis de fontes educacionais."""
from .base import AdapterRegistry, AdapterSpec, CollectorAdapter, registry
from .example import ExamplePublicAdapter

__all__ = ["AdapterRegistry", "AdapterSpec", "CollectorAdapter", "ExamplePublicAdapter", "registry"]