"""Extração híbrida determinística com IA opcional."""

from __future__ import annotations

import datetime as dt
import json
import re
from typing import Any

from ..config import AISettings
from ..providers.base import BaseProvider, ChatMessage
from ..schemas import Evidence, ExtractionResult, FieldExtraction
from .classifier import classify_document
from .evidence import build_evidence
from .processor import ProcessedDocument

DATE_PATTERNS = [
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
    re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b"),
]
FIELD_NAMES = [
    "instituicao",
    "cidade",
    "estado",
    "numero_edital",
    "inscricoes_inicio",
    "inscricoes_fim",
    "data_prova",
    "data_resultado",
    "data_matricula",
    "taxa_inscricao",
    "vagas",
    "cursos",
    "modalidades",
    "turnos",
    "requisitos",
    "documentos_necessarios",
    "links_oficiais",
]


def _date_from_match(match: re.Match[str]) -> str | None:
    try:
        if len(match.group(1)) == 4:
            return dt.date(
                int(match.group(1)), int(match.group(2)), int(match.group(3))
            ).isoformat()
        return dt.date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
    except ValueError:
        return None


def _line_for(document: ProcessedDocument, needle: str) -> tuple[str | None, int | None]:
    target = needle.lower()
    for page in document.pages:
        for line in page.text.splitlines():
            if target in line.lower():
                return line.strip(), page.number
    return None, None


def _field(
    document: ProcessedDocument,
    campo: str,
    valor: Any,
    *,
    excerpt: str | None = None,
    metodo: str = "deterministico",
) -> FieldExtraction | None:
    if valor in (None, "", []):
        return None
    evidence: list[Evidence] = []
    if excerpt:
        built = build_evidence(document, excerpt)
        if built:
            evidence.append(built)
    return FieldExtraction(
        campo=campo,
        valor=valor,
        metodo=metodo,
        status_validacao="validado" if evidence else "pendente",
        evidencias=evidence,
    )


def _deterministic(document: ProcessedDocument) -> list[FieldExtraction]:
    fields: list[FieldExtraction] = []
    if document.instituicao:
        line, page = _line_for(document, document.instituicao)
        fields.append(_field(document, "instituicao", document.instituicao, excerpt=line))
    for campo, regex in (
        ("cidade", re.compile(r"cidade[:\s]+([^\n,;]+)", re.I)),
        ("estado", re.compile(r"estado[:\s]+([A-Z]{2})", re.I)),
        ("numero_edital", re.compile(r"(?:edital|processo seletivo)[:\s#]*([\w.-]+)", re.I)),
        ("taxa_inscricao", re.compile(r"taxa(?:\s+de\s+inscrição)?[:\s]*(R\$[^\n]+)", re.I)),
        ("vagas", re.compile(r"(\d+)\s+vagas", re.I)),
    ):
        match = regex.search(document.text)
        if match:
            value = match.group(1).strip()
            line, _ = _line_for(document, value)
            field = _field(document, campo, value, excerpt=line)
            if field:
                fields.append(field)
    for campo, label in (
        ("inscricoes_fim", "inscrições"),
        ("data_prova", "prova"),
        ("data_resultado", "resultado"),
        ("data_matricula", "matrícula"),
    ):
        for page in document.pages:
            for line in page.text.splitlines():
                if label.lower() in line.lower():
                    for pattern in DATE_PATTERNS:
                        match = pattern.search(line)
                        if match:
                            value = _date_from_match(match)
                            field = _field(document, campo, value, excerpt=line.strip())
                            if field:
                                fields.append(field)
                            break
                    else:
                        continue
                    break
    for campo, terms in (
        ("cursos", ["cursos", "curso"]),
        ("modalidades", ["modalidade", "ead", "presencial"]),
        ("turnos", ["turno", "noturno", "vespertino", "matutino"]),
        ("requisitos", ["requisitos", "requisito"]),
        ("documentos_necessarios", ["documentos necessários", "documentação"]),
        ("links_oficiais", ["http://", "https://"]),
    ):
        for page in document.pages:
            for line in page.text.splitlines():
                if any(term in line.lower() for term in terms):
                    field = _field(document, campo, line.strip(), excerpt=line.strip())
                    if field:
                        fields.append(field)
                    break
            else:
                continue
            break
    if "retificação" in document.text.lower() or "retificacao" in document.text.lower():
        line, _ = _line_for(document, "retificação")
        field = _field(document, "retificacao", True, excerpt=line or "retificação")
        if field:
            fields.append(field)
    return fields


def _llm_fields(
    document: ProcessedDocument,
    settings: AISettings,
    provider: BaseProvider,
) -> list[FieldExtraction]:
    prompt = (
        "Extraia somente campos presentes no documento. Responda JSON com um objeto "
        "contendo chaves: " + ", ".join(FIELD_NAMES) + ". Use null quando ausente. "
        "Não invente dados. Documento:\n" + document.text[: settings.max_input_tokens * 4]
    )
    result = provider.chat(
        [
            ChatMessage(role="system", content="Você é um extrator conservador."),
            ChatMessage(role="user", content=prompt),
        ],
        model=settings.extraction_model,
        temperature=settings.temperature,
        max_tokens=settings.max_output_tokens,
    )
    try:
        data = json.loads(result.text)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []
    fields: list[FieldExtraction] = []
    for campo in FIELD_NAMES:
        if campo not in data or data[campo] in (None, "", []):
            continue
        value = data[campo]
        line, _ = _line_for(document, str(value))
        field = _field(document, campo, value, excerpt=line, metodo="llm_extraction")
        if field:
            fields.append(field)
    return fields


def extract_document(
    document: ProcessedDocument,
    settings: AISettings,
    provider: BaseProvider | None = None,
) -> ExtractionResult:
    classification = classify_document(document)
    deterministic = _deterministic(document)
    fields = list(deterministic)
    metodo = "deterministico"
    prompt_version = None
    modelo = None
    if settings.enabled and provider is not None:
        llm = _llm_fields(document, settings, provider)
        if llm:
            by_name = {f.campo: f for f in fields}
            for field in llm:
                if field.campo in by_name and by_name[field.campo].valor != field.valor:
                    field.status_validacao = "conflito"
                by_name[field.campo] = field
            fields = list(by_name.values())
            metodo = "hibrido"
            prompt_version = "edital_v1"
            modelo = settings.extraction_model
    status = "validado"
    if any(f.status_validacao == "conflito" for f in fields):
        status = "conflito"
    elif any(f.status_validacao != "validado" for f in fields):
        status = "pendente"
    return ExtractionResult(
        document_id=document.document_id,
        document_version_id=document.document_version_id,
        content_hash=document.content_hash,
        categorias=classification.categorias,
        campos=fields,
        metodo=metodo,
        status_validacao=status,
        prompt_version=prompt_version,
        modelo=modelo,
    )
