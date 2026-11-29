"""Política de privacidade para dados educacionais públicos."""
from __future__ import annotations

import re
from typing import Any

CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{11}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PHONE = re.compile(r"\b\(?\d{2}\)?\s?\d{4,5}-?\d{4}\b")


def redact_text(value: str) -> str:
    value = CPF.sub("[CPF REDACTED]", value)
    value = EMAIL.sub("[EMAIL REDACTED]", value)
    return PHONE.sub("[PHONE REDACTED]", value)


def sanitize_row(row: dict[str, Any]) -> dict[str, Any]:
    clean = {}
    for key, value in row.items():
        if isinstance(value, str):
            clean[key] = redact_text(value)
        else:
            clean[key] = value
    return clean