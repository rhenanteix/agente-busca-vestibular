import json
import csv
import sqlite3
from pathlib import Path
from datetime import datetime
from .common import BASE, DB_PATH
from .campus_database import inicializar_campus_db, carregar_tudo_campus


REVIEW_DIR = BASE / "revisao_campus"
REVIEW_DIR.mkdir(exist_ok=True)


def gerar_planilha_revisao(con: sqlite3.Connection, instituicao: str = None):
    dados = carregar_tudo_campus(con, instituicao)

    for inst, inst_dados in agrupar_por_instituicao(dados).items():
        safe_name = inst.lower().replace(" ", "_").replace(".", "").replace("/", "_")
        csv_path = REVIEW_DIR / f"revisao_{safe_name}.csv"

        rows = []
        for c in inst_dados['cursos']:
            rows.append({
                'tipo_registro': 'curso',
                'id': c['id'],
                'instituicao': c['instituicao'],
                'titulo': c['nome'],
                'detalhes': f"{c.get('modalidade','')} | {c.get('grau','')} | {c.get('turno','')} | {c.get('duracao','')} | {c.get('vagas','')}",
                'url_fonte': c.get('url_fonte', ''),
                'status_atual': 'automatico',
                'status_novo': '',
                'observacao': '',
                'revisor': '',
                'data_revisao': '',
            })

        for e in inst_dados['editais']:
            rows.append({
                'tipo_registro': 'edital',
                'id': e['id'],
                'instituicao': e['instituicao'],
                'titulo': e['titulo'],
                'detalhes': f"Nº: {e.get('numero','')} | Data: {e.get('data_publicacao','')} | Tipo: {e.get('tipo','')}",
                'url_fonte': e.get('url_pdf', ''),
                'status_atual': 'automatico',
                'status_novo': '',
                'observacao': '',
                'revisor': '',
                'data_revisao': '',
            })

        for c in inst_dados['calendarios']:
            rows.append({
                'tipo_registro': 'calendario',
                'id': c['id'],
                'instituicao': c['instituicao'],
                'titulo': f"Calendário {c['ano']}/{c['semestre']}",
                'detalhes': c.get('descricao', ''),
                'url_fonte': c.get('url_pdf', ''),
                'status_atual': 'automatico',
                'status_novo': '',
                'observacao': '',
                'revisor': '',
                'data_revisao': '',
            })

        for ev in inst_dados['eventos']:
            rows.append({
                'tipo_registro': 'evento',
                'id': ev['id'],
                'instituicao': ev['instituicao'],
                'titulo': ev['titulo'],
                'detalhes': f"{ev.get('data_inicio','')} a {ev.get('data_fim','')} | Tipo: {ev.get('tipo','')}",
                'url_fonte': ev.get('url', ''),
                'status_atual': 'automatico',
                'status_novo': '',
                'observacao': '',
                'revisor': '',
                'data_revisao': '',
            })

        for b in inst_dados['bolsas']:
            rows.append({
                'tipo_registro': 'bolsa',
                'id': b['id'],
                'instituicao': b['instituicao'],
                'titulo': b['nome'],
                'detalhes': f"Tipo: {b.get('tipo','')} | Prazo: {b.get('prazo_inscricao','')} | Valor: {b.get('valor','')}",
                'url_fonte': b.get('edital_url', ''),
                'status_atual': 'automatico',
                'status_novo': '',
                'observacao': '',
                'revisor': '',
                'data_revisao': '',
            })

        for v in inst_dados['vestibular']:
            rows.append({
                'tipo_registro': 'vestibular',
                'id': v['id'],
                'instituicao': v['instituicao'],
                'titulo': v['edicao'],
                'detalhes': f"Inscrições: {v.get('inscricoes_inicio','')} a {v.get('inscricoes_fim','')} | Prova: {v.get('prova_data','')}",
                'url_fonte': v.get('url', ''),
                'status_atual': 'automatico',
                'status_novo': '',
                'observacao': '',
                'revisor': '',
                'data_revisao': '',
            })

        if rows:
            with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            print(f"Planilha de revisão gerada: {csv_path} ({len(rows)} itens)")

    return REVIEW_DIR


def agrupar_por_instituicao(dados: dict) -> dict:
    insts = {}
    for key in ['cursos', 'editais', 'calendarios', 'eventos', 'bolsas', 'vestibular']:
        for item in dados.get(key, []):
            inst = item['instituicao']
            if inst not in insts:
                insts[inst] = {k: [] for k in ['cursos', 'editais', 'calendarios', 'eventos', 'bolsas', 'vestibular']}
            insts[inst][key].append(item)
    return insts


def aplicar_revisao(con: sqlite3.Connection, csv_path: Path):
    with csv_path.open(encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    agora = datetime.now().isoformat(timespec="seconds")
    atualizados = 0

    with con:
        for row in rows:
            if not row.get('status_novo') or row['status_novo'] == row['status_atual']:
                continue

            table_map = {
                'curso': 'campus_cursos',
                'edital': 'campus_editais',
                'calendario': 'campus_calendarios',
                'evento': 'campus_eventos',
                'bolsa': 'campus_bolsas',
                'vestibular': 'campus_vestibular',
            }
            table = table_map.get(row['tipo_registro'])
            if not table:
                continue

            con.execute(f"""
                UPDATE {table}
                SET atualizado_em = ?, observacao = ?
                WHERE id = ?
            """, (agora, row.get('observacao', ''), row['id']))
            atualizados += 1

    print(f"Revisão aplicada: {atualizados} registros atualizados")
    return atualizados


def listar_pendentes(con: sqlite3.Connection, instituicao: str = None) -> list:
    dados = carregar_tudo_campus(con, instituicao)
    pendentes = []

    for inst, inst_dados in agrupar_por_instituicao(dados).items():
        for key in ['cursos', 'editais', 'calendarios', 'eventos', 'bolsas', 'vestibular']:
            for item in inst_dados[key]:
                pendentes.append({
                    'instituicao': inst,
                    'tipo': key[:-1] if key.endswith('s') else key,
                    'id': item['id'],
                    'titulo': item.get('nome') or item.get('titulo') or item.get('edicao') or 'N/A',
                    'url': item.get('url_fonte') or item.get('url_pdf') or item.get('url') or item.get('edital_url') or '',
                })

    return pendentes