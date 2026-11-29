import datetime as dt
import re

from .common import MESES, norm

RX = {
    "isencao": r"\b(isenc|isent|reducao d[ae] taxa|gratuidade)",
    "inscricao": r"\b(inscric|inscrev|inscreva|pagamento|cadastr)",
    "matricula": r"\b(matric|rematric)",
    "resultado": r"\b(resultad|classificac|convocac|chamada|gabarito|lista de espera|locais? de prova)",
    "prova": r"\b(provas?|exames?|vestibular|redacao|aplicacao|[12][oa] fase|primeira fase|segunda fase|[12][oa] dia|competencias especificas)\b",
    "edital": r"\b(edital|editais|manual do candidato|guia de provas)",
    "academico": r"\b(inicio das aulas|termino do semestre|fim do semestre|recesso|ferias|trancamento|calendario academico|aula inaugural|colacao de grau|formatura)",
    "evento": r"\b(festa|festival|feira|palestra|semana|congresso|workshop|oficina|seminario|encontro|exposicao|mostra|minicurso|capacitacao|audiencia|reuniao|jornada|simposio|show|rodeio|cavalgada|carnaval|aniversario|open day|portoes abertos|campeonato|torneio|corrida|desfile)\b",
}
RX = {k: re.compile(v) for k, v in RX.items()}
ORDEM = ["isencao", "inscricao", "matricula", "resultado", "prova", "edital", "academico", "evento"]
DOC_RX = re.compile(
    r"(edital|editais|calendario|processo seletivo|vestibular|isenc|inscric|manual do candidato|"
    r"guia de provas|resultado|convocac|chamada|matricula|cronograma)"
)
SOCIAL = re.compile(r"(facebook|instagram|twitter|x\.com|youtube|whatsapp|linkedin|tiktok|mailto:|javascript:|tel:)")


def classificar(texto, categoria):
    t = norm(texto)
    for tipo in ORDEM:
        if tipo == "evento" and categoria not in ("faculdade", "local"):
            continue
        if tipo == "academico" and categoria == "local":
            continue
        if RX[tipo].search(t):
            return tipo
    return None


_M = r"[a-zA-Zçã]{3,9}"
RE_RANGE_TXT = re.compile(
    rf"(?P<d1>\d{{1,2}})\s*º?(?:\s+de\s+(?P<m1>{_M}))?(?:\s+de\s+(?P<y1>\d{{4}}))?"
    rf"\s*(?:a|à|até|ate|e|-|–|—)\s*(?P<d2>\d{{1,2}})\s*º?\s+de\s+(?P<m2>{_M})(?:\s+de\s+(?P<y2>\d{{4}}))?",
    re.I,
)
RE_RANGE_NUM = re.compile(
    r"(?P<d1>\d{1,2})/(?P<m1>\d{1,2})(?:/(?P<y1>\d{2,4}))?\s*(?:a|à|até|ate|-|–|—)\s*"
    r"(?P<d2>\d{1,2})/(?P<m2>\d{1,2})(?:/(?P<y2>\d{2,4}))?"
)
RE_SINGLE_TXT = re.compile(
    rf"(?P<d>\d{{1,2}})\s*º?\s+de\s+(?P<m>{_M})(?:\s+de\s+(?P<y>\d{{4}}))?", re.I
)
RE_SINGLE_NUM = re.compile(r"(?<![\d/])(?P<d>\d{1,2})/(?P<m>\d{1,2})/(?P<y>\d{2,4})(?![\d/])")
RE_YEAR = re.compile(r"\b(20[2-3]\d)\b")
RE_PUB = re.compile(r"\b(publicad[oa]|divulgad[oa]|lançad[oa]|publicacao|divulgacao)\b", re.I)


def _mes(t):
    return MESES.get(norm(t)) if t else None


def _ano(y, fb):
    if not y:
        return fb
    y = int(y)
    return y + 2000 if y < 100 else y


def _mk(y, m, d):
    try:
        return dt.date(y, m, d)
    except (ValueError, TypeError):
        return None


def _contexto_tipo(texto, ini, fim):
    """Retorna (tipo, confianca) sem atribuir o mesmo tipo a um bloco inteiro."""
    pos = max(0, ini.span()[0] - 100)
    janela = texto[pos : min(len(texto), ini.span()[1] + 140)]
    tipo = classificar(janela, "faculdade")
    confianca = "automatico"
    if RE_PUB.search(janela) and tipo in ("edital", "resultado"):
        confianca = "previsao"
    return tipo, confianca


def extract_dates(text, ref_year):
    return [(ini, fim) for ini, fim, _tipo, _confianca in extract_dates_detalhadas(text, ref_year)]


def extract_dates_detalhadas(text, ref_year):
    anos = [int(a) for a in RE_YEAR.findall(text)]
    ano_ctx = anos[0] if anos else ref_year
    achados, usados = [], []

    def livre(sp):
        return all(sp[1] <= a or sp[0] >= b for a, b in usados)

    def add(sp, ini, fim):
        usados.append(sp)
        if ini and fim and fim >= ini:
            tipo, confianca = _contexto_tipo(text, type("M", (), {"span": lambda self, s=sp: s})(), fim)
            achados.append((ini, fim, tipo, confianca))

    for m in RE_RANGE_NUM.finditer(text):
        y2 = _ano(m["y2"], None)
        y1 = _ano(m["y1"], y2 or ano_ctx)
        if livre(m.span()):
            add(m.span(), _mk(y1, int(m["m1"]), int(m["d1"])), _mk(y2 or y1, int(m["m2"]), int(m["d2"])))
    for m in RE_RANGE_TXT.finditer(text):
        m2 = _mes(m["m2"])
        if not m2 or not livre(m.span()):
            continue
        m1 = _mes(m["m1"]) if m["m1"] else m2
        if m["m1"] and not m1:
            continue
        y2 = _ano(m["y2"], ano_ctx)
        y1 = _ano(m["y1"], y2)
        end_year = y2
        if not m["y2"] and m2 < m1:
            end_year = y1 + 1
        add(m.span(), _mk(y1, m1, int(m["d1"])), _mk(end_year, m2, int(m["d2"])))
    for m in RE_SINGLE_TXT.finditer(text):
        mm = _mes(m["m"])
        if mm and livre(m.span()):
            d = _mk(_ano(m["y"], ano_ctx), mm, int(m["d"]))
            add(m.span(), d, d)
    for m in RE_SINGLE_NUM.finditer(text):
        if livre(m.span()):
            d = _mk(_ano(m["y"], ano_ctx), int(m["m"]), int(m["d"]))
            add(m.span(), d, d)
    return achados