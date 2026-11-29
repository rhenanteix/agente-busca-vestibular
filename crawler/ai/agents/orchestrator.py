"""Orquestração determinística com limites explícitos."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..config import AISettings
from ..costs import budget_exceeded
from ..documents.processor import ProcessedDocument
from ..providers.base import BaseProvider
from ..schemas import AIAnswer
from .specialists import (
    AssistantAgent,
    ExtractionAgent,
    KnowledgeAgent,
    SearchAgent,
    ValidationAgent,
)


class AgentOrchestrator:
    def __init__(self, settings: AISettings, provider: BaseProvider | None = None):
        self.settings = settings
        self.provider = provider
        self.extraction = ExtractionAgent()
        self.validation = ValidationAgent()
        self.knowledge = KnowledgeAgent()
        self.search = SearchAgent()
        self.assistant = AssistantAgent()

    def process_document(self, session: Session, document: ProcessedDocument) -> dict:
        if budget_exceeded(session, self.settings.daily_budget_usd, self.settings.monthly_budget_usd):
            return {"status": "blocked", "reason": "budget_exceeded"}
        result = self.extraction.extract(document, self.settings, self.provider)
        validation = self.validation.validate(result)
        indexed = self.knowledge.index(session, document, self.settings, self.provider)
        return {"extraction": result.model_dump(), "validation": validation, "index": indexed}

    def answer(self, session: Session, question: str, **kwargs) -> AIAnswer:
        if budget_exceeded(session, self.settings.daily_budget_usd, self.settings.monthly_budget_usd):
            return AIAnswer(
                answer="O orçamento de IA foi excedido. Tente novamente mais tarde.",
                status="no_results",
                warnings=["budget_exceeded"],
            )
        answer = self.search.search(session, question, self.settings, self.provider, **kwargs)
        return self.assistant.respond(answer)
