import sqlite3
import time
from datetime import datetime, timedelta
from .common import DB_PATH
from .campus_database import inicializar_campus_db
from .monitor import start, finish, source, error_status


def verificar_saude_campus(con: sqlite3.Connection = None) -> dict:
    if con is None:
        con = sqlite3.connect(DB_PATH)

    inicializar_campus_db(con)

    tabelas = [
        'campus_cursos',
        'campus_editais',
        'campus_calendarios',
        'campus_eventos',
        'campus_bolsas',
        'campus_vestibular',
    ]

    relatorio = {
        'timestamp': datetime.now().isoformat(timespec='seconds'),
        'tabelas': {},
        'instituicoes': {},
        'alertas': [],
    }

    for tabela in tabelas:
        count = con.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
        relatorio['tabelas'][tabela] = count

    insts = con.execute("""
        SELECT instituicao, COUNT(*) as total
        FROM (
            SELECT instituicao FROM campus_cursos
            UNION ALL SELECT instituicao FROM campus_editais
            UNION ALL SELECT instituicao FROM campus_calendarios
            UNION ALL SELECT instituicao FROM campus_eventos
            UNION ALL SELECT instituicao FROM campus_bolsas
            UNION ALL SELECT instituicao FROM campus_vestibular
        )
        GROUP BY instituicao
    """).fetchall()

    for inst, total in insts:
        relatorio['instituicoes'][inst] = total

    for inst in relatorio['instituicoes']:
        ult_curso = con.execute(
            "SELECT MAX(atualizado_em) FROM campus_cursos WHERE instituicao = ?", (inst,)
        ).fetchone()[0]
        ult_edital = con.execute(
            "SELECT MAX(atualizado_em) FROM campus_editais WHERE instituicao = ?", (inst,)
        ).fetchone()[0]

        if ult_curso:
            try:
                dt_ult = datetime.fromisoformat(ult_curso.replace('Z', '+00:00'))
                if datetime.now() - dt_ult > timedelta(days=7):
                    relatorio['alertas'].append({
                        'instituicao': inst,
                        'tipo': 'dados_desatualizados',
                        'mensagem': f'Cursos não atualizados há mais de 7 dias (última: {ult_curso})',
                    })
            except Exception:
                pass

    return relatorio


def monitorar_fontes_campus(con: sqlite3.Connection, resultados: list) -> dict:
    run = start(con)
    agora = datetime.now().isoformat(timespec='seconds')

    resumo = {
        'run_id': run,
        'timestamp': agora,
        'fontes': [],
        'total_eventos': 0,
        'total_editais': 0,
        'erros': 0,
    }

    for r in resultados:
        nome = r.get('fonte', 'Desconhecida')
        eventos = r.get('eventos', 0)
        editais = r.get('editais', 0)
        erro = r.get('erro')

        resumo['fontes'].append({
            'nome': nome,
            'eventos': eventos,
            'editais': editais,
            'erro': str(erro) if erro else None,
        })
        resumo['total_eventos'] += eventos
        resumo['total_editais'] += editais
        if erro:
            resumo['erros'] += 1

        source(con, run, {'nome': nome}, time.time(), events=eventos, news=0, links=editais, error=erro)

    finish(con, run, None)
    return resumo


def gerar_relatorio_monitor(con: sqlite3.Connection, dias: int = 7) -> dict:
    if con is None:
        con = sqlite3.connect(DB_PATH)

    desde = (datetime.now() - timedelta(days=dias)).isoformat()

    execucoes = con.execute("""
        SELECT id, inicio, fim, status, fontes_processadas, eventos_coletados, links_coletados, erros
        FROM monitor_runs
        WHERE inicio >= ?
        ORDER BY inicio DESC
    """, (desde,)).fetchall()

    cols = [c[0] for c in con.execute("PRAGMA table_info(monitor_runs)")]
    runs = [dict(zip(cols, r)) for r in execucoes]

    total_runs = len(runs)
    runs_com_erro = sum(1 for r in runs if r.get('erros', 0) > 0)
    total_eventos = sum(r.get('eventos_coletados', 0) for r in runs)
    total_links = sum(r.get('links_coletados', 0) for r in runs)

    por_fonte = con.execute("""
        SELECT fonte_nome, COUNT(*) as execucoes,
               SUM(eventos) as total_eventos,
               SUM(links) as total_links,
               SUM(CASE WHEN erro IS NOT NULL THEN 1 ELSE 0 END) as erros
        FROM monitor_sources
        WHERE inicio >= ?
        GROUP BY fonte_nome
    """, (desde,)).fetchall()

    cols_fonte = [c[0] for c in con.execute("PRAGMA table_info(monitor_sources)")]
    fontes = [dict(zip(cols_fonte, r)) for r in por_fonte]

    return {
        'periodo_dias': dias,
        'total_execucoes': total_runs,
        'execucoes_com_erro': runs_com_erro,
        'total_eventos_coletados': total_eventos,
        'total_links_coletados': total_links,
        'por_fonte': fontes,
        'execucoes_recentes': runs[:10],
    }