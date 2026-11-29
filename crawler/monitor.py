"""Execuções e saúde persistente das fontes."""
import datetime as dt
import json
from .reliability import now

def setup(con):
    con.executescript('''CREATE TABLE IF NOT EXISTS execucoes (
      id INTEGER PRIMARY KEY, inicio TEXT, fim TEXT, duracao REAL, status TEXT,
      eventos INTEGER DEFAULT 0, novidades INTEGER DEFAULT 0, links INTEGER DEFAULT 0, falhas INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS fontes_estado (
      url TEXT PRIMARY KEY, nome TEXT, status TEXT, ultimo_sucesso TEXT, ultima_falha TEXT,
      falhas_consecutivas INTEGER DEFAULT 0, erro TEXT, atualizado_em TEXT, falha_maxima INTEGER DEFAULT 3);
    CREATE TABLE IF NOT EXISTS fontes_execucoes (
      id INTEGER PRIMARY KEY, execucao_id INTEGER, url TEXT, inicio TEXT, fim TEXT, duracao REAL,
      status TEXT, eventos INTEGER, novidades INTEGER, links INTEGER, falhas INTEGER, erro TEXT);''')

def start(con):
    setup(con)
    with con:
        return con.execute("INSERT INTO execucoes(inicio,status) VALUES(?,'EXECUTANDO')",(now(),)).lastrowid

def due(con,f):
    row=con.execute('SELECT atualizado_em FROM fontes_estado WHERE url=?',(f['url'],)).fetchone()
    return not row or (dt.datetime.fromisoformat(now())-dt.datetime.fromisoformat(row[0])).total_seconds() >= f.get('intervalo_coleta_horas',0)*3600

def error_status(error):
    import requests
    if isinstance(error,requests.exceptions.SSLError): return 'SSL'
    if isinstance(error,requests.exceptions.Timeout): return 'TIMEOUT'
    text=str(error)
    for name in ('BLOQUEADO POR ROBOTS','HTML NÃO RECONHECIDO','PDF SEM TEXTO'):
        if name in text: return name
    return 'ERRO'

def source(con,run,f,begin,events=0,news=0,links=0,error=None):
    stamp=now(); status=error_status(error) if error else ('OK' if news else 'SEM NOVIDADES')
    message=(type(error).__name__+': '+str(error))[:250] if error else ''
    with con:
        con.execute('''INSERT INTO fontes_estado(url,nome,status,ultimo_sucesso,ultima_falha,falhas_consecutivas,erro,atualizado_em,falha_maxima)
         VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET status=excluded.status,
         ultimo_sucesso=COALESCE(excluded.ultimo_sucesso,fontes_estado.ultimo_sucesso),
         ultima_falha=COALESCE(excluded.ultima_falha,fontes_estado.ultima_falha),
         falhas_consecutivas=CASE WHEN excluded.ultima_falha IS NULL THEN 0 ELSE fontes_estado.falhas_consecutivas+1 END,
         erro=excluded.erro,atualizado_em=excluded.atualizado_em,falha_maxima=excluded.falha_maxima''',
         (f['url'],f['nome'],status,None if error else stamp,stamp if error else None,int(error is not None),message,stamp,f.get('falha_maxima',3)))
        con.execute('INSERT INTO fontes_execucoes(execucao_id,url,inicio,fim,duracao,status,eventos,novidades,links,falhas,erro) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                    (run,f['url'],begin,stamp,(dt.datetime.fromisoformat(stamp)-dt.datetime.fromisoformat(begin)).total_seconds(),status,events,news,links,int(error is not None),message))

def finish(con,run,output):
    stamp=now()
    with con:
        begin=con.execute('SELECT inicio FROM execucoes WHERE id=?',(run,)).fetchone()[0]
        counts=con.execute('SELECT COALESCE(SUM(eventos),0),COALESCE(SUM(novidades),0),COALESCE(SUM(links),0),COALESCE(SUM(falhas),0) FROM fontes_execucoes WHERE execucao_id=?',(run,)).fetchone()
        con.execute('UPDATE execucoes SET fim=?,duracao=?,status=?,eventos=?,novidades=?,links=?,falhas=? WHERE id=?',
          (stamp,(dt.datetime.fromisoformat(stamp)-dt.datetime.fromisoformat(begin)).total_seconds(),'PARCIAL' if counts[3] else 'OK',*counts,run))
    cur=con.execute('SELECT * FROM fontes_estado ORDER BY nome,url')
    rows=[dict(zip([c[0] for c in cur.description],r)) for r in cur]
    output.mkdir(exist_ok=True)
    (output/'fontes.json').write_text(json.dumps({'atualizado_em':stamp,'fontes':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'fontes.txt').write_text('\n'.join(f"{r['status']} | {r['nome']} | {r['url']} | {r['erro']}" for r in rows),encoding='utf-8')
    for r in rows:
        if r['falhas_consecutivas'] >= max(1,r['falha_maxima']):
            print(f"::warning::Fonte com {r['falhas_consecutivas']} falhas consecutivas: {r['nome']} ({r['status']})")
