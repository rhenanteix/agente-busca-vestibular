"""Coleta, revisão e publicação da Agenda Vale do Ribeira."""
from .database import chave, conectar, salvar
from .dates import extract_dates
from .extraction import blocos_html, blocos_pdf, eventos_de_blocos

__all__ = [
    "blocos_html",
    "blocos_pdf",
    "chave",
    "conectar",
    "eventos_de_blocos",
    "extract_dates",
    "salvar",
]
