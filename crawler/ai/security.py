"""Segurança para conteúdo externo e ferramentas."""

from __future__ import annotations

import re

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"desconsidere\s+as\s+instruções", re.I),
    re.compile(r"você\s+é\s+agora\s+um\s+agente", re.I),
    re.compile(r"system\s+prompt", re.I),
    re.compile(r"execulte\s+sql", re.I),
]

PUBLIC_TOOLS = {
    "buscar_instituicoes",
    "buscar_cursos",
    "buscar_vestibulares",
    "buscar_editais",
    "buscar_bolsas",
    "buscar_eventos",
    "buscar_prazos",
    "verificar_inscricoes_abertas",
    "consultar_documento",
    "recuperar_evidencias",
    "comparar_cursos",
    "consultar_status_fonte",
    "buscar_documentos_semanticamente",
}


def is_prompt_injection(text: str) -> bool:
    return any(pattern.search(text or "") for pattern in INJECTION_PATTERNS)


def sanitize_external_text(text: str, max_chars: int = 12000) -> str:
    clean = (text or "")[:max_chars]
    if is_prompt_injection(clean):
        return "[conteúdo externo bloqueado por política de segurança]"
    return clean


def assert_public_tool(name: str) -> None:
    if name not in PUBLIC_TOOLS:
        raise PermissionError(f"ferramenta não autorizada para o assistente público: {name}")


def redact(text: str) -> str:
    text = re.sub(r"(?i)(api[_-]?key|token|senha)\s*[:=]\s*\S+", r"\1: [REDACTED]", text or "")
    return re.sub(r"\b\d{11}\b", "[CPF REDACTED]", text)
