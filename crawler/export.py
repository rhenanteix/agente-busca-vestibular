from .common import *
from .database import *
# ----------------------------------------------------------------- exportação
def prazos_proximos(con, hoje, dias):
    lim = (hoje + dt.timedelta(days=dias)).isoformat()
    q = """SELECT instituicao,tipo,titulo,inicio,fim,url FROM eventos
           WHERE tipo IN ('inscricao','isencao','matricula') AND fim>=? AND fim<=? AND verificado=1
           ORDER BY fim"""
    return con.execute(q, (hoje.isoformat(), lim)).fetchall()


def exportar(con, hoje, todos=False, dias_alerta=7):
    SAIDA.mkdir(exist_ok=True)
    q = "SELECT escopo,instituicao,tipo,titulo,inicio,fim,url,verificado,obs FROM eventos"
    if not todos:
        q += f" WHERE fim >= '{hoje.isoformat()}'"
    q += " ORDER BY inicio, instituicao"
    cols = ["escopo", "instituicao", "tipo", "titulo", "inicio", "fim", "url", "verificado", "obs"]
    rows = [dict(zip(cols, r)) for r in con.execute(q)]
    for r in rows:
        r["cidade"] = cidade_de(r)
    cols = cols + ["cidade"]
    dcols = ["instituicao", "tipo", "titulo", "url", "pub", "primeira_vez"]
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
            "id": hashlib.sha1(f"{r['instituicao']}|{r['tipo']}|{r['inicio']}|{r['fim']}|{r['titulo'][:40]}".encode()).hexdigest()[:12],
            "titulo": r["titulo"] if r["verificado"] else (r["titulo"][:120] if r["instituicao"].startswith("Notícias")
                      else f"{TIPO_PT.get(r['tipo'], r['tipo'])} - {r['instituicao']}"),
            "descricao": (r["obs"] if r["verificado"] else r["titulo"]) or "",
            "categoria": TIPO_PT.get(r["tipo"], r["tipo"]),
            "data_inicio": r["inicio"], "data_fim": r["fim"],
            "instituicao": r["instituicao"], "cidade": r["cidade"], "abrangencia": r["escopo"],
            "link": r["url"] or "", "status": status, "atualizado_em": agora})
    (SAIDA / "agenda_rota_universitaria.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    with (SAIDA / "agenda_rota_universitaria.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()) if out else ["id"])
        w.writeheader()
        w.writerows(out)
    url = os.getenv("WEBHOOK_URL")  # opcional: envia o JSON para o seu sistema
    if url and out:
        try:
            h = {"Content-Type": "application/json"}
            if os.getenv("WEBHOOK_TOKEN"):
                h["Authorization"] = "Bearer " + os.getenv("WEBHOOK_TOKEN")
            rr = requests.post(url, data=json.dumps(out, ensure_ascii=False).encode("utf-8"), headers=h, timeout=30)
            print(f"Webhook: HTTP {rr.status_code}")
        except Exception as e:  # noqa
            print("Webhook falhou:", e)
    return out


def painel(rows, docs, hoje):
    tpl = (BASE / "painel_template.html").read_text(encoding="utf-8")
    dados = json.dumps({"hoje": hoje.isoformat(), "eventos": rows, "docs": docs}, ensure_ascii=False).replace("</", "<\\/")
    (SAIDA / "index.html").write_text(tpl.replace("%%DADOS%%", dados), encoding="utf-8")


