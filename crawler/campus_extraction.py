import datetime as dt
import re
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .campus_models import (
    BolsaAuxilio,
    CalendarioAcademico,
    Curso,
    Edital,
    EventoCampus,
    Vestibular,
)
from .common import norm
from .dates import extract_dates


def parse_unesp_cursos(html: str, base_url: str) -> list[Curso]:
    cursos = []
    soup = BeautifulSoup(html, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        if not txt or len(txt) < 5:
            continue

        href = urljoin(base_url, link["href"])
        if any(k in txt.lower() for k in ["eng", "licenc", "bacharel", "tecnol", "graduação", "curso"]):
            modalidade = "Presencial"
            turno = "Integral"
            grau = "Bacharelado"
            if "licenc" in txt.lower():
                grau = "Licenciatura"
            elif "tecnol" in txt.lower():
                grau = "Tecnólogo"

            curso = Curso(
                id=Curso.gerar_id("UNESP Campus Registro", txt),
                instituicao="UNESP Campus Registro",
                nome=txt[:200],
                modalidade=modalidade,
                turno=turno,
                grau=grau,
                url_fonte=href,
            )
            cursos.append(curso)

    return cursos


def parse_unesp_vestibular(html: str, base_url: str) -> Vestibular | None:
    soup = BeautifulSoup(html, "lxml")
    texto = soup.get_text(" ", strip=True)

    edicao_match = re.search(r"20\d{2}[/\.\-]\d", texto)
    edicao = edicao_match.group() if edicao_match else "Próxima edição"

    inscricoes_match = re.search(r"inscri[çc][ãa]o.*?(\d{1,2}[/\.\-]\d{1,2}[/\.\-]\d{2,4})", texto, re.I)
    prova_match = re.search(r"prova.*?(\d{1,2}[/\.\-]\d{1,2}[/\.\-]\d{2,4})", texto, re.I)
    resultado_match = re.search(r"resultado.*?(\d{1,2}[/\.\-]\d{1,2}[/\.\-]\d{2,4})", texto, re.I)

    cursos_match = re.findall(r"(Engenharia|Licenciatura|Bacharelado|Tecnologia).*?(?=\n|$)", texto, re.I)
    cursos = [c.strip() for c in cursos_match if len(c.strip()) > 3]

    edital_url = None
    for link in soup.find_all("a", href=True):
        if "edital" in link.get_text(" ", strip=True).lower() or ".pdf" in link["href"].lower():
            edital_url = urljoin(base_url, link["href"])
            break

    return Vestibular(
        id=Vestibular.gerar_id("UNESP Campus Registro", edicao),
        instituicao="UNESP Campus Registro",
        edicao=edicao,
        url=base_url + "#!/vestibular",
        inscricoes_inicio=inscricoes_match.group(1) if inscricoes_match else None,
        prova_data=prova_match.group(1) if prova_match else None,
        resultado_data=resultado_match.group(1) if resultado_match else None,
        edital_url=edital_url,
        cursos=cursos[:20],
    )


def parse_unesp_calendarios(html: str, base_url: str) -> list[CalendarioAcademico]:
    calendarios = []
    soup = BeautifulSoup(html, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])

        if ".pdf" in href.lower() and any(k in txt.lower() for k in ["calend", "academ"]):
            ano_match = re.search(r"20\d{2}", txt)
            sem_match = re.search(r"[12]\s*[º°]\s*sem", txt, re.I)
            ano = int(ano_match.group()) if ano_match else date.today().year
            semestre = int(sem_match.group()[0]) if sem_match else 1

            cal = CalendarioAcademico(
                id=CalendarioAcademico.gerar_id("UNESP Campus Registro", ano, semestre),
                instituicao="UNESP Campus Registro",
                ano=ano,
                semestre=semestre,
                descricao=txt,
                url_pdf=href,
            )
            calendarios.append(cal)

    return calendarios


def parse_unesp_eventos(html: str, base_url: str) -> list[EventoCampus]:
    eventos = []
    soup = BeautifulSoup(html, "lxml")

    for item in soup.find_all(["article", "li", "div"], class_=re.compile(r"(noticia|evento|post|item)", re.I)):
        txt = item.get_text(" ", strip=True)
        if len(txt) < 15:
            continue

        datas = extract_dates(txt, date.today().year)
        if not datas:
            continue

        link_tag = item.find("a", href=True)
        url = urljoin(base_url, link_tag["href"]) if link_tag else base_url

        for ini, fim in datas:
            evento = EventoCampus(
                id=EventoCampus.gerar_id("UNESP Campus Registro", txt[:100], ini.isoformat()),
                instituicao="UNESP Campus Registro",
                titulo=txt[:220],
                data_inicio=ini.isoformat(),
                data_fim=fim.isoformat(),
                url=url,
            )
            eventos.append(evento)

    return eventos


def parse_unesp_editais(html: str, base_url: str) -> list[Edital]:
    editais = []
    soup = BeautifulSoup(html, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])

        if ".pdf" in href.lower() or "edital" in txt.lower():
            numero_match = re.search(r"[Ee]dital\s+(?:n[ºo]\.?\s*)?(\d+)", txt)
            data_match = re.search(r"(\d{1,2}[/\.\-]\d{1,2}[/\.\-]\d{2,4})", txt)

            edital = Edital(
                id=Edital.gerar_id("UNESP Campus Registro", txt),
                instituicao="UNESP Campus Registro",
                titulo=txt[:300],
                numero=numero_match.group(1) if numero_match else None,
                data_publicacao=data_match.group(1) if data_match else None,
                tipo="edital",
                url_pdf=href if ".pdf" in href.lower() else None,
            )
            editais.append(edital)

    return editais


def parse_fatec_cursos(page_data: dict, base_url: str) -> list[Curso]:
    cursos = []
    content = page_data.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content, "lxml")

    vistos = set()
    for col in soup.find_all("div", class_=re.compile(r"wp-block-column")):
        titulo_tag = col.find(["h2", "h3", "h4", "strong", "b"])
        if not titulo_tag:
            continue

        nome = titulo_tag.get_text(" ", strip=True)
        if not nome or len(nome) < 3:
            continue

        # Deduplicar por nome normalizado
        nome_norm = norm(nome)
        if nome_norm in vistos:
            continue
        vistos.add(nome_norm)

        texto_completo = col.get_text(" ", strip=True)
        duracao_match = re.search(r"(\d+\s*anos?|[4-6]\s*semestres?)", texto_completo, re.I)
        vagas_match = re.search(r"(\d+)\s*vagas?", texto_completo, re.I)

        modalidade = "Presencial"
        if "ead" in nome.lower() or "distância" in texto_completo.lower():
            modalidade = "EaD"

        curso = Curso(
            id=Curso.gerar_id("Fatec Registro", nome),
            instituicao="Fatec Registro",
            nome=nome[:200],
            modalidade=modalidade,
            turno="Integral" if modalidade == "Presencial" else "EaD",
            grau="Tecnólogo",
            duracao=duracao_match.group(1) if duracao_match else None,
            vagas=vagas_match.group(1) if vagas_match else None,
            url_fonte=page_data.get("link"),
        )
        cursos.append(curso)

    return cursos


def parse_fatec_vestibular(page_data: dict, base_url: str) -> Vestibular | None:
    content = page_data.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content, "lxml")

    edicao = "Próximo Vestibular"
    for link in soup.find_all("a", href=True):
        if "vestibularfatec.com.br" in link["href"]:
            return Vestibular(
                id=Vestibular.gerar_id("Fatec Registro", edicao),
                instituicao="Fatec Registro",
                edicao=edicao,
                url=page_data.get("link"),
                edital_url=link["href"],
            )

    return Vestibular(
        id=Vestibular.gerar_id("Fatec Registro", edicao),
        instituicao="Fatec Registro",
        edicao=edicao,
        url=page_data.get("link"),
    )


def parse_fatec_calendarios(pages: list[dict], base_url: str) -> list[CalendarioAcademico]:
    calendarios = []
    for page in pages:
        content = page.get("content", {}).get("rendered", "")
        soup = BeautifulSoup(content, "lxml")

        for link in soup.find_all("a", href=True):
            txt = link.get_text(" ", strip=True)
            href = urljoin(base_url, link["href"])

            if ".pdf" in href.lower() and "calend" in txt.lower():
                ano_match = re.search(r"20\d{2}", txt)
                sem_match = re.search(r"[12]\s*[º°]\s*sem", txt, re.I)
                ano = int(ano_match.group()) if ano_match else date.today().year
                semestre = int(sem_match.group()[0]) if sem_match else 1

                cal = CalendarioAcademico(
                    id=CalendarioAcademico.gerar_id("Fatec Registro", ano, semestre),
                    instituicao="Fatec Registro",
                    ano=ano,
                    semestre=semestre,
                    descricao=txt,
                    url_pdf=href,
                )
                calendarios.append(cal)

    return calendarios


def parse_fatec_bolsas(pages: list[dict], base_url: str) -> list[BolsaAuxilio]:
    bolsas = []
    for page in pages:
        content = page.get("content", {}).get("rendered", "")
        soup = BeautifulSoup(content, "lxml")
        texto = soup.get_text(" ", strip=True)

        bolsa = BolsaAuxilio(
            id=BolsaAuxilio.gerar_id("Fatec Registro", page.get("title", {}).get("rendered", "FIES")),
            instituicao="Fatec Registro",
            nome=page.get("title", {}).get("rendered", "FIES"),
            tipo="FIES",
            descricao=texto[:500],
            edital_url=page.get("link"),
        )
        bolsas.append(bolsa)

    return bolsas


def parse_fatec_eventos(posts: list[dict], base_url: str) -> list[EventoCampus]:
    eventos = []
    for post in posts:
        titulo = post.get("title", {}).get("rendered", "")
        content = post.get("content", {}).get("rendered", "")
        link = post.get("link", "")
        date_str = post.get("date", "")

        soup = BeautifulSoup(content, "lxml")
        texto = soup.get_text(" ", strip=True)

        if len(texto) < 15:
            continue

        datas = extract_dates(texto, date.today().year)
        if not datas and date_str:
            try:
                ini = dt.datetime.fromisoformat(date_str.replace("Z", "+00:00")).date()
                datas = [(ini, ini)]
            except Exception as exc:
                print(f"Falha ao converter data de campus: {type(exc).__name__}")

        for ini, fim in datas:
            evento = EventoCampus(
                id=EventoCampus.gerar_id("Fatec Registro", titulo, ini.isoformat()),
                instituicao="Fatec Registro",
                titulo=titulo[:220],
                data_inicio=ini.isoformat(),
                data_fim=fim.isoformat(),
                tipo="evento",
                url=link,
            )
            eventos.append(evento)

    return eventos


def parse_fatec_editais(posts: list[dict], base_url: str) -> list[Edital]:
    editais = []
    for post in posts:
        titulo = post.get("title", {}).get("rendered", "")
        link = post.get("link", "")

        if "edital" in norm(titulo) or "portaria" in norm(titulo):
            edital = Edital(
                id=Edital.gerar_id("Fatec Registro", titulo),
                instituicao="Fatec Registro",
                titulo=titulo[:300],
                tipo="edital",
                url_pdf=link if ".pdf" in link.lower() else None,
            )
            editais.append(edital)

    return editais


def parse_univr_calendarios(page_data: dict, base_url: str) -> list[CalendarioAcademico]:
    calendarios = []
    content = page_data.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])

        if ".pdf" in href.lower() and "calend" in txt.lower():
            ano_match = re.search(r"20\d{2}", txt)
            sem_match = re.search(r"[12]\s*[º°]\s*sem", txt, re.I)
            ano = int(ano_match.group()) if ano_match else date.today().year
            semestre = int(sem_match.group()[0]) if sem_match else 1

            cal = CalendarioAcademico(
                id=CalendarioAcademico.gerar_id("UNIVR", ano, semestre),
                instituicao="UNIVR",
                ano=ano,
                semestre=semestre,
                descricao=txt,
                url_pdf=href,
            )
            calendarios.append(cal)

    return calendarios


def parse_univr_editais(page_data: dict, base_url: str) -> list[Edital]:
    editais = []
    content = page_data.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])

        if ".pdf" in href.lower():
            numero_match = re.search(r"[Ee]dital\s+(?:n[ºo]\.?\s*)?(\d+)", txt)
            data_match = re.search(r"(\d{1,2}[/\.\-]\d{1,2}[/\.\-]\d{2,4})", txt)

            edital = Edital(
                id=Edital.gerar_id("UNIVR", txt),
                instituicao="UNIVR",
                titulo=txt[:300],
                numero=numero_match.group(1) if numero_match else None,
                data_publicacao=data_match.group(1) if data_match else None,
                tipo="edital",
                url_pdf=href,
            )
            editais.append(edital)

    return editais


def parse_univr_bolsas(page_data: dict, base_url: str) -> list[BolsaAuxilio]:
    bolsas = []
    content = page_data.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content, "lxml")
    texto = soup.get_text(" ", strip=True)

    bolsa = BolsaAuxilio(
        id=BolsaAuxilio.gerar_id("UNIVR", "FIES"),
        instituicao="UNIVR",
        nome="FIES",
        tipo="FIES",
        descricao=texto[:500],
        edital_url=page_data.get("link"),
    )
    bolsas.append(bolsa)

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])
        if "prouni" in txt.lower() or "bolsa" in txt.lower():
            bolsa2 = BolsaAuxilio(
                id=BolsaAuxilio.gerar_id("UNIVR", txt),
                instituicao="UNIVR",
                nome=txt[:200],
                tipo="ProUni" if "prouni" in txt.lower() else "Bolsa",
                descricao=txt,
                edital_url=href,
            )
            bolsas.append(bolsa2)

    return bolsas


def parse_univr_estagios(page_data: dict, base_url: str) -> list[BolsaAuxilio]:
    bolsas = []
    content = page_data.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(content, "lxml")
    texto = soup.get_text(" ", strip=True)

    bolsa = BolsaAuxilio(
        id=BolsaAuxilio.gerar_id("UNIVR", "Estágios"),
        instituicao="UNIVR",
        nome="Estágios",
        tipo="Estágio",
        descricao=texto[:500],
        edital_url=page_data.get("link"),
    )
    bolsas.append(bolsa)

    return bolsas


def parse_univr_vestibular(pages: list[dict], base_url: str) -> Vestibular | None:
    if not pages:
        return None
    page = pages[0]
    return Vestibular(
        id=Vestibular.gerar_id("UNIVR", "Vestibular"),
        instituicao="UNIVR",
        edicao="Vestibular UNIVR",
        url=page.get("link"),
    )


def parse_ifsp_cursos(html: str, base_url: str) -> list[Curso]:
    cursos = []
    soup = BeautifulSoup(html, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])

        if any(k in txt.lower() for k in ["licenciatura", "bacharelado", "engenharia", "tecnologia", "técnico", "tecnólogo"]):
            modalidade = "Presencial"
            grau = "Bacharelado"
            if "licenciatura" in txt.lower():
                grau = "Licenciatura"
            elif "técnico" in txt.lower():
                grau = "Técnico"
            elif "tecnólogo" in txt.lower():
                grau = "Tecnólogo"

            curso = Curso(
                id=Curso.gerar_id("IFSP Campus Registro", txt),
                instituicao="IFSP Campus Registro",
                nome=txt[:200],
                modalidade=modalidade,
                turno="Integral",
                grau=grau,
                url_fonte=href,
            )
            cursos.append(curso)

    return cursos


def parse_ifsp_calendario(html: str, base_url: str) -> list[CalendarioAcademico]:
    calendarios = []
    soup = BeautifulSoup(html, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])

        if ".pdf" in href.lower() and "calend" in txt.lower():
            ano_match = re.search(r"20\d{2}", txt)
            sem_match = re.search(r"[12]\s*[º°]\s*sem", txt, re.I)
            ano = int(ano_match.group()) if ano_match else date.today().year
            semestre = int(sem_match.group()[0]) if sem_match else 1

            cal = CalendarioAcademico(
                id=CalendarioAcademico.gerar_id("IFSP Campus Registro", ano, semestre),
                instituicao="IFSP Campus Registro",
                ano=ano,
                semestre=semestre,
                descricao=txt,
                url_pdf=href,
            )
            calendarios.append(cal)

    if not calendarios:
        texto = soup.get_text(" ", strip=True)
        if "calend" in texto.lower():
            cal = CalendarioAcademico(
                id=CalendarioAcademico.gerar_id("IFSP Campus Registro", date.today().year, 1),
                instituicao="IFSP Campus Registro",
                ano=date.today().year,
                semestre=1,
                descricao=texto[:500],
                url_pce=base_url + "/calendario-academico",
            )
            calendarios.append(cal)

    return calendarios


def parse_ifsp_vestibular(html: str, base_url: str) -> Vestibular | None:
    soup = BeautifulSoup(html, "lxml")

    edicao = "Vestibular IFSP"
    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        if "vestibular" in txt.lower() or "processo seletivo" in txt.lower():
            return Vestibular(
                id=Vestibular.gerar_id("IFSP Campus Registro", edicao),
                instituicao="IFSP Campus Registro",
                edicao=edicao,
                url=urljoin(base_url, link["href"]),
            )

    return Vestibular(
        id=Vestibular.gerar_id("IFSP Campus Registro", edicao),
        instituicao="IFSP Campus Registro",
        edicao=edicao,
        url=base_url + "/processos-seletivos",
    )


def parse_ifsp_rss(xml: str, base_url: str, categorias_relevantes: set) -> tuple[list[EventoCampus], list[Edital]]:
    import email.utils

    from bs4 import BeautifulSoup

    from .common import norm
    from .extraction import itens_rss

    eventos = []
    editais = []
    itens = itens_rss(xml)

    # Parse categorias directly from RSS XML
    soup_rss = BeautifulSoup(xml, "xml")
    rss_items = soup_rss.find_all("item")

    for i, item in enumerate(itens):
        if i >= len(rss_items):
            break

        rss_item = rss_items[i]
        titulo = item.get("titulo", "")
        link = item.get("url", "")
        pub = item.get("pub", "")
        desc = item.get("texto", "")

        # Extract categories from RSS <category> tags
        categorias_item = set()
        for cat in rss_item.find_all("category"):
            cat_text = cat.get_text(strip=True)
            if cat_text:
                categorias_item.add(cat_text)

        if not categorias_item & categorias_relevantes:
            continue

        texto_completo = f"{titulo}. {desc}"
        datas = extract_dates(texto_completo, date.today().year)

        # If no dates in text, try to parse pubDate
        if not datas and pub:
            try:
                parsed = email.utils.parsedate_to_datetime(pub)
                ini = parsed.date()
                fim = ini
                datas = [(ini, fim)]
            except Exception as exc:
                print(f"Falha ao converter data de campus: {type(exc).__name__}")

        for ini, fim in datas:
            evento = EventoCampus(
                id=EventoCampus.gerar_id("IFSP Campus Registro", titulo, ini.isoformat()),
                instituicao="IFSP Campus Registro",
                titulo=titulo[:220],
                data_inicio=ini.isoformat(),
                data_fim=fim.isoformat(),
                tipo="comunicado",
                url=link,
            )
            eventos.append(evento)

        if "edital" in norm(titulo) or "portaria" in norm(titulo) or ".pdf" in link.lower():
            edital = Edital(
                id=Edital.gerar_id("IFSP Campus Registro", titulo),
                instituicao="IFSP Campus Registro",
                titulo=titulo[:300],
                tipo="edital" if "edital" in norm(titulo) else "portaria",
                url_pdf=link if ".pdf" in link.lower() else None,
            )
            editais.append(edital)

    return eventos, editais


def parse_ifsp_bolsas(html: str, base_url: str) -> list[BolsaAuxilio]:
    bolsas = []
    soup = BeautifulSoup(html, "lxml")
    texto = soup.get_text(" ", strip=True)

    bolsa = BolsaAuxilio(
        id=BolsaAuxilio.gerar_id("IFSP Campus Registro", "Assistência Estudantil"),
        instituicao="IFSP Campus Registro",
        nome="Assistência Estudantil",
        tipo="Assistência Estudantil",
        descricao=texto[:500],
        edital_url=base_url + "/assistência-estudantil",
    )
    bolsas.append(bolsa)

    return bolsas


def parse_ifsp_editais_portarias(html: str, base_url: str) -> list[Edital]:
    editais = []
    soup = BeautifulSoup(html, "lxml")

    for link in soup.find_all("a", href=True):
        txt = link.get_text(" ", strip=True)
        href = urljoin(base_url, link["href"])

        if ".pdf" in href.lower() or "portaria" in txt.lower() or "edital" in txt.lower():
            edital = Edital(
                id=Edital.gerar_id("IFSP Campus Registro", txt),
                instituicao="IFSP Campus Registro",
                titulo=txt[:300],
                tipo="portaria" if "portaria" in txt.lower() else "edital",
                url_pdf=href if ".pdf" in href.lower() else None,
            )
            editais.append(edital)

    return editais