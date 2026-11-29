"""Classificação determinística de documentos."""

from __future__ import annotations

from ..schemas import DocumentClassification, Evidence
from .processor import ProcessedDocument

CATEGORIAS = {
    "edital_vestibular": ["edital", "vestibular", "processo seletivo"],
    "edital_bolsa": ["bolsa", "auxílio", "isento", "isenção"],
    "calendario_academico": ["calendário", "calendario", "semestre letivo"],
    "retificacao": ["retificação", "retificacao", "prorrogação", "prorrogacao"],
    "convocacao": ["convocação", "convocacao", "chamada"],
    "resultado": ["resultado", "classificados", "aprovados"],
    "lista_espera": ["lista de espera"],
    "matricula": ["matrícula", "matricula"],
    "isencao_taxa": ["isenção", "isencao", "gratuidade"],
    "transferencia": ["transferência", "transferencia"],
    "vagas_remanescentes": ["vagas remanescentes"],
    "extensao": ["extensão", "extensao", "curso de extensão"],
    "evento_academico": ["evento", "palestra", "workshop"],
    "comunicado": ["comunicado", "aviso"],
}


def classify_document(document: ProcessedDocument) -> DocumentClassification:
    text = document.text.lower()
    categorias = []
    for categoria, termos in CATEGORIAS.items():
        if any(term in text for term in termos):
            categorias.append(categoria)
    if not categorias:
        categorias = ["documento_nao_relevante"]
    page = document.pages[0] if document.pages else None
    excerpt = (page.text[:240] if page else document.text[:240]).strip()
    evidence = [
        Evidence(
            document_id=document.document_id,
            document_version=document.document_version_id,
            page=page.number if page else None,
            excerpt=excerpt,
            source_url=document.source_url,
        )
    ]
    confianca = (
        "alta" if len(categorias) == 1 and categorias[0] != "documento_nao_relevante" else "media"
    )
    return DocumentClassification(categorias=categorias, confianca=confianca, evidencias=evidence)
