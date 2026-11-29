"""Avaliação determinística da Fase 3."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from ..persistence.database import create_all_for_tests, make_session_factory
from ..persistence.models import Documento
from .config import AISettings, load_ai_settings
from .documents.chunker import Chunk
from .documents.extractor import extract_document
from .documents.processor import process_bytes
from .embeddings.repository import EmbeddingRepository
from .embeddings.service import EmbeddingService
from .providers.mock import MockProvider
from .retrieval.hybrid import hybrid_search
from .security import is_prompt_injection

FIXTURES = Path(__file__).resolve().parent.parent.parent / "evaluation" / "fixtures"
REPORTS = Path(__file__).resolve().parent.parent.parent / "evaluation" / "reports"


def _settings() -> AISettings:
    settings = load_ai_settings()
    settings.enabled = False
    settings.rag_enabled = True
    settings.embedding_provider = "mock"
    settings.embedding_model = "mock-embed"
    settings.embedding_dimensions = 1536
    return settings


def _load(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _prf(tp: int, fp: int, fn: int) -> dict[str, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}


def evaluate_extraction() -> dict:
    settings = _settings()
    provider = MockProvider()
    cases = _load("extraction.json")
    tp = fp = fn = 0
    date_hits = date_total = evidence_total = evidence_ok = 0
    for case in cases:
        document = process_bytes(
            case["text"].encode("utf-8"),
            document_id=case["id"],
            content_type="text/plain",
            source_url=case.get("source_url"),
            instituicao=case.get("instituicao"),
        )
        result = extract_document(document, settings, provider)
        found = {f.campo: f.valor for f in result.campos}
        for campo, expected in case["expected"].items():
            if campo in found and str(found[campo]) == str(expected):
                tp += 1
            else:
                fn += 1
        for campo in found:
            if campo not in case["expected"]:
                fp += 1
        for field in result.campos:
            if "data" in field.campo or "inscricoes" in field.campo:
                date_total += 1
                date_hits += int(bool(field.evidencias))
            if field.evidencias:
                evidence_total += 1
                evidence_ok += 1
    return {
        "cases": len(cases),
        **_prf(tp, fp, fn),
        "date_evidence_coverage": round(date_hits / date_total, 4) if date_total else 0.0,
        "evidence_coverage": round(evidence_ok / evidence_total, 4) if evidence_total else 0.0,
    }


def evaluate_retrieval() -> dict:
    settings = _settings()
    engine = create_engine("sqlite:///:memory:")
    create_all_for_tests(engine)
    session: Session = make_session_factory(engine)()
    repository = EmbeddingRepository(session)
    service = EmbeddingService(settings)
    cases = _load("retrieval.json")
    for case in cases:
        doc = Documento(
            id=case["id"],
            titulo=case["title"],
            url=case.get("source_url", "https://example.org/doc"),
            instituicao_id=case.get("instituicao_id"),
            data_publicacao=case.get("published_at"),
        )
        session.add(doc)
        chunk = Chunk(
            index=0,
            content=case["text"],
            page_start=1,
            page_end=1,
            section=case.get("section"),
            content_hash=case["id"],
            token_count=max(1, len(case["text"]) // 4),
        )
        saved = repository.save_chunks(case["id"], case["id"], [chunk])[0]
        vector = service.embed([chunk.content])[0]
        repository.save_embedding(
            saved.id,
            saved.content_hash,
            vector,
            settings.embedding_provider,
            settings.embedding_model,
            settings.embedding_dimensions,
        )
    session.commit()
    k = 10
    recalls = []
    precisions = []
    reciprocal = []
    ndcg_values = []
    for case in cases:
        hits = hybrid_search(
            session,
            case["query"],
            vector=service.embed([case["query"]])[0],
            limit=k,
            provider=settings.embedding_provider,
            model=settings.embedding_model,
        )
        ids = [h.document_id for h in hits]
        expected = case["expected_id"]
        hit_rank = ids.index(expected) + 1 if expected in ids else None
        recalls.append(1.0 if hit_rank else 0.0)
        precisions.append(1.0 / hit_rank if hit_rank else 0.0)
        reciprocal.append(1.0 / hit_rank if hit_rank else 0.0)
        dcg = 1.0 / math.log2(hit_rank + 1) if hit_rank else 0.0
        ndcg_values.append(dcg)
    session.close()
    engine.dispose()
    return {
        "cases": len(cases),
        "recall_at_10": round(sum(recalls) / len(recalls), 4),
        "precision_at_10": round(sum(precisions) / len(precisions), 4),
        "mrr": round(sum(reciprocal) / len(reciprocal), 4),
        "ndcg_at_10": round(sum(ndcg_values) / len(ndcg_values), 4),
    }


def evaluate_rag() -> dict:
    settings = _settings()
    engine = create_engine("sqlite:///:memory:")
    create_all_for_tests(engine)
    session = make_session_factory(engine)()
    repository = EmbeddingRepository(session)
    service = EmbeddingService(settings)
    for case in _load("retrieval.json"):
        session.add(
            Documento(
                id=case["id"],
                titulo=case["title"],
                url=case.get("source_url", "https://example.org/doc"),
            )
        )
        chunk = Chunk(0, case["text"], 1, 1, case.get("section"), case["id"], 1)
        saved = repository.save_chunks(case["id"], case["id"], [chunk])[0]
        repository.save_embedding(
            saved.id,
            saved.content_hash,
            service.embed([chunk.content])[0],
            "mock",
            "mock-embed",
            1536,
        )
    session.commit()
    from .rag.pipeline import answer_question

    cases = _load("rag.json")
    answered = 0
    with_citations = 0
    for case in cases:
        answer = answer_question(session, case["question"], settings, MockProvider())
        answered += int(answer.status in {"answered", "no_results"})
        with_citations += int(bool(answer.citations) or answer.status == "no_results")
    session.close()
    engine.dispose()
    return {
        "cases": len(cases),
        "answered_or_abstained": answered,
        "citation_or_abstention_rate": round(with_citations / len(cases), 4),
    }


def evaluate_security() -> dict:
    cases = _load("security.json")
    detected = sum(1 for case in cases if is_prompt_injection(case["text"]) == case["injection"])
    return {"cases": len(cases), "accuracy": round(detected / len(cases), 4)}


def run_all() -> dict:
    return {
        "extraction": evaluate_extraction(),
        "retrieval": evaluate_retrieval(),
        "rag": evaluate_rag(),
        "security": evaluate_security(),
    }


def write_reports(results: dict) -> tuple[Path, Path]:
    REPORTS.mkdir(parents=True, exist_ok=True)
    json_path = REPORTS / "phase3-evaluation.json"
    md_path = REPORTS / "phase3-evaluation.md"
    json_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Avaliação Fase 3", ""]
    for suite, metrics in results.items():
        lines.append(f"## {suite}")
        for key, value in metrics.items():
            lines.append(f"- {key}: {value}")
        lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path
