"""Agentes de domínio da Fase 3."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..config import AISettings
from ..documents.extractor import extract_document
from ..documents.processor import ProcessedDocument
from ..embeddings.indexer import index_document
from ..providers.base import BaseProvider
from ..rag.pipeline import answer_question
from ..schemas import AIAnswer, ExtractionResult


class DiscoveryAgent:
    def suggest_sources(self, fontes: list[dict]) -> list[dict]:
        return [
            {
                "url": fonte.get("url"),
                "nome": fonte.get("nome"),
                "prioridade": fonte.get("prioridade", 3),
            }
            for fonte in fontes
            if fonte.get("ativo", True)
        ][:20]


class ExtractionAgent:
    def extract(
        self,
        document: ProcessedDocument,
        settings: AISettings,
        provider: BaseProvider | None = None,
    ) -> ExtractionResult:
        return extract_document(document, settings, provider)


class ValidationAgent:
    def validate(self, extraction: ExtractionResult) -> dict:
        without_evidence = [f.campo for f in extraction.campos if not f.evidencias]
        return {
            "status": extraction.status_validacao,
            "campos_sem_evidencia": without_evidence,
            "categorias": extraction.categorias,
            "publicavel": extraction.status_validacao == "validado" and not without_evidence,
        }


class KnowledgeAgent:
    def index(
        self,
        session: Session,
        document: ProcessedDocument,
        settings: AISettings,
        provider: BaseProvider | None = None,
    ) -> dict:
        return index_document(session, document, settings, provider)


class SearchAgent:
    def search(
        self,
        session: Session,
        question: str,
        settings: AISettings,
        provider: BaseProvider | None = None,
        **kwargs,
    ) -> AIAnswer:
        return answer_question(session, question, settings, provider, **kwargs)


class AssistantAgent:
    def respond(self, answer: AIAnswer) -> AIAnswer:
        if answer.status == "no_results":
            answer.warnings.append("Nenhuma fonte oficial recuperada.")
        return answer
