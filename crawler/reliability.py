"""Validação e trilha de auditoria sem dependências externas."""
import datetime as dt
import hashlib
import json
import re
from urllib.parse import urlparse

STATUSES = {'conferido', 'previsao', 'automatico', 'desatualizado', 'cancelado', 'alterado'}
TYPES = {'isencao', 'inscricao', 'prova', 'resultado', 'matricula', 'edital', 'academico', 'evento'}

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')

def validate_event(e, today=None, horizon=800):
    today = today or dt.date.today()
    start, end = dt.date.fromisoformat(e['inicio']), dt.date.fromisoformat(e['fim'])
    if end < start:
        raise ValueError('Fim anterior ao início')
    if any(abs((d-today).days) > horizon for d in (start, end)):
        raise ValueError('Data fora da janela de 800 dias')
    if e.get('tipo') not in TYPES or not e.get('instituicao', '').strip():
        raise ValueError('Categoria e instituição são obrigatórias')
    if urlparse(e.get('fonte_url') or e.get('url', '')).scheme not in ('https', 'http'):
        raise ValueError('Fonte HTTP(S) obrigatória')
    if e.get('status', 'automatico') not in STATUSES:
        raise ValueError('Status inválido')

def identity(e):
    # Retira somente as expressões de data, mantendo edição, fase e demais contextos.
    from .dates import RE_RANGE_NUM, RE_RANGE_TXT, RE_SINGLE_NUM, RE_SINGLE_TXT
    title = e['titulo'].lower()
    for pattern in (RE_RANGE_NUM, RE_RANGE_TXT, RE_SINGLE_NUM, RE_SINGLE_TXT):
        title = pattern.sub('<data>', title)
    title = re.sub(r'\s+', ' ', title).strip()
    return hashlib.sha256('|'.join((e['instituicao'], e['tipo'], e['url'], title)).encode()).hexdigest()

def audit(con, event_id, action, before, after, timestamp, actor='crawler'):
    con.execute('INSERT INTO historico(evento_id,acao,antes,depois,criado_em,autor) VALUES(?,?,?,?,?,?)',
                (event_id, action, json.dumps(before, ensure_ascii=False),
                 json.dumps(after, ensure_ascii=False), timestamp, actor))

def record(con, event_id):
    cur = con.execute('SELECT * FROM eventos WHERE id=?', (event_id,))
    row = cur.fetchone()
    return dict(zip([c[0] for c in cur.description], row)) if row else None

def migrate(con):
    fields = {'status': 'TEXT', 'confianca': 'TEXT', 'fonte_url': 'TEXT', 'fonte_titulo': 'TEXT',
              'primeira_verificacao': 'TEXT', 'ultima_verificacao': 'TEXT', 'data_alterada_em': 'TEXT',
              'observacao': "TEXT DEFAULT ''", 'ativo': 'INTEGER DEFAULT 1', 'identidade': 'TEXT',
              'revisado_em': 'TEXT', 'trecho': 'TEXT', 'ano': 'INTEGER'}
    existing = {r[1] for r in con.execute('PRAGMA table_info(eventos)')}
    for name, sql in fields.items():
        if name not in existing:
            con.execute(f'ALTER TABLE eventos ADD COLUMN {name} {sql}')
    con.execute('''CREATE TABLE IF NOT EXISTS historico(
        id INTEGER PRIMARY KEY, evento_id TEXT, acao TEXT, antes TEXT, depois TEXT, criado_em TEXT, autor TEXT)''')
    con.execute('''UPDATE eventos SET status=CASE WHEN obs LIKE 'PREVISÃO%' THEN 'previsao'
        WHEN verificado=1 THEN 'conferido' ELSE 'automatico' END WHERE status IS NULL''')
    con.execute('''UPDATE eventos SET confianca=COALESCE(confianca,status), fonte_url=COALESCE(fonte_url,url),
        fonte_titulo=COALESCE(fonte_titulo,titulo), primeira_verificacao=COALESCE(primeira_verificacao,primeira_vez),
        ultima_verificacao=COALESCE(ultima_verificacao,ultima_vez), trecho=COALESCE(trecho,titulo),
        ano=COALESCE(ano,CAST(substr(inicio,1,4) AS INTEGER)), observacao=COALESCE(NULLIF(observacao,''),obs,'')''')
    for (key,) in con.execute('SELECT id FROM eventos WHERE identidade IS NULL').fetchall():
        con.execute('UPDATE eventos SET identidade=? WHERE id=?', (identity(record(con, key)), key))
    con.execute('CREATE INDEX IF NOT EXISTS eventos_identidade ON eventos(identidade)')
    con.commit()
