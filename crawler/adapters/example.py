"""Adaptador de exemplo para contribuições."""
from __future__ import annotations

from typing import Any

from .base import AdapterSpec, registry


class ExamplePublicAdapter:
    spec = AdapterSpec(
        adapter_id="example-public",
        institution_id="i-exemplo",
        region="Vale do Ribeira",
        domains=["example.org"],
        capabilities=["institution", "course", "opportunity"],
        data_types=["instituicao", "curso", "oportunidade"],
        frequency_hours=168,
        extraction_strategy="fixture",
        maintainer="Rota Education API",
    )

    def collect(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            {
                "instituicao": {"id": "i-exemplo", "nome_oficial": "Instituição Exemplo"},
                "curso": {"id": "curso-exemplo", "nome": "Curso Exemplo", "modalidade": "presencial"},
                "oportunidade": {
                    "id": "op-exemplo",
                    "tipo": "curso_gratuito",
                    "titulo": "Curso gratuito de exemplo",
                    "gratuito": True,
                },
            }
        ]


registry.register(ExamplePublicAdapter())