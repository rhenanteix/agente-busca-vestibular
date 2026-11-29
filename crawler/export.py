from .common import *
from .database import *
from .webhook import enviar_webhook_snapshot, enviar_webhook_lista_antiga
# ----------------------------------------------------------------- exportação
def prazos_proximos(con, hoje, dias):
    lim = (hoje + dt.timedelta(days=dias)).isoformat()
    q = """SELECT instituicao,tipo,titulo,inicio,fim,url FROM eventos
           WHERE tipo IN ('inscricao','isencao','matricula') AND fim>=? AND fim<=? AND verificado=1
           ORDER BY fim"""
    return con.execute(q, (hoje.isoformat(), lim)).fetchall()


def exportar(con, hoje, todos=False, dias_alerta=7):
    SAIDA.mkdir(exist_ok=True)
    q = ("SELECT id,escopo,instituicao,tipo,titulo,inicio,fim,url,verificado,obs,"
         "status,confianca,fonte_url,fonte_titulo,trecho,primeira_verificacao,"
         "ultima_verificacao,data_alterada_em,observacao,revisado_em,ativo,"
         "primeira_vez,ultima_vez FROM eventos")
    if not todos:
        q += f" WHERE fim >= '{hoje.isoformat()}'"
    q += " ORDER BY inicio, instituicao"
    cols = ["id","escopo","instituicao","tipo","titulo","inicio","fim","url",
            "verificado","obs","status","confianca","fonte_url","fonte_titulo",
            "trecho","primeira_verificacao","ultima_verificacao","data_alterada_em",
            "observacao","revisado_em","ativo","primeira_vez","ultima_vez"]
    rows = [dict(zip(cols, r)) for r in con.execute(q)]
    for r in rows:
        r["cidade"] = cidade_de(r)
        r["cancelado"] = bool(r["status"] == "cancelado" or not r["ativo"])
        r["atualizado_em"] = r["ultima_verificacao"] or r["ultima_vez"] or ""
    cols = cols + ["cidade","cancelado","atualizado_em"]
    dcols = ["instituicao","tipo","titulo","url","pub","primeira_vez"]
    docs = [dict(zip(dcols, r)) for r in con.execute(
        "SELECT instituicao,tipo,titulo,url,pub,primeira_vez FROM documentos ORDER BY primeira_vez DESC, tipo LIMIT 1500")]
    (SAIDA / "eventos.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    (SAIDA / "documentos.json").write_text(json.dumps(docs, ensure_ascii=False, indent=2), encoding="utf-8")
    for nome, dados, campos in (("eventos.csv", rows, cols), ("documentos.csv", docs, dcols)):
        with (SAIDA / nome).open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=campos)
            w.writeheader()
            w.writerows(dados)
    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Agenda Vale do Ribeira//PT",
           "X-WR-CALNAME:Agenda Vale do Ribeira", "X-WR-TIMEZONE:America/Sao_Paulo"]
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    esc = lambda s: s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")
    for r in rows:
        ini = dt.date.fromisoformat(r["inicio"])
        fim = dt.date.fromisoformat(r["fim"]) + dt.timedelta(days=1)
        uid = hashlib.sha1(f"{r['instituicao']}{r['tipo']}{r['inicio']}{r['fim']}{r['titulo'][:30]}".encode()).hexdigest()[:20]
        resumo = f"[{r['instituicao']}] {r['tipo'].capitalize()}: {r['titulo'][:70]}"
        desc = r["titulo"] + (" | " + r["obs"] if r["obs"] else "") + " | " + (r["url"] or "")
        ics += ["BEGIN:VEVENT", f"UID:{uid}@agenda-vale", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{ini:%Y%m%d}",
                f"DTEND;VALUE=DATE:{fim:%Y%m%d}", f"SUMMARY:{esc(resumo)}", f"DESCRIPTION:{esc(desc)}", "END:VEVENT"]
    ics.append("END:VCALENDAR")
    (SAIDA / "eventos.ics").write_text("\r\n".join(ics), encoding="utf-8")
    pp = prazos_proximos(con, hoje, dias_alerta)
    linhas = [f"⏰ Prazos que fecham nos próximos {dias_alerta} dias ({hoje:%d/%m/%Y}):"] + [
        f"• até {dt.date.fromisoformat(f):%d/%m} [{i}] {t}: {ti[:80]}" for i, t, ti, _, f, _ in pp]
    (SAIDA / "prazos_proximos.txt").write_text("\n".join(linhas) if pp else "Nenhum prazo verificado fechando em breve.",
                                               encoding="utf-8")
    agenda = exportar_agenda(rows)
    painel(rows, docs, hoje)
    return rows, docs, pp


def cidade_de(r):
    if r["instituicao"] in CIDADE_FONTE:
        return CIDADE_FONTE[r["instituicao"]]
    t = norm(r["titulo"])
    for m in MUNICIPIOS:
        if norm(m) in t:
            return m
    return "Todo o Brasil" if r["escopo"] == "nacional" else "Vale do Ribeira"


def exportar_agenda(rows):
    """Arquivo pronto para alimentar a agenda (JSON + CSV com os mesmos campos)."""
    agora = dt.datetime.now().isoformat(timespec="minutes")
    out = []
    for r in rows:
        prev = (r["obs"] or "").startswith("PREVISÃO")
        status = "previsao" if prev else "conferido" if r["verificado"] else "automatico"
        out.append({
            "id": r.get("id") or hashlib.sha1(f"{r['instituicao']}|{r['tipo']}|{r['inicio']}|{r['fim']}|{r['titulo'][:40]}".encode()).hexdigest()[:12],
            "titulo": r["titulo"] if r["verificado"] else (r["titulo"][:120] if r["instituicao"].startswith("Notícias")
                      else f"{TIPO_PT.get(r['tipo'], r['tipo'])} - {r['instituicao']}"),
            "descricao": (r["obs"] if r["verificado"] else r["titulo"]) or "",
            "categoria": TIPO_PT.get(r["tipo"], r["tipo"]),
            "data_inicio": r["inicio"], "data_fim": r["fim"],
            "instituicao": r["instituicao"], "cidade": r["cidade"], "abrangencia": r["escopo"],
            "link": r["url"] or "", "status": status, "atualizado_em": agora,
            "confianca": r.get("confianca", status),
            "fonte_url": r.get("fonte_url", r.get("url", "")),
            "fonte_titulo": r.get("fonte_titulo", r.get("titulo", "")),
            "trecho": r.get("trecho", r.get("titulo", "")),
            "primeira_verificacao": r.get("primeira_verificacao", ""),
            "ultima_verificacao": r.get("ultima_verificacao", ""),
            "data_alterada_em": r.get("data_alterada_em", ""),
            "observacao": r.get("observacao", r.get("obs", "")),
            "revisado_em": r.get("revisado_em", ""),
            "ativo": int(r.get("ativo", 1)),
            "cancelado": int(bool(r.get("status") == "cancelado" or not r.get("ativo", 1))),
        })
    (SAIDA / "agenda_rota_universitaria.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    with (SAIDA / "agenda_rota_universitaria.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()) if out else ["id"])
        w.writeheader()
        w.writerows(out)
    url = os.getenv("WEBHOOK_URL")  # opcional: envia o JSON para o seu sistema
    if url and out:
        token = os.getenv("WEBHOOK_TOKEN")
        if os.getenv("WEBHOOK_STRUCTURED", "0") == "1":
            # Payload estruturado versionado v1 (snapshot), preservando a lista antiga em items.
            enviar_webhook_snapshot(url, token, out)
        else:
            # Formato antigo: lista direta (compatibilidade com integrações existentes).
            enviar_webhook_lista_antiga(url, token, out)
    return out


def painel(rows, docs, hoje):
    tpl = (BASE / "painel_template.html").read_text(encoding="utf-8")
    dados = json.dumps({"hoje": hoje.isoformat(), "eventos": rows, "docs": docs}, ensure_ascii=False).replace("</", "<\\/")
    (SAIDA / "index.html").write_text(tpl.replace("%%DADOS%%", dados), encoding="utf-8")


