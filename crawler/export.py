import csv
import datetime as dt
import json
import os

from .common import (
    BASE,
    CIDADE_FONTE,
    MUNICIPIOS,
    SAIDA,
    TIPO_PT,
    csv_seguro,
    norm,
    safe_json_embed,
    utc_now,
)
from .webhook import enviar_webhook_lista_antiga, enviar_webhook_snapshot


def prazos_proximos(con, hoje, dias):
    lim = (hoje + dt.timedelta(days=dias)).isoformat()
    q = """SELECT instituicao,tipo,titulo,inicio,fim,url FROM eventos
           WHERE tipo IN ('inscricao','isencao','matricula') AND fim>=? AND fim<=?
           AND verificado=1 AND ativo=1 AND status!='cancelado'
           ORDER BY fim"""
    return con.execute(q, (hoje.isoformat(), lim)).fetchall()


def _status_publicacao(r):
    if r.get("status") == "cancelado":
        return "cancelado"
    return "oculto" if not r.get("ativo", 1) else "publicado"


def _situacao_temporal(r, hoje):
    if r.get("situacao_temporal") in ("futuro", "em_andamento", "encerrado", "sem_data"):
        return r["situacao_temporal"]
    if not r.get("inicio"):
        return "sem_data"
    return "encerrado" if r["fim"] < hoje.isoformat() else "futuro"


def exportar(con, hoje, todos=False, dias_alerta=7):
    SAIDA.mkdir(exist_ok=True)
    q = ("SELECT id,escopo,instituicao,tipo,titulo,inicio,fim,url,verificado,obs,"
         "status,confianca,fonte_url,fonte_titulo,trecho,primeira_verificacao,"
         "ultima_verificacao,data_alterada_em,observacao,revisado_em,ativo,"
         "primeira_vez,ultima_vez,publicado,situacao_temporal,evidencia,id_oficial,"
         "edicao,fase,curso,campus FROM eventos")
    if not todos:
        q += f" WHERE fim >= '{hoje.isoformat()}'"
    q += " ORDER BY inicio, instituicao"
    cols = ["id","escopo","instituicao","tipo","titulo","inicio","fim","url",
            "verificado","obs","status","confianca","fonte_url","fonte_titulo",
            "trecho","primeira_verificacao","ultima_verificacao","data_alterada_em",
            "observacao","revisado_em","ativo","primeira_vez","ultima_vez",
            "publicado","situacao_temporal","evidencia","id_oficial","edicao",
            "fase","curso","campus"]
    rows = [dict(zip(cols, r, strict=False)) for r in con.execute(q)]
    for r in rows:
        r["cidade"] = cidade_de(r)
        r["cancelado"] = bool(r["status"] == "cancelado")
        r["situacao_publicacao"] = _status_publicacao(r)
        r["situacao_temporal"] = _situacao_temporal(r, hoje)
        r["atualizado_em"] = r["ultima_verificacao"] or r["ultima_vez"] or ""
        if isinstance(r.get("evidencia"), str):
            try:
                r["evidencia"] = json.loads(r["evidencia"])
            except Exception:
                r["evidencia"] = {}
    cols = cols + ["cidade","cancelado","situacao_publicacao","atualizado_em"]
    dcols = ["instituicao","tipo","titulo","url","pub","primeira_vez"]
    docs = [dict(zip(dcols, r, strict=False)) for r in con.execute(
        "SELECT instituicao,tipo,titulo,url,pub,primeira_vez FROM documentos ORDER BY primeira_vez DESC, tipo LIMIT 1500")]
    _escrever_json("eventos.json", rows)
    _escrever_json("documentos.json", docs)
    for nome, dados, campos in (("eventos.csv", rows, cols), ("documentos.csv", docs, dcols)):
        with (SAIDA / nome).open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=campos)
            w.writeheader()
            for linha in dados:
                w.writerow({k: csv_seguro(v) for k, v in linha.items()})
    _exportar_ics(rows)
    pp = prazos_proximos(con, hoje, dias_alerta)
    linhas = [f"⏰ Prazos que fecham nos próximos {dias_alerta} dias ({hoje:%d/%m/%Y}):"] + [
        f"• até {dt.date.fromisoformat(f):%d/%m} [{i}] {t}: {ti[:80]}" for i, t, ti, _, f, _ in pp]
    (SAIDA / "prazos_proximos.txt").write_text(
        "\n".join(linhas) if pp else "Nenhum prazo verificado fechando em breve.", encoding="utf-8"
    )
    exportar_agenda(rows, con=con)
    painel(rows, docs, hoje)
    _validar_gerados()
    return rows, docs, pp


def _escrever_json(nome, dados):
    (SAIDA / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def cidade_de(r):
    if r["instituicao"] in CIDADE_FONTE:
        return CIDADE_FONTE[r["instituicao"]]
    t = norm(r["titulo"])
    for m in MUNICIPIOS:
        if norm(m) in t:
            return m
    return "Todo o Brasil" if r["escopo"] == "nacional" else "Vale do Ribeira"


def exportar_agenda(rows, con=None):
    """Exporta a agenda preservando status/confiabilidade e IDs persistentes."""
    agora = utc_now()
    out = []
    for r in rows:
        status = r.get("status") or "automatico"
        out.append({
            "id": r.get("id") or "",
            "titulo": r["titulo"] if r["verificado"] else (
                r["titulo"][:120]
                if r["instituicao"].startswith("Notícias")
                else f"{TIPO_PT.get(r['tipo'], r['tipo'])} - {r['instituicao']}"
            ),
            "descricao": (r["obs"] if r["verificado"] else r["titulo"]) or "",
            "categoria": TIPO_PT.get(r["tipo"], r["tipo"]),
            "data_inicio": r["inicio"], "data_fim": r["fim"],
            "instituicao": r["instituicao"], "cidade": r["cidade"], "abrangencia": r["escopo"],
            "link": r["url"] or "", "status": status,
            "atualizado_em": r.get("atualizado_em") or agora,
            "confianca": r.get("confianca") or status,
            "fonte_url": r.get("fonte_url", r.get("url", "")),
            "fonte_titulo": r.get("fonte_titulo", r.get("titulo", "")),
            "trecho": r.get("trecho", r.get("titulo", "")),
            "primeira_verificacao": r.get("primeira_verificacao", ""),
            "ultima_verificacao": r.get("ultima_verificacao", ""),
            "data_alterada_em": r.get("data_alterada_em", ""),
            "observacao": r.get("observacao", r.get("obs", "")),
            "revisado_em": r.get("revisado_em", ""),
            "ativo": int(r.get("ativo", 1)),
            "cancelado": int(bool(r.get("status") == "cancelado")),
            "situacao_publicacao": r.get("situacao_publicacao", "publicado"),
            "situacao_temporal": r.get("situacao_temporal", "futuro"),
            "evidencia": r.get("evidencia", {}),
        })
    _escrever_json("agenda_rota_universitaria.json", out)
    campos = list(out[0].keys()) if out else ["id"]
    with (SAIDA / "agenda_rota_universitaria.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        for linha in out:
            w.writerow({k: csv_seguro(v) for k, v in linha.items()})
    url = os.getenv("WEBHOOK_URL")
    if url:
        token = os.getenv("WEBHOOK_TOKEN")
        if os.getenv("WEBHOOK_STRUCTURED", "0") == "1":
            enviar_webhook_snapshot(url, token, out, con=con)
        else:
            enviar_webhook_lista_antiga(url, token, out, con=con)
    return out


def _ics_escape(s):
    return (
        str(s or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", " ")
    )


def _exportar_ics(rows):
    ics = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Agenda Vale do Ribeira//PT",
        "X-WR-CALNAME:Agenda Vale do Ribeira", "X-WR-TIMEZONE:America/Sao_Paulo",
    ]
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for r in rows:
        if r.get("situacao_publicacao") == "oculto":
            continue
        ini = dt.date.fromisoformat(r["inicio"])
        fim = dt.date.fromisoformat(r["fim"]) + dt.timedelta(days=1)
        uid = f"{r['id']}@agenda-vale"
        resumo = f"[{r['instituicao']}] {r['tipo'].capitalize()}: {r['titulo'][:70]}"
        desc = r["titulo"] + (" | " + r["obs"] if r["obs"] else "") + " | " + (r["url"] or "")
        ics += [
            "BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ini:%Y%m%d}", f"DTEND;VALUE=DATE:{fim:%Y%m%d}",
            f"SUMMARY:{_ics_escape(resumo)}", f"DESCRIPTION:{_ics_escape(desc)}",
            f"STATUS:{'CANCELLED' if r.get('cancelado') else 'CONFIRMED'}",
            "END:VEVENT",
        ]
    ics.append("END:VCALENDAR")
    (SAIDA / "eventos.ics").write_text("\r\n".join(ics), encoding="utf-8")


def painel(rows, docs, hoje):
    tpl = (BASE / "painel_template.html").read_text(encoding="utf-8")
    dados = safe_json_embed({"hoje": hoje.isoformat(), "eventos": rows, "docs": docs})
    agenda = SAIDA / "agenda"
    agenda.mkdir(parents=True, exist_ok=True)
    (agenda / "index.html").write_text(tpl.replace("%%DADOS%%", dados), encoding="utf-8")


def _validar_gerados():
    obrigatorios = ("eventos.json", "documentos.json", "agenda_rota_universitaria.json")
    for nome in obrigatorios:
        json.loads((SAIDA / nome).read_text(encoding="utf-8"))
    for nome in ("eventos.csv", "documentos.csv", "agenda_rota_universitaria.csv"):
        with (SAIDA / nome).open(encoding="utf-8-sig") as fh:
            if not next(csv.reader(fh), None):
                raise ValueError(f"CSV vazio: {nome}")
    ics = (SAIDA / "eventos.ics").read_text(encoding="utf-8")
    if "BEGIN:VCALENDAR" not in ics or "END:VCALENDAR" not in ics:
        raise ValueError("ICS inválido")

if __name__ == "__main__":
    _validar_gerados()
    print("Artefatos validados.")
