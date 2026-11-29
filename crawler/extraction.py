import datetime as dt
import io
import re
import time
from urllib.parse import unquote, urljoin

from bs4 import BeautifulSoup

from .common import (
    DEFAULT_TIMEOUT,
    DELAY,
    MAX_HTML_BYTES,
    MAX_LINKS_FOLLOW,
    MAX_PDF_MB,
    UA,
    norm,
)
from .dates import DOC_RX, SOCIAL, classificar, extract_dates, extract_dates_detalhadas
from .sources import baixar, host, pode_acessar

MAX_DOWNLOAD_BYTES = MAX_PDF_MB * 1_000_000


def blocos_html(html):
    soup = BeautifulSoup(html, "lxml")
    links_soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style", "noscript", "nav", "footer", "header", "form"]):
        t.decompose()
    vistos, saida = set(), []
    for el in soup.find_all(["li", "p", "tr", "h1", "h2", "h3", "h4", "dd", "dt", "time", "article", "span", "div"]):
        if el.name in ("span", "div") and (el.find(True) or len(el.get_text(strip=True)) < 15):
            continue
        if el.name in ("li", "p", "article") and el.find(["li", "p", "tr"]):
            continue
        txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if 12 <= len(txt) <= 700 and txt not in vistos:
            vistos.add(txt)
            saida.append(txt)
    return saida, links_soup


def blocos_pdf(conteudo):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(conteudo))
    texto = "\n".join((p.extract_text() or "") for p in reader.pages[:40])
    if not texto.strip():
        raise ValueError("PDF SEM TEXTO")
    linhas = [re.sub(r"\s+", " ", line).strip() for line in texto.splitlines() if line.strip()]

    def tem_data(line):
        return bool(extract_dates(line, dt.date.today().year))

    out = []
    for i, line in enumerate(linhas):
        prox = linhas[i + 1] if i + 1 < len(linhas) else ""
        if tem_data(line):
            out.append(line)
        elif prox and tem_data(prox) and len(line) < 140:
            out.append(f"{line} {prox}")
        elif len(line) > 8:
            out.append(line)
    return out


def itens_rss(xml):
    soup = BeautifulSoup(xml, "xml")
    out = []
    for it in soup.find_all(["item", "entry"]):
        titulo = it.find("title").get_text(" ", strip=True) if it.find("title") else ""
        desc = it.find(["description", "summary", "content"])
        corpo = BeautifulSoup(desc.get_text(), "lxml").get_text(" ", strip=True) if desc else ""
        link = it.find("link")
        href = (link.get("href") or link.get_text(strip=True)) if link else ""
        pub = it.find(["pubDate", "published", "updated"])
        out.append({
            "texto": f"{titulo}. {corpo}"[:700], "titulo": titulo, "url": href,
            "pub": pub.get_text(strip=True) if pub else "",
        })
    return out


def links_relevantes(soup, base_url):
    docs, vistos = [], set()
    for a in soup.find_all("a", href=True):
        h = urljoin(base_url, a["href"]).split("#")[0]
        if not h.startswith("http") or SOCIAL.search(h) or h in vistos or h == base_url:
            continue
        txt = re.sub(r"\s+", " ", a.get_text(" ", strip=True))
        if DOC_RX.search(norm(txt + " " + unquote(h))):
            vistos.add(h)
            pdf = ".pdf" in h.lower()
            docs.append({
                "titulo": (txt or unquote(h.rsplit("/", 1)[-1]))[:200], "url": h,
                "tipo": "edital" if pdf or "edital" in norm(txt) else "link", "pub": "",
            })
    return docs[:300]


def eventos_de_blocos(blocos, fonte, url, hoje):
    filtro = re.compile(re.escape(norm(fonte["filtro"]))) if fonte.get("filtro") else None
    exigir = re.compile(fonte["exigir"]) if fonte.get("exigir") else None
    eventos = []
    for b in blocos:
        texto, link = (b["texto"], b["url"]) if isinstance(b, dict) else (b, url)
        if filtro and not filtro.search(norm(texto)):
            continue
        if exigir and not exigir.search(norm(texto)):
            continue
        institution = fonte.get("instituicao") or fonte["nome"]
        if fonte.get("tipo") == "rss" and not fonte.get("instituicao"):
            match = re.search(
                r"\b(IFSP|UNESP|UNIVR|UNIVESP|ETEC|FATEC|INEP|MEC|ENEM|SISU|PROUNI|FIES|ENCCEJA|UF[A-Z]{1,5}|UE[A-Z]{1,5})\b",
                texto,
                re.I,
            )
            if not match:
                continue
            institution = match.group().upper()
        tipo = classificar(texto, fonte["categoria"])
        if not tipo:
            continue
        for ini, fim, tipo, confianca in extract_dates_detalhadas(texto, hoje.year):
            if any(abs((d - hoje).days) > 800 for d in (ini, fim)):
                continue
            eventos.append({
                "escopo": fonte["escopo"], "instituicao": institution, "tipo": tipo or "evento",
                "titulo": texto[:220], "inicio": ini.isoformat(), "fim": fim.isoformat(),
                "url": link or url, "verificado": 0, "trecho": texto,
                "fonte_titulo": fonte["nome"],
                "status": confianca or fonte.get("confianca_padrao", "automatico"),
                "evidencia": {
                    "fonte_id": fonte.get("fonte_id"),
                    "fonte_url": link or url,
                    "fonte_titulo": fonte["nome"],
                    "trecho": texto,
                    "estrategia": "html" if fonte.get("tipo") != "rss" else "rss",
                },
            })
    return eventos


def _baixar_seguro(fonte, url, tentativas=3):
    return baixar(
        url,
        fonte.get("verify_ssl", True),
        tentativas=tentativas,
        user_agent=fonte.get("user_agent", UA),
        fonte=fonte,
        max_bytes=MAX_DOWNLOAD_BYTES,
        timeout=int(fonte.get("timeout", DEFAULT_TIMEOUT)),
    )


def processar_fonte(fonte, hoje, log=print):
    url = fonte["url"]
    if not (fonte.get("ignora_robots") or fonte.get("ignorar_robots")) and not pode_acessar(url, fonte):
        raise RuntimeError("BLOQUEADO POR ROBOTS")
    r = _baixar_seguro(fonte, url)
    ctype = r.headers.get("content-type", "").lower()
    if "html" in ctype and len(r.content) > MAX_HTML_BYTES:
        raise ValueError("HTML EXCEDE LIMITE")
    eventos, docs = [], []

    if fonte.get("tipo") == "rss" or "xml" in ctype:
        filtro = re.compile(re.escape(norm(fonte["filtro"]))) if fonte.get("filtro") else None
        itens = itens_rss(r.text)
        eventos += eventos_de_blocos(itens, fonte, url, hoje)
        for it in itens:
            t = norm(it["texto"])
            ok_exigir = not fonte.get("exigir") or re.search(fonte["exigir"], t)
            if ok_exigir and (not filtro or filtro.search(t)) and (
                DOC_RX.search(t) or classificar(it["texto"], fonte["categoria"])
            ):
                docs.append({"titulo": it["titulo"][:200], "url": it["url"], "tipo": "noticia", "pub": it["pub"]})
    elif url.lower().endswith(".pdf") or "pdf" in ctype:
        eventos += eventos_de_blocos(blocos_pdf(r.content), fonte, url, hoje)
        docs.append({"titulo": unquote(url.rsplit("/", 1)[-1]), "url": url, "tipo": "edital", "pub": ""})
    else:
        blocos, soup = blocos_html(r.content)
        if not blocos:
            raise ValueError("HTML NÃO RECONHECIDO")
        eventos += eventos_de_blocos(blocos, fonte, url, hoje)
        docs = links_relevantes(soup, url)
        seguir = fonte.get("seguir", fonte["categoria"] in ("educacao", "faculdade"))
        pat = re.compile(fonte["follow_pattern"], re.I) if fonte.get("follow_pattern") else None
        extras = set(fonte.get("dominios_extras", []))
        cand = []
        for d in docs:
            ok_host = host(d["url"]) == host(url) or host(d["url"]) in extras
            if (seguir and ok_host) or (pat and pat.search(d["url"])):
                cand.append(d)
        cand.sort(key=lambda d: (d["tipo"] != "edital", ".pdf" not in d["url"].lower()))
        limite = min(int(fonte.get("max_follow", 12)), MAX_LINKS_FOLLOW)
        for d in cand[:limite]:
            time.sleep(fonte.get("delay", DELAY))
            try:
                if not (fonte.get("ignora_robots") or fonte.get("ignorar_robots")) and not pode_acessar(d["url"], fonte):
                    raise RuntimeError("BLOQUEADO POR ROBOTS")
                rr = _baixar_seguro(fonte, d["url"], tentativas=2)
                if len(rr.content) > MAX_PDF_MB * 1e6:
                    continue
                ctype_r = rr.headers.get("content-type", "").lower()
                if "html" in ctype_r and len(rr.content) > MAX_HTML_BYTES:
                    continue
                if ".pdf" in d["url"].lower() or "pdf" in ctype_r:
                    bl = blocos_pdf(rr.content)
                else:
                    bl, _ = blocos_html(rr.content)
                eventos += eventos_de_blocos(bl, fonte, d["url"], hoje)
            except Exception as e:
                fonte.setdefault("_errors", []).append(e)
                log(f"    ! não consegui seguir {d['url'][:80]}: {type(e).__name__}")
    for d in docs:
        d["instituicao"] = fonte["nome"]
    return eventos, docs