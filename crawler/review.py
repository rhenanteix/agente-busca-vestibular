"""Revisão local: python -m crawler.review --help."""
import argparse
import json
from .database import conectar
from .reliability import audit, record, now, validate_event

def review(con, event_id, action, observation='', institution=None, start=None, end=None, source=None):
    before = record(con,event_id)
    if not before:
        raise ValueError('Evento inexistente')
    after = dict(before)
    if institution is not None: after['instituicao'] = institution
    if start: after['inicio'] = start
    if end: after['fim'] = end
    if source: after['fonte_url'] = after['url'] = source
    stamp = now()
    statuses = {'confirmar':'conferido','alterar':'alterado','cancelar':'cancelado','ocultar':before['status']}
    after.update(status=statuses[action], observacao=observation, obs=observation, revisado_em=stamp)
    after['confianca'] = after['status']
    after['verificado'] = int(action=='confirmar')
    if action in ('confirmar','cancelar') and not observation.strip():
        raise ValueError('Informe a evidência oficial em --observacao')
    if action=='ocultar': after['ativo']=0
    if (before['inicio'],before['fim']) != (after['inicio'],after['fim']): after['data_alterada_em']=stamp
    validate_event(after, horizon=36500)
    with con:
        cols = [k for k in after if k!='id']
        con.execute('UPDATE eventos SET '+','.join(k+'=?' for k in cols)+' WHERE id=?', [after[k] for k in cols]+[event_id])
        audit(con,event_id,action,before,after,stamp,'revisor local')
    return after

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db');p.add_argument('acao',choices=['listar','historico','confirmar','alterar','cancelar','ocultar'])
    p.add_argument('id',nargs='?')
    for opt in ('observacao','instituicao','inicio','fim','fonte'): p.add_argument('--'+opt)
    a=p.parse_args()
    with conectar(a.db) as con:
        if a.acao=='listar':
            result=[record(con,r[0]) for r in con.execute("SELECT id FROM eventos WHERE ativo=1 AND status IN ('automatico','previsao','alterado')")]
        elif a.acao=='historico':
            result=con.execute('SELECT * FROM historico WHERE evento_id=? ORDER BY id',(a.id,)).fetchall()
        else:
            result=review(con,a.id,a.acao,a.observacao or '',a.instituicao,a.inicio,a.fim,a.fonte)
        print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
