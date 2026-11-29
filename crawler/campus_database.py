import json
import sqlite3
from .common import DB_PATH


SCHEMA_CAMPUS_CURSOS = """
CREATE TABLE IF NOT EXISTS campus_cursos (
    id TEXT PRIMARY KEY,
    instituicao TEXT NOT NULL,
    nome TEXT NOT NULL,
    modalidade TEXT,
    turno TEXT,
    grau TEXT,
    duracao TEXT,
    vagas TEXT,
    url_fonte TEXT,
    atualizado_em TEXT
)
"""

SCHEMA_CAMPUS_EDITAIS = """
CREATE TABLE IF NOT EXISTS campus_editais (
    id TEXT PRIMARY KEY,
    instituicao TEXT NOT NULL,
    titulo TEXT NOT NULL,
    numero TEXT,
    data_publicacao TEXT,
    tipo TEXT,
    url_pdf TEXT,
    texto_extraido TEXT,
    atualizado_em TEXT
)
"""

SCHEMA_CAMPUS_CALENDARIOS = """
CREATE TABLE IF NOT EXISTS campus_calendarios (
    id TEXT PRIMARY KEY,
    instituicao TEXT NOT NULL,
    ano INTEGER NOT NULL,
    semestre INTEGER NOT NULL,
    descricao TEXT,
    url_pdf TEXT,
    data_inicio TEXT,
    data_fim TEXT,
    atualizado_em TEXT
)
"""

SCHEMA_CAMPUS_EVENTOS = """
CREATE TABLE IF NOT EXISTS campus_eventos (
    id TEXT PRIMARY KEY,
    instituicao TEXT NOT NULL,
    titulo TEXT NOT NULL,
    data_inicio TEXT NOT NULL,
    data_fim TEXT,
    tipo TEXT,
    url TEXT,
    descricao TEXT,
    local TEXT,
    atualizado_em TEXT
)
"""

SCHEMA_CAMPUS_BOLSAS = """
CREATE TABLE IF NOT EXISTS campus_bolsas (
    id TEXT PRIMARY KEY,
    instituicao TEXT NOT NULL,
    nome TEXT NOT NULL,
    tipo TEXT,
    descricao TEXT,
    edital_url TEXT,
    prazo_inscricao TEXT,
    valor TEXT,
    requisitos TEXT,
    atualizado_em TEXT
)
"""

SCHEMA_CAMPUS_VESTIBULAR = """
CREATE TABLE IF NOT EXISTS campus_vestibular (
    id TEXT PRIMARY KEY,
    instituicao TEXT NOT NULL,
    edicao TEXT NOT NULL,
    url TEXT,
    inscricoes_inicio TEXT,
    inscricoes_fim TEXT,
    prova_data TEXT,
    resultado_data TEXT,
    edital_url TEXT,
    cursos TEXT,
    atualizado_em TEXT
)
"""

ALL_CAMPUS_SCHEMAS = [
    SCHEMA_CAMPUS_CURSOS,
    SCHEMA_CAMPUS_EDITAIS,
    SCHEMA_CAMPUS_CALENDARIOS,
    SCHEMA_CAMPUS_EVENTOS,
    SCHEMA_CAMPUS_BOLSAS,
    SCHEMA_CAMPUS_VESTIBULAR,
]


def inicializar_campus_db(con: sqlite3.Connection = None) -> sqlite3.Connection:
    if con is None:
        con = sqlite3.connect(DB_PATH)

    for schema in ALL_CAMPUS_SCHEMAS:
        con.execute(schema)

    con.commit()
    return con


def salvar_cursos(con: sqlite3.Connection, cursos: list, agora: str) -> int:
    novos = 0
    with con:
        for c in cursos:
            d = c.to_dict() if hasattr(c, 'to_dict') else c
            d['atualizado_em'] = agora
            con.execute("""
                INSERT OR REPLACE INTO campus_cursos
                (id, instituicao, nome, modalidade, turno, grau, duracao, vagas, url_fonte, atualizado_em)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (
                d['id'], d['instituicao'], d['nome'], d.get('modalidade'),
                d.get('turno'), d.get('grau'), d.get('duracao'),
                d.get('vagas'), d.get('url_fonte'), d['atualizado_em']
            ))
            novos += 1
    return novos


def salvar_editais(con: sqlite3.Connection, editais: list, agora: str) -> int:
    novos = 0
    with con:
        for e in editais:
            d = e.to_dict() if hasattr(e, 'to_dict') else e
            d['atualizado_em'] = agora
            con.execute("""
                INSERT OR REPLACE INTO campus_editais
                (id, instituicao, titulo, numero, data_publicacao, tipo, url_pdf, texto_extraido, atualizado_em)
                VALUES (?,?,?,?,?,?,?,?,?)
            """, (
                d['id'], d['instituicao'], d['titulo'], d.get('numero'),
                d.get('data_publicacao'), d.get('tipo'), d.get('url_pdf'),
                d.get('texto_extraido'), d['atualizado_em']
            ))
            novos += 1
    return novos


def salvar_calendarios(con: sqlite3.Connection, calendarios: list, agora: str) -> int:
    novos = 0
    with con:
        for c in calendarios:
            d = c.to_dict() if hasattr(c, 'to_dict') else c
            d['atualizado_em'] = agora
            con.execute("""
                INSERT OR REPLACE INTO campus_calendarios
                (id, instituicao, ano, semestre, descricao, url_pdf, data_inicio, data_fim, atualizado_em)
                VALUES (?,?,?,?,?,?,?,?,?)
            """, (
                d['id'], d['instituicao'], d['ano'], d['semestre'],
                d.get('descricao'), d.get('url_pdf'), d.get('data_inicio'),
                d.get('data_fim'), d['atualizado_em']
            ))
            novos += 1
    return novos


def salvar_eventos_campus(con: sqlite3.Connection, eventos: list, agora: str) -> int:
    novos = 0
    with con:
        for e in eventos:
            d = e.to_dict() if hasattr(e, 'to_dict') else e
            d['atualizado_em'] = agora
            con.execute("""
                INSERT OR REPLACE INTO campus_eventos
                (id, instituicao, titulo, data_inicio, data_fim, tipo, url, descricao, local, atualizado_em)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (
                d['id'], d['instituicao'], d['titulo'], d['data_inicio'],
                d.get('data_fim'), d.get('tipo'), d.get('url'),
                d.get('descricao'), d.get('local'), d['atualizado_em']
            ))
            novos += 1
    return novos


def salvar_bolsas(con: sqlite3.Connection, bolsas: list, agora: str) -> int:
    novos = 0
    with con:
        for b in bolsas:
            d = b.to_dict() if hasattr(b, 'to_dict') else b
            d['atualizado_em'] = agora
            con.execute("""
                INSERT OR REPLACE INTO campus_bolsas
                (id, instituicao, nome, tipo, descricao, edital_url, prazo_inscricao, valor, requisitos, atualizado_em)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (
                d['id'], d['instituicao'], d['nome'], d.get('tipo'),
                d.get('descricao'), d.get('edital_url'), d.get('prazo_inscricao'),
                d.get('valor'), d.get('requisitos'), d['atualizado_em']
            ))
            novos += 1
    return novos


def salvar_vestibular(con: sqlite3.Connection, vestibular, agora: str) -> int:
    if not vestibular:
        return 0
    d = vestibular.to_dict() if hasattr(vestibular, 'to_dict') else vestibular
    d['atualizado_em'] = agora
    d['cursos'] = json.dumps(d.get('cursos', []), ensure_ascii=False)
    with con:
        con.execute("""
            INSERT OR REPLACE INTO campus_vestibular
            (id, instituicao, edicao, url, inscricoes_inicio, inscricoes_fim, prova_data, resultado_data, edital_url, cursos, atualizado_em)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            d['id'], d['instituicao'], d['edicao'], d.get('url'),
            d.get('inscricoes_inicio'), d.get('inscricoes_fim'),
            d.get('prova_data'), d.get('resultado_data'),
            d.get('edital_url'), d['cursos'], d['atualizado_em']
        ))
    return 1


def carregar_tudo_campus(con: sqlite3.Connection, instituicao: str = None) -> dict:
    where = "WHERE instituicao = ?" if instituicao else ""
    params = (instituicao,) if instituicao else ()

    cursos = con.execute(f"SELECT * FROM campus_cursos {where}", params).fetchall()
    editais = con.execute(f"SELECT * FROM campus_editais {where}", params).fetchall()
    calendarios = con.execute(f"SELECT * FROM campus_calendarios {where}", params).fetchall()
    eventos = con.execute(f"SELECT * FROM campus_eventos {where}", params).fetchall()
    bolsas = con.execute(f"SELECT * FROM campus_bolsas {where}", params).fetchall()
    vestibular = con.execute(f"SELECT * FROM campus_vestibular {where}", params).fetchall()

    cols_cursos = [c[1] for c in con.execute("PRAGMA table_info(campus_cursos)")]
    cols_editais = [c[1] for c in con.execute("PRAGMA table_info(campus_editais)")]
    cols_cal = [c[1] for c in con.execute("PRAGMA table_info(campus_calendarios)")]
    cols_evt = [c[1] for c in con.execute("PRAGMA table_info(campus_eventos)")]
    cols_bol = [c[1] for c in con.execute("PRAGMA table_info(campus_bolsas)")]
    cols_vest = [c[1] for c in con.execute("PRAGMA table_info(campus_vestibular)")]

    return {
        'cursos': [dict(zip(cols_cursos, r)) for r in cursos],
        'editais': [dict(zip(cols_editais, r)) for r in editais],
        'calendarios': [dict(zip(cols_cal, r)) for r in calendarios],
        'eventos': [dict(zip(cols_evt, r)) for r in eventos],
        'bolsas': [dict(zip(cols_bol, r)) for r in bolsas],
        'vestibular': [dict(zip(cols_vest, r)) for r in vestibular],
    }