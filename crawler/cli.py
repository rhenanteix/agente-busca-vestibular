from .common import *
from .config import *
from .database import *
from .extraction import *
from .export import *
from .monitor import start, source, finish, due, error_status
from .notify import *
from .reliability import now
# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--sem-noticias", action="store_true")
    ap.add_argument("--alerta-dias", type=int, default=7)
    ap.add_argument("--reset", action="store_true", help="apaga o banco local (agenda.db) antes de rodar")
    ap.add_argument("--fontes", default=str(BASE / "fontes.json"))
    a = ap.parse_args()

    hoje = dt.date.today()
    agora = dt.datetime.now().isoformat(timespec="seconds")
    cfg = json.loads(Path(a.fontes).read_text(encoding="utf-8"))
    MUNICIPIOS[:] = cfg.get("municipios", [])
    CIDADE_FONTE.update({f["nome"]: f["cidade"] for f in cfg["fontes"] if f.get("cidade")})
    if a.reset and DB_PATH.exists():
        DB_PATH.unlink()
    fontes = expandir(cfg)
    if a.only:
        fontes = [f for f in fontes if a.only.lower() in f["nome"].lower()]
    if a.sem_noticias:
        fontes = [f for f in fontes if not f["nome"].startswith("Notícias")]

    con = conectar()
    run = None
    try:
        if not a.check:
            run = start(con)
        novos = [] if a.check else carregar_base(con, agora)
        docs_novos, falhas = [], 0
        for f in fontes:
            rotulo = f["nome"] if not f["nome"].startswith("Notícias") else f"Notícias: {f.get('filtro') or f['url'][45:80]}"
            begin = now()
            # Respeitar intervalo_coleta_horas: não executar (e não registrar falha) se não for hora.
            if not a.check and not due(con, f):
                print(f"[-- ] {rotulo[:44]:<44} fora do intervalo de coleta")
                time.sleep(DELAY / 2)
                continue
            try:
                ev, docs = processar_fonte(f, hoje)
                n_fonte = 0
                d_fonte = 0
                if not a.check:
                    n_fonte = salvar(con, ev, agora)
                    novos += n_fonte
                    d_fonte = salvar_docs(con, docs, agora)
                    docs_novos += d_fonte
                print(f"[OK ] {rotulo[:44]:<44} {len(ev):>3} datas {len(docs):>3} links")
                if not a.check:
                    source(con, run, f, begin, events=len(ev), news=len(n_fonte), links=len(d_fonte))
            except Exception as e:  # noqa
                if f.get("opcional"):
                    print(f"[-- ] {rotulo[:44]:<44} não existe (normal): {f['url'][-40:]}")
                    if not a.check:
                        source(con, run, f, begin, events=0, news=0, links=0,
                               error=RuntimeError("fonte opcional ausente"))
                    time.sleep(DELAY / 2)
                    continue
                falhas += 1
                print(f"[ERR] {rotulo[:44]:<44} {type(e).__name__}: {str(e)[:80]}")
                if not a.check:
                    source(con, run, f, begin, events=0, news=0, links=0, error=e)
            time.sleep(DELAY)
        if a.check:
            return
        rows, docs, pp = exportar(con, hoje, a.all, a.alerta_dias)
        notificar([e for e in novos if e["fim"] >= hoje.isoformat()], pp, docs_novos)
        print(f"\n{len(rows)} eventos | {len(docs)} editais/links | {len(novos)} eventos novos | "
              f"{len(docs_novos)} links novos | {falhas} fontes com erro -> {SAIDA}/")
    finally:
        if run is not None:
            try:
                finish(con, run, SAIDA)
            except Exception as e:  # noqa
                print(f"Falha ao finalizar execução: {e}")
