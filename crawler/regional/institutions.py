"""Registro mestre de instituições regionais conhecidas."""
from __future__ import annotations

from dataclasses import dataclass, field

from .scope import load_region


@dataclass(slots=True)
class InstitutionRecord:
    id: str
    nome_oficial: str
    sigla: str | None
    natureza: str
    categoria: str
    cidade: str
    site_oficial: str | None
    aliases: list[str] = field(default_factory=list)
    fontes: list[str] = field(default_factory=list)


def _records() -> list[InstitutionRecord]:
    return [
        InstitutionRecord("i-unesp-registro", "UNESP Campus Registro", "UNESP", "publica", "universidade", "Registro", "https://www.registro.unesp.br/", ["Unesp Registro"], ["site oficial"]),
        InstitutionRecord("i-ifsp-registro", "IFSP Campus Registro", "IFSP", "publica", "instituto federal", "Registro", "https://www.ifsp.edu.br/", ["IFSP Registro"], ["site oficial"]),
        InstitutionRecord("i-fatec-registro", "Fatec Registro", "FATEC", "publica", "faculdade de tecnologia", "Registro", "https://fatecregistro.cps.sp.gov.br/", ["Fatec Registro"], ["site oficial"]),
        InstitutionRecord("i-univesp", "UNIVESP", "UNIVESP", "publica", "universidade", "São Paulo", "https://univesp.br/", ["Universidade Virtual do Estado de São Paulo"], ["site oficial"]),
        InstitutionRecord("i-univr", "UNIVR/Unisepe", "UNIVR", "privada", "universidade", "Registro", None, ["Unisepe"], ["cadastro regional"]),
    ]


def list_institutions(*, regional_only: bool = True) -> list[dict]:
    region = load_region()
    records = _records()
    if regional_only:
        records = [r for r in records if r.cidade in region.municipios or r.cidade == "São Paulo"]
    return [
        {
            "id": r.id,
            "nome_oficial": r.nome_oficial,
            "sigla": r.sigla,
            "natureza": r.natureza,
            "categoria": r.categoria,
            "cidade": r.cidade,
            "site_oficial": r.site_oficial,
            "aliases": r.aliases,
            "fontes": r.fontes,
        }
        for r in records
    ]


def get_institution(institution_id: str) -> dict | None:
    return next((item for item in list_institutions() if item["id"] == institution_id), None)