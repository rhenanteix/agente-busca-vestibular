"""Pipeline RAG e resposta fundamentada."""

from .citations import hits_to_citations
from .context import build_context
from .pipeline import answer_question

__all__ = ["answer_question", "build_context", "hits_to_citations"]
