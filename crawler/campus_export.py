import json
import csv
import datetime as dt
import hashlib
from pathlib import Path
from .common import BASE, SAIDA
from .campus_database import carregar_tudo_campus, inicializar_campus_db


FACULDADES_DIR = SAIDA / "faculdades"


def exportar_campus(con, hoje, instituicoes: list = None):
    FACULDADES_DIR.mkdir(parents=True, exist_ok=True)

    dados = carregar_tudo_campus(con)

    if instituicoes:
        for key in dados:
            dados[key] = [d for d in dados[key] if d.get('instituicao') in instituicoes]

    for inst in set(d['instituicao'] for d in dados['cursos']):
        inst_dados = {
            'instituicao': inst,
            'cursos': [d for d in dados['cursos'] if d['instituicao'] == inst],
            'editais': [d for d in dados['editais'] if d['instituicao'] == inst],
            'calendarios': [d for d in dados['calendarios'] if d['instituicao'] == inst],
            'eventos': [d for d in dados['eventos'] if d['instituicao'] == inst],
            'bolsas': [d for d in dados['bolsas'] if d['instituicao'] == inst],
            'vestibular': [d for d in dados['vestibular'] if d['instituicao'] == inst],
            'atualizado_em': dt.datetime.now().isoformat(timespec='seconds'),
        }

        safe_name = inst.lower().replace(" ", "_").replace(".", "").replace("/", "_")

        (FACULDADES_DIR / f"{safe_name}.json").write_text(
            json.dumps(inst_dados, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        _exportar_csv_instituicao(FACULDADES_DIR, safe_name, inst_dados)

    _exportar_ics_campus(FACULDADES_DIR, dados)
    _gerar_indice_html(FACULDADES_DIR, dados, hoje)


def _exportar_csv_instituicao(dir_path: Path, safe_name: str, dados: dict):
    if dados['cursos']:
        with (dir_path / f"{safe_name}_cursos.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(dados['cursos'][0].keys()))
            w.writeheader()
            w.writerows(dados['cursos'])

    if dados['editais']:
        with (dir_path / f"{safe_name}_editais.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(dados['editais'][0].keys()))
            w.writeheader()
            w.writerows(dados['editais'])

    if dados['calendarios']:
        with (dir_path / f"{safe_name}_calendarios.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(dados['calendarios'][0].keys()))
            w.writeheader()
            w.writerows(dados['calendarios'])

    if dados['eventos']:
        with (dir_path / f"{safe_name}_eventos.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(dados['eventos'][0].keys()))
            w.writeheader()
            w.writerows(dados['eventos'])

    if dados['bolsas']:
        with (dir_path / f"{safe_name}_bolsas.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(dados['bolsas'][0].keys()))
            w.writeheader()
            w.writerows(dados['bolsas'])

    if dados['vestibular']:
        with (dir_path / f"{safe_name}_vestibular.csv").open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(dados['vestibular'][0].keys()))
            w.writeheader()
            w.writerows(dados['vestibular'])


def _exportar_ics_campus(dir_path: Path, dados: dict):
    ics = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Agenda Faculdades Registro//PT",
        "X-WR-CALNAME:Faculdades Registro/SP",
        "X-WR-TIMEZONE:America/Sao_Paulo",
    ]
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    esc = lambda s: s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")

    for ev in dados['eventos']:
        try:
            ini = dt.date.fromisoformat(ev["data_inicio"])
            fim = dt.date.fromisoformat(ev.get("data_fim", ev["data_inicio"])) + dt.timedelta(days=1)
        except Exception:
            continue

        uid = hashlib.sha1(f"{ev['instituicao']}{ev['titulo']}{ev['data_inicio']}".encode()).hexdigest()[:20]
        resumo = f"[{ev['instituicao']}] {ev.get('tipo', 'Evento').capitalize()}: {ev['titulo'][:70]}"
        desc = f"{ev['titulo']} | {ev.get('url', '')}"

        ics += [
            "BEGIN:VEVENT",
            f"UID:{uid}@faculdades-registro",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ini:%Y%m%d}",
            f"DTEND;VALUE=DATE:{fim:%Y%m%d}",
            f"SUMMARY:{esc(resumo)}",
            f"DESCRIPTION:{esc(desc)}",
            "END:VEVENT",
        ]

    for cal in dados['calendarios']:
        if cal.get('data_inicio') and cal.get('data_fim'):
            try:
                ini = dt.date.fromisoformat(cal["data_inicio"])
                fim = dt.date.fromisoformat(cal["data_fim"]) + dt.timedelta(days=1)
            except Exception:
                continue

            uid = hashlib.sha1(f"{cal['instituicao']}Calendario{cal['ano']}{cal['semestre']}".encode()).hexdigest()[:20]
            resumo = f"[{cal['instituicao']}] Calendário Acadêmico {cal['ano']}/{cal['semestre']}"
            desc = f"{cal.get('descricao', '')} | {cal.get('url_pdf', '')}"

            ics += [
                "BEGIN:VEVENT",
                f"UID:{uid}@faculdades-registro",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{ini:%Y%m%d}",
                f"DTEND;VALUE=DATE:{fim:%Y%m%d}",
                f"SUMMARY:{esc(resumo)}",
                f"DESCRIPTION:{esc(desc)}",
                "END:VEVENT",
            ]

    ics.append("END:VCALENDAR")
    (dir_path / "faculdades_registro.ics").write_text("\r\n".join(ics), encoding="utf-8")


def _gerar_indice_html(dir_path: Path, dados: dict, hoje):
    tpl = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Faculdades Registro/SP - Agenda Unificada</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { color: #1a1a2e; }
        .instituicao { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .instituicao h2 { margin-top: 0; color: #1a1a2e; border-bottom: 2px solid #e94560; padding-bottom: 10px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; }
        .card { background: #fafafa; border: 1px solid #eee; border-radius: 6px; padding: 16px; }
        .card h3 { margin: 0 0 12px; font-size: 1rem; color: #333; }
        .card ul { margin: 0; padding-left: 20px; }
        .card li { margin: 6px 0; font-size: 0.9rem; }
        .card a { color: #e94560; text-decoration: none; }
        .card a:hover { text-decoration: underline; }
        .badge { display: inline-block; background: #e94560; color: white; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; margin-left: 8px; }
        .meta { color: #666; font-size: 0.85rem; margin-top: 16px; }
        .downloads { margin-top: 12px; }
        .downloads a { display: inline-block; margin-right: 12px; padding: 6px 12px; background: #1a1a2e; color: white; border-radius: 4px; text-decoration: none; font-size: 0.85rem; }
        .downloads a:hover { background: #e94560; }
        .empty { color: #999; font-style: italic; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🏫 Faculdades de Registro/SP - Informações Unificadas</h1>
        <p class="meta">Atualizado em {{hoje}} | <a href="faculdades_registro.ics">📅 Calendário (.ics)</a></p>

        {% for inst, inst_dados in instituicoes.items() %}
        <div class="instituicao">
            <h2>{{inst}} <span class="badge">{{inst_dados.cursos|length}} cursos</span></h2>

            <div class="grid">
                <div class="card">
                    <h3>🎓 Cursos ({{inst_dados.cursos|length}})</h3>
                    {% if inst_dados.cursos %}
                        <ul>
                        {% for c in inst_dados.cursos %}
                            <li>{{c.nome}} <small>({{c.modalidade}}, {{c.grau}})</small></li>
                        {% endfor %}
                        </ul>
                    {% else %}
                        <p class="empty">Nenhum curso cadastrado</p>
                    {% endif %}
                </div>

                <div class="card">
                    <h3>📅 Vestibular</h3>
                    {% if inst_dados.vestibular %}
                        {% for v in inst_dados.vestibular %}
                            <p><strong>{{v.edicao}}</strong></p>
                            {% if v.inscricoes_inicio %}<p>Inscrições: {{v.inscricoes_inicio}} a {{v.inscricoes_fim}}</p>{% endif %}
                            {% if v.prova_data %}<p>Prova: {{v.prova_data}}</p>{% endif %}
                            {% if v.edital_url %}<p><a href="{{v.edital_url}}" target="_blank">Edital</a></p>{% endif %}
                        {% endfor %}
                    {% else %}
                        <p class="empty">Informações não disponíveis</p>
                    {% endif %}
                </div>

                <div class="card">
                    <h3>📚 Calendários ({{inst_dados.calendarios|length}})</h3>
                    {% if inst_dados.calendarios %}
                        <ul>
                        {% for c in inst_dados.calendarios %}
                            <li>{{c.ano}}/{{c.semestre}} {% if c.url_pdf %}<a href="{{c.url_pdf}}" target="_blank">PDF</a>{% endif %}</li>
                        {% endfor %}
                        </ul>
                    {% else %}
                        <p class="empty">Nenhum calendário</p>
                    {% endif %}
                </div>

                <div class="card">
                    <h3>📋 Editais ({{inst_dados.editais|length}})</h3>
                    {% if inst_dados.editais %}
                        <ul>
                        {% for e in inst_dados.editais[:10] %}
                            <li>{{e.titulo[:80]}}{% if e.url_pdf %} <a href="{{e.url_pdf}}" target="_blank">PDF</a>{% endif %}</li>
                        {% endfor %}
                        {% if inst_dados.editais|length > 10 %}<li>... e mais {{inst_dados.editais|length - 10}}</li>{% endif %}
                        </ul>
                    {% else %}
                        <p class="empty">Nenhum edital</p>
                    {% endif %}
                </div>

                <div class="card">
                    <h3>🎪 Eventos/Comunicados ({{inst_dados.eventos|length}})</h3>
                    {% if inst_dados.eventos %}
                        <ul>
                        {% for e in inst_dados.eventos[:10] %}
                            <li>{{e.data_inicio}} - {{e.titulo[:80]}}{% if e.url %} <a href="{{e.url}}" target="_blank">Ver</a>{% endif %}</li>
                        {% endfor %}
                        {% if inst_dados.eventos|length > 10 %}<li>... e mais {{inst_dados.eventos|length - 10}}</li>{% endif %}
                        </ul>
                    {% else %}
                        <p class="empty">Nenhum evento</p>
                    {% endif %}
                </div>

                <div class="card">
                    <h3>💰 Bolsas/Auxílios ({{inst_dados.bolsas|length}})</h3>
                    {% if inst_dados.bolsas %}
                        <ul>
                        {% for b in inst_dados.bolsas %}
                            <li>{{b.nome}} ({{b.tipo}}){% if b.edital_url %} <a href="{{b.edital_url}}" target="_blank">Detalhes</a>{% endif %}</li>
                        {% endfor %}
                        </ul>
                    {% else %}
                        <p class="empty">Nenhuma bolsa/auxílio</p>
                    {% endif %}
                </div>
            </div>

            <div class="downloads">
                <a href="{{inst|lower|replace(' ', '_')|replace('.', '')|replace('/', '_')}}.json">📄 JSON</a>
                <a href="{{inst|lower|replace(' ', '_')|replace('.', '')|replace('/', '_')}}_cursos.csv">📊 Cursos CSV</a>
                <a href="{{inst|lower|replace(' ', '_')|replace('.', '')|replace('/', '_')}}_editais.csv">📋 Editais CSV</a>
                <a href="{{inst|lower|replace(' ', '_')|replace('.', '')|replace('/', '_')}}_calendarios.csv">📅 Calendários CSV</a>
                <a href="{{inst|lower|replace(' ', '_')|replace('.', '')|replace('/', '_')}}_eventos.csv">🎪 Eventos CSV</a>
            </div>
        </div>
        {% endfor %}
    </div>
</body>
</html>"""

    from jinja2 import Template
    template = Template(tpl)

    instituicoes = {}
    for d in dados['cursos']:
        inst = d['instituicao']
        if inst not in instituicoes:
            instituicoes[inst] = {
                'cursos': [],
                'editais': [],
                'calendarios': [],
                'eventos': [],
                'bolsas': [],
                'vestibular': [],
            }
        instituicoes[inst]['cursos'].append(d)

    for d in dados['editais']:
        inst = d['instituicao']
        if inst in instituicoes:
            instituicoes[inst]['editais'].append(d)

    for d in dados['calendarios']:
        inst = d['instituicao']
        if inst in instituicoes:
            instituicoes[inst]['calendarios'].append(d)

    for d in dados['eventos']:
        inst = d['instituicao']
        if inst in instituicoes:
            instituicoes[inst]['eventos'].append(d)

    for d in dados['bolsas']:
        inst = d['instituicao']
        if inst in instituicoes:
            instituicoes[inst]['bolsas'].append(d)

    for d in dados['vestibular']:
        inst = d['instituicao']
        if inst in instituicoes:
            instituicoes[inst]['vestibular'].append(d)

    html = template.render(
        hoje=hoje.strftime("%d/%m/%Y"),
        instituicoes=instituicoes,
    )
    (dir_path / "index.html").write_text(html, encoding="utf-8")