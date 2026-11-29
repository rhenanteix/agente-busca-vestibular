import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sqlite3
import time
import unicodedata
import urllib.robotparser
from pathlib import Path
from urllib.parse import quote_plus, unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

BASE = Path(__file__).resolve().parent.parent
SAIDA = BASE / "docs"
DB_PATH = BASE / "agenda.db"
UA = f"AgendaValeRibeiraBot/2.0 (+{os.getenv('CONTATO', 'uso educacional')})"
DELAY = float(os.getenv("DELAY", "1.0"))
MAX_PDF_MB = 25
MAX_HTML_BYTES = 2_000_000
MAX_LINKS_FOLLOW = 300
DEFAULT_TIMEOUT = 25
MUNICIPIOS = []
CIDADE_FONTE = {}
TIPO_PT = {
    "isencao": "Isenção da taxa",
    "inscricao": "Inscrições",
    "prova": "Prova",
    "resultado": "Resultado / chamada",
    "matricula": "Matrícula",
    "edital": "Edital",
    "academico": "Calendário acadêmico",
    "evento": "Evento",
}

MESES = {
    "janeiro": 1, "fevereiro": 2, "marco": 3, "abril": 4, "maio": 5, "junho": 6,
    "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
    "jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8,
    "set": 9, "out": 10, "nov": 11, "dez": 12,
}


def sem_acento(s):
    s = str(s or "")
    s = s.replace("ª", "a").replace("º", "o")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def norm(s):
    return re.sub(r"\s+", " ", sem_acento(s).lower()).strip()


def utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def safe_json_embed(value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return (
        text.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def csv_seguro(valor):
    if valor is None:
        return ""
    texto = str(valor)
    if texto.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + texto
    return texto