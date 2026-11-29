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
    atualizado_em TEXT,
    observacao TEXT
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
    atualizado_em TEXT,
    observacao TEXT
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
    atualizado_em TEXT,
    observacao TEXT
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
    atualizado_em TEXT,
    observacao TEXT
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
    atualizado_em TEXT,
    observacao TEXT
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
    atualizado_em TEXT,
    observacao TEXT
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


def _salvar(con, tabela, campos, itens, agora):
    novos = 0
    with con:
        for item in itens:
            d = item.to_dict() if hasattr(item, "to_dict") else dict(item)
            d["atualizado_em"] = agora
            valores = [d.get(c) for c in campos]
            con.execute(
                f"INSERT INTO {tabela} ({','.join(campos)}) VALUES ({','.join('?' for _ in campos)}) "  # noqa: S608  # nosec
                f"ON CONFLICT(id) DO UPDATE SET " + ",".join(f"{c}=excluded.{c}" for c in campos if c != "id"),
                valores,
            )
            novos += 1
    return novos


def salvar_cursos(con, cursos, agora):
    return _salvar(con, "campus_cursos", ["id", "instituicao", "nome", "modalidade", "turno", "grau", "duracao", "vagas", "url_fonte", "atualizado_em", "observacao"], cursos, agora)


def salvar_editais(con, editais, agora):
    return _salvar(con, "campus_editais", ["id", "instituicao", "titulo", "numero", "data_publicacao", "tipo", "url_pdf", "texto_extraido", "atualizado_em", "observacao"], editais, agora)


def salvar_calendarios(con, calendarios, agora):
    return _salvar(con, "campus_calendarios", ["id", "instituicao", "ano", "semestre", "descricao", "url_pdf", "data_inicio", "data_fim", "atualizado_em", "observacao"], calendarios, agora)


def salvar_eventos_campus(con, eventos, agora):
    return _salvar(con, "campus_eventos", ["id", "instituicao", "titulo", "data_inicio", "data_fim", "tipo", "url", "descricao", "local", "atualizado_em", "observacao"], eventos, agora)


def salvar_bolsas(con, bolsas, agora):
    return _salvar(con, "campus_bolsas", ["id", "instituicao", "nome", "tipo", "descricao", "edital_url", "prazo_inscricao", "valor", "requisitos", "atualizado_em", "observacao"], bolsas, agora)


def salvar_vestibular(con, vestibular, agora):
    if not vestibular:
        return 0
    d = vestibular.to_dict() if hasattr(vestibular, "to_dict") else dict(vestibular)
    d["atualizado_em"] = agora
    d["cursos"] = json.dumps(d.get("cursos", []), ensure_ascii=False)
    with con:
        con.execute(
            """INSERT INTO campus_vestibular
            (id, instituicao, edicao, url, inscricoes_inicio, inscricoes_fim, prova_data,
             resultado_data, edital_url, cursos, atualizado_em, observacao)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET edicao=excluded.edicao,url=excluded.url,
            inscricoes_inicio=excluded.inscricoes_inicio,inscricoes_fim=excluded.inscricoes_fim,
            prova_data=excluded.prova_data,resultado_data=excluded.resultado_data,
            edital_url=excluded.edital_url,cursos=excluded.cursos,atualizado_em=excluded.atualizado_em""",
            (
                d["id"], d["instituicao"], d["edicao"], d.get("url"),
                d.get("inscricoes_inicio"), d.get("inscricoes_fim"),
                d.get("prova_data"), d.get("resultado_data"), d.get("edital_url"),
                d["cursos"], d["atualizado_em"], d.get("observacao"),
            ),
        )
    return 1


def carregar_tudo_campus(con: sqlite3.Connection, instituicao: str = None) -> dict:
    where = "WHERE instituicao = ?" if instituicao else ""
    params = (instituicao,) if instituicao else ()
    tabelas = {
        "cursos": "campus_cursos",
        "editais": "campus_editais",
        "calendarios": "campus_calendarios",
        "eventos": "campus_eventos",
        "bolsas": "campus_bolsas",
        "vestibular": "campus_vestibular",
    }
    out = {}
    for chave, tabela in tabelas.items():
        cur = con.execute(f"SELECT * FROM {tabela} {where}", params)  # noqa: S608  # nosec
        cols = [c[0] for c in cur.description]
        out[chave] = [dict(zip(cols, r, strict=False)) for r in cur]
    for chave in ("cursos", "editais", "calendarios", "eventos", "bolsas"):
        for item in out[chave]:
            if "cursos" in item and isinstance(item["cursos"], str):
                try:
                    item["cursos"] = json.loads(item["cursos"])
                except Exception:
                    item["cursos"] = []
    return out