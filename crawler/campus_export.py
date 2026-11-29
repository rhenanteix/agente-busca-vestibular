"""Exportação dos dados de campus, com schemas e validação."""
from __future__ import annotations

import csv
import datetime as dt
import json

from .campus_database import carregar_tudo_campus, inicializar_campus_db
from .common import SAIDA, csv_seguro, utc_now

FACULDADES_DIR = SAIDA / "faculdades"

CAMPOS = {
    "cursos": ["id", "instituicao", "nome", "modalidade", "turno", "grau", "duracao", "vagas", "url_fonte", "atualizado_em"],
    "editais": ["id", "instituicao", "titulo", "numero", "data_publicacao", "tipo", "url_pdf", "atualizado_em"],
    "calendarios": ["id", "instituicao", "ano", "semestre", "descricao", "url_pdf", "data_inicio", "data_fim", "atualizado_em"],
    "eventos": ["id", "instituicao", "titulo", "data_inicio", "data_fim", "tipo", "url", "descricao", "local", "atualizado_em"],
    "bolsas": ["id", "instituicao", "nome", "tipo", "descricao", "edital_url", "prazo_inscricao", "valor", "requisitos", "atualizado_em"],
    "vestibular": ["id", "instituicao", "edicao", "url", "inscricoes_inicio", "inscricoes_fim", "prova_data", "resultado_data", "edital_url", "cursos", "atualizado_em"],
}


def _safe_name(inst):
    return inst.lower().replace(" ", "_").replace(".", "").replace("/", "_")


def _json(nome, dados):
    (FACULDADES_DIR / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def _csv(nome, dados):
    chave = nome[:-4]
    campos = CAMPOS.get(chave, list(dados[0].keys()) if dados else ["id"])
    with (FACULDADES_DIR / nome).open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        for linha in dados:
            w.writerow({k: csv_seguro(linha.get(k)) for k in campos})


def exportar_campus(con, hoje, instituicoes: list = None):
    inicializar_campus_db(con)
    FACULDADES_DIR.mkdir(parents=True, exist_ok=True)
    dados = carregar_tudo_campus(con)
    if instituicoes:
        for key in dados:
            dados[key] = [d for d in dados[key] if d.get("instituicao") in instituicoes]

    _json("instituicoes.json", sorted({d["instituicao"] for k in dados for d in dados[k]}))
    for chave, itens in dados.items():
        _json(f"{chave}.json", itens)
        _csv(f"{chave}.csv", itens)

    for inst in sorted({d["instituicao"] for d in dados["cursos"]}):
        inst_dados = {
            "instituicao": inst,
            **{k: [d for d in dados[k] if d["instituicao"] == inst] for k in CAMPOS},
            "atualizado_em": utc_now(),
        }
        safe = _safe_name(inst)
        _json(f"{safe}.json", inst_dados)
        for chave in CAMPOS:
            if inst_dados[chave]:
                _csv(f"{safe}_{chave}.csv", inst_dados[chave])

    _exportar_ics(dados)
    _gerar_indice(dados, hoje)
    _validar()


def _ics_escape(s):
    return str(s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")


def _exportar_ics(dados):
    ics = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Agenda Faculdades Registro//PT",
        "X-WR-CALNAME:Faculdades Registro/SP", "X-WR-TIMEZONE:America/Sao_Paulo",
    ]
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def add(uid, ini, fim, resumo, desc):
        ics.extend([
            "BEGIN:VEVENT", f"UID:{uid}@faculdades-registro", f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ini:%Y%m%d}", f"DTEND;VALUE=DATE:{fim:%Y%m%d}",
            f"SUMMARY:{_ics_escape(resumo)}", f"DESCRIPTION:{_ics_escape(desc)}", "END:VEVENT",
        ])

    for ev in dados["eventos"]:
        try:
            ini = dt.date.fromisoformat(ev["data_inicio"])
            fim = dt.date.fromisoformat(ev.get("data_fim") or ev["data_inicio"]) + dt.timedelta(days=1)
        except Exception as exc:
            print(f"Evento de campus com data inválida ignorado: {type(exc).__name__}")
            continue
        add(ev["id"], ini, fim, f"[{ev['instituicao']}] {ev.get('tipo', 'Evento')}: {ev['titulo'][:70]}",
            f"{ev['titulo']} | {ev.get('url', '')}")
    for cal in dados["calendarios"]:
        if cal.get("data_inicio") and cal.get("data_fim"):
            try:
                ini = dt.date.fromisoformat(cal["data_inicio"])
                fim = dt.date.fromisoformat(cal["data_fim"]) + dt.timedelta(days=1)
            except Exception as exc:
                print(f"Calendário de campus com data inválida ignorado: {type(exc).__name__}")
                continue
            add(cal["id"], ini, fim, f"[{cal['instituicao']}] Calendário {cal['ano']}/{cal['semestre']}",
                f"{cal.get('descricao', '')} | {cal.get('url_pdf', '')}")
    ics.append("END:VCALENDAR")
    (FACULDADES_DIR / "faculdades_registro.ics").write_text("\r\n".join(ics), encoding="utf-8")


def _gerar_indice(dados, hoje):
    partes = [
        "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        "<title>Faculdades Registro/SP</title><style>",
        "body{font:15px/1.45 system-ui,sans-serif;margin:0;padding:20px;background:#f5f5f5;color:#1b1b1b}",
        ".c{max-width:1100px;margin:auto}.i{background:#fff;border-radius:8px;padding:16px;margin:16px 0}",
        "h1,h2{margin-top:0}a{color:#0b6e4f}.m{color:#666;font-size:13px}",
        "</style></head><body><div class='c'>",
        f"<h1>Faculdades de Registro/SP</h1><p class='m'>Atualizado em {hoje:%d/%m/%Y} · "
        "<a href='faculdades_registro.ics'>Calendário (.ics)</a></p>",
    ]
    for inst in sorted({d["instituicao"] for k in dados for d in dados[k]}):
        partes.append(f"<section class='i'><h2>{inst}</h2>")
        cursos = [d for d in dados["cursos"] if d["instituicao"] == inst]
        if cursos:
            partes.append("<ul>" + "".join(f"<li>{c['nome']}</li>" for c in cursos[:30]) + "</ul>")
        editais = [d for d in dados["editais"] if d["instituicao"] == inst]
        if editais:
            partes.append("<h3>Editais</h3><ul>" + "".join(f"<li>{e['titulo'][:120]}</li>" for e in editais[:15]) + "</ul>")
        partes.append("</section>")
    partes.append("</div></body></html>")
    (FACULDADES_DIR / "index.html").write_text("".join(partes), encoding="utf-8")


def _validar():
    for caminho in FACULDADES_DIR.glob("*.json"):
        json.loads(caminho.read_text(encoding="utf-8"))
    for caminho in FACULDADES_DIR.glob("*.csv"):
        with caminho.open(encoding="utf-8-sig") as fh:
            list(csv.DictReader(fh))
    ics = (FACULDADES_DIR / "faculdades_registro.ics").read_text(encoding="utf-8")
    if "BEGIN:VCALENDAR" not in ics or "END:VCALENDAR" not in ics:
        raise ValueError("ICS campus inválido")