"""Taxonomia educacional regional."""
from __future__ import annotations

CATEGORIES = {
    "admissions",
    "academic_event",
    "extension",
    "research",
    "scholarship",
    "student_assistance",
    "internship",
    "technical_education",
    "free_course",
    "academic_calendar",
    "institutional_news",
    "innovation",
    "entrepreneurship",
    "scientific_competition",
    "community_education",
    "public_program",
    "irrelevant",
}

EVENT_SUBCATEGORIES = {
    "palestra",
    "oficina",
    "workshop",
    "seminario",
    "congresso",
    "simposio",
    "feira",
    "semana_academica",
    "visita_tecnica",
    "visita_aberta",
    "hackathon",
    "competicao",
    "apresentacao",
    "minicurso",
    "exposicao",
    "atividade_cultural_educacional",
}

KEYWORDS = {
    "admissions": ["vestibular", "inscrição", "inscricoes", "processo seletivo", "edital"],
    "academic_event": ["evento", "palestra", "oficina", "workshop", "seminário", "congresso", "feira"],
    "extension": ["extensão", "extensao", "projeto comunitário"],
    "research": ["pesquisa", "iniciação científica", "iniciacao cientifica"],
    "scholarship": ["bolsa", "auxílio", "auxilio", "isencao", "isenção"],
    "student_assistance": ["assistência estudantil", "assistencia estudantil"],
    "internship": ["estágio", "estagio"],
    "technical_education": ["técnico", "tecnico", "etec", "fatec"],
    "free_course": ["curso gratuito", "curso gratis", "oficina gratuita"],
    "academic_calendar": ["calendário", "calendario"],
    "institutional_news": ["notícia", "noticia", "comunicado"],
    "innovation": ["inovação", "inovacao", "tecnologia"],
    "entrepreneurship": ["empreendedorismo"],
    "scientific_competition": ["competição", "competicao", "hackathon"],
    "community_education": ["comunidade", "aberto ao público", "aberto ao publico"],
    "public_program": ["programa", "governo", "prefeitura"],
}

IRRELEVANT = ["promoção comercial", "promocao comercial", "parabéns", "parabens", "aniversário", "aniversario"]


def classify_educational(text: str) -> list[str]:
    lowered = (text or "").lower()
    if any(term in lowered for term in IRRELEVANT):
        return ["irrelevant"]
    found = [category for category, terms in KEYWORDS.items() if any(term in lowered for term in terms)]
    return found or ["institutional_news"]


def event_subcategory(text: str) -> str | None:
    lowered = (text or "").lower()
    return next((sub for sub in EVENT_SUBCATEGORIES if sub in lowered), None)