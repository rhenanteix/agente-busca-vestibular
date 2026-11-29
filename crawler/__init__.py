"""Coleta, revisão e publicação da Agenda Vale do Ribeira."""
from .dates import extract_dates
from .extraction import eventos_de_blocos, blocos_html, blocos_pdf
from .database import conectar, salvar, chave
