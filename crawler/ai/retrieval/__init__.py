"""Recuperação textual, vetorial e híbrida."""

from .hybrid import hybrid_search
from .lexical import lexical_search
from .reranker import NoopReranker
from .vector import vector_search

__all__ = ["NoopReranker", "hybrid_search", "lexical_search", "vector_search"]
