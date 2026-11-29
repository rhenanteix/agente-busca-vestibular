"""Processamento documental da Fase 3."""

from .chunker import Chunk, chunk_document
from .classifier import classify_document
from .evidence import build_evidence, verify_excerpt
from .extractor import extract_document
from .processor import DocumentPage, ProcessedDocument, process_bytes

__all__ = [
    "Chunk",
    "DocumentPage",
    "ProcessedDocument",
    "build_evidence",
    "chunk_document",
    "classify_document",
    "extract_document",
    "process_bytes",
    "verify_excerpt",
]
