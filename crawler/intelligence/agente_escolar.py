"""Agente escolar do Vale do Ribeira.

Classifica publicações de Instagram das instituições da região em
tipos escolares (vestibular, ENEM, SISU, ProUni, FIES, edital, bolsa,
curso, evento, palestra, feira, extensão, pesquisa, notícia,
calendário), extrai prazos e datas em português, e mapeia o resultado
para o modelo ``Evento`` que a API já expõe.

Regras de projeto:

- Determinístico e sem rede: só texto da legenda + metadados do post.
- Reusa a taxonomia (``crawler.intelligence.taxonomy``), a
  deduplicação híbrida (``crawler.intelligence.deduplication``) e o
  escopo regional (``crawler.regional.scope``) que já existem.
- Nada é publicado como fato sem revisão quando a confiança não é
  alta: nesses casos o evento vai com ``situacao_publicacao="oculto"``
  e ``confianca="previsao"``, caindo na fila de revisão humana com
  auditoria que já existe (``crawler.services.review`` / API admin).
- Data só na arte da imagem não é legível aqui: se a legenda não traz
  a data, a confiança cai e o item vai para revisão.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

from ..collectors.social.instagram import InstagramPost
from ..common import MESES, norm
from ..dates import RE_RANGE_NUM, RE_RANGE_TXT, RE_SINGLE_NUM, RE_SINGLE_TXT
from ..regional.scope import is_regional_municipio, load_region
from .deduplication import content_hash, deduplicate
from .taxonomy import classify_educational, event_subcategory

TIPOS = (
    "vestibular",
    "enem",
    "sisu",
    "prouni",
    "fies",
    "edital",
    "bolsa",
    "curso",
    "evento",
    "palestra",
    "feira",
    "extensao",
    "pesquisa",
    "noticia",
    "calendario",
    "outro",
)

# Ordem de prioridade quando a legenda casa com mais de um tipo: os
# programas nacionais e o vestibular primeiro, depois o resto.
_PRIORIDADE = (
    "enem",
    "sisu",
    "prouni",
    "fies",
    "vestibular",
    "edital",
    "bolsa",
    "palestra",
    "feira",
    "extensao",
    "pesquisa",
    "curso",
    "calendario",
    "evento",
    "noticia",
)

_TIPO_KEYWORDS: dict[str, tuple[str, ...]] = {
    "enem": ("enem", "exame nacional do ensino medio", "vestibular unesp-enem"),
    "sisu": ("sisu", "sistema de selecao unificada"),
    "prouni": ("prouni", "programa universidade para todos"),
    "fies": ("fies", "financiamento estudantil"),
    "vestibular": (
        "vestibular",
        "processo seletivo",
        "inscricoes abertas",
        "inscricao aberta",
        "vagas remanescentes",
    ),
    "edital": ("edital", "editais", "manual do candidato", "chamada publica", "resultado"),
    "bolsa": ("bolsa", "auxilio", "isencao", "isento", "assistencia estudantil"),
    "curso": ("curso gratuito", "curso gratis", "curso tecnico", "curso superior", "curso"),
    "palestra": ("palestra",),
    "feira": ("feira", "mostra", "exposicao"),
    "extensao": ("extensao", "encontro de extensao", "projeto de extensao", "semana de extensao"),
    "pesquisa": ("pesquisa", "iniciacao cientifica", "congresso", "nucleo de pesquisa"),
    "calendario": (
        "calendario academico",
        "inicio das aulas",
        "aula inaugural",
        "colacao de grau",
        "formatura",
        "calendario",
    ),
    "evento": (
        "evento",
        "semana academica",
        "semana nacional",
        "encontro",
        "oficina",
        "workshop",
        "seminario",
        "visita tecnica",
        "open day",
        "portoes abertos",
    ),
    "noticia": ("comunicado", "nota oficial", "inauguracao", "inaugurado", "visita institucional"),
}

# Tipos que dependem de prazo: sem data, não dá para confiar.
_TIPOS_COM_PRAZO = {"vestibular", "enem", "sisu", "prouni", "fies", "edital", "bolsa", "curso"}

_CATEGORIA_POR_TIPO = {
    "vestibular": "admissions",
    "enem": "admissions",
    "sisu": "admissions",
    "prouni": "admissions",
    "fies": "admissions",
    "edital": "admissions",
    "bolsa": "scholarship",
    "curso": "free_course",
    "palestra": "academic_event",
    "feira": "academic_event",
    "evento": "academic_event",
    "extensao": "extension",
    "pesquisa": "research",
    "calendario": "academic_calendar",
    "noticia": "institutional_news",
    "outro": "institutional_news",
}

INSTITUICOES_POR_USERNAME = {
    "unespregistro": ("UNESP Campus Registro", "i-unesp-registro"),
    "fatecregistro": ("Fatec Registro", "i-fatec-registro"),
    "rgtifsp": ("IFSP Campus Registro", "i-ifsp-registro"),
}

DOMINIOS_OFICIAIS = (
    "vunesp.com.br",
    "ifsp.edu.br",
    "cps.sp.gov.br",
    "unesp.br",
    "univesp.br",
    "fatec.sp.gov.br",
    "gov.br",
)

_RE_URL = re.compile(r"https?://[^\s)\"'<>]+")
_RE_VAGAS = re.compile(r"(\d{1,3}(?:\.\d{3})*)\s+vagas", re.I)
_RE_DIA_MES = re.compile(r"(?<![\d/])(0?[1-9]|[12]\d|3[01])/(0?[1-9]|1[0-2])(?![\d/])")
_RE_ANO = re.compile(r"\b(20[2-3]\d)\b")


def _mes(nome: str | None) -> int | None:
    return MESES.get(norm(nome)) if nome else None


def _ano(valor: str | None, fallback: int | None) -> int | None:
    if not valor:
        return fallback
    ano = int(valor)
    return ano + 2000 if ano < 100 else ano


def _data(ano: int | None, mes: int | None, dia: int) -> date | None:
    try:
        if ano is None or mes is None:
            return None
        return date(ano, mes, dia)
    except ValueError:
        return None


@dataclass(slots=True)
class _DataEncontrada:
    data: date
    sem_ano: bool
    inicio: int
    fim: int


def _escanear_datas(texto: str, ano_ref: int) -> list[_DataEncontrada]:
    """Encontra datas em pt-BR, com spans para classificar o contexto."""
    achadas: list[_DataEncontrada] = []
    ocupados: list[tuple[int, int]] = []

    def livre(span: tuple[int, int]) -> bool:
        return all(span[1] <= a or span[0] >= b for a, b in ocupados)

    def registrar(span: tuple[int, int], data: date | None, sem_ano: bool) -> None:
        if data is None or not livre(span):
            return
        ocupados.append(span)
        achadas.append(_DataEncontrada(data, sem_ano, span[0], span[1]))

    for m in RE_RANGE_NUM.finditer(texto):
        y2 = _ano(m["y2"], None)
        y1 = _ano(m["y1"], y2 or ano_ref)
        fim = _data(y2 or y1, int(m["m2"]), int(m["d2"]))
        registrar(m.span(), fim, m["y2"] is None)

    for m in RE_RANGE_TXT.finditer(texto):
        m2 = _mes(m["m2"])
        if not m2:
            continue
        m1 = _mes(m["m1"]) if m["m1"] else m2
        if m["m1"] and not m1:
            continue
        y2 = _ano(m["y2"], ano_ref)
        y1 = _ano(m["y1"], y2)
        fim = _data(y2, m2, int(m["d2"]))
        registrar(m.span(), fim, m["y2"] is None)

    for m in RE_SINGLE_TXT.finditer(texto):
        mm = _mes(m["m"])
        registrar(m.span(), _data(_ano(m["y"], ano_ref), mm, int(m["d"])), m["y"] is None)

    for m in RE_SINGLE_NUM.finditer(texto):
        registrar(m.span(), _data(_ano(m["y"], ano_ref), int(m["m"]), int(m["d"])), False)

    for m in _RE_DIA_MES.finditer(texto):
        registrar(m.span(), _data(ano_ref, int(m.group(2)), int(m.group(1))), True)

    return sorted(achadas, key=lambda item: item.inicio)


def _eh_prazo(texto: str, encontrada: _DataEncontrada) -> bool:
    contexto = norm(texto[max(0, encontrada.inicio - 80) : encontrada.inicio])
    return "inscri" in contexto and ("ate" in contexto or "prazo" in contexto)


@dataclass(slots=True)
class ClassificacaoEscolar:
    external_id: str
    username: str
    instituicao: str | None
    instituicao_id: str | None
    municipio: str | None
    titulo: str
    tipo: str
    tipos: list[str] = field(default_factory=list)
    categorias: list[str] = field(default_factory=list)
    subcategoria: str | None = None
    data_limite: date | None = None
    data_evento: date | None = None
    data_sem_ano: bool = False
    vagas: str | None = None
    link_oficial: str | None = None
    gratuito: bool = False
    confianca: str = "baixa"
    motivo: str = ""
    precisa_revisao: bool = True
    permalink: str | None = None
    published_at: str | None = None
    caption: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["data_limite"] = self.data_limite.isoformat() if self.data_limite else None
        data["data_evento"] = self.data_evento.isoformat() if self.data_evento else None
        return data

    def to_evento_dict(self) -> dict[str, Any]:
        """Mapeia para o modelo ``Evento`` já exposto pela API.

        Confiança alta vira ``confianca="automatico"`` e
        ``situacao_publicacao="publicado"``. Qualquer outra confiança
        vira ``confianca="previsao"`` e ``situacao_publicacao="oculto"``,
        ou seja, só aparece depois da revisão humana.
        """
        inicio = self.data_evento or self.data_limite
        alta = self.confianca == "alta"
        return {
            "id": f"ig-{self.external_id}",
            "instituicao_id": self.instituicao_id,
            "titulo": self.titulo,
            "descricao": self.caption or None,
            "categoria": _CATEGORIA_POR_TIPO.get(self.tipo, "institutional_news"),
            "tipo": self.tipo,
            "subcategoria": self.subcategoria,
            "municipio": self.municipio,
            "regional_scope": "regional" if self.municipio and is_regional_municipio(self.municipio) else "unknown",
            "gratuito": self.gratuito,
            "registration_url": self.link_oficial,
            "registration_end": self.data_limite.isoformat() if self.data_limite else None,
            "inicio": inicio.isoformat() if inicio else None,
            "fim": inicio.isoformat() if inicio else None,
            "status": "automatico",
            "confianca": "automatico" if alta else "previsao",
            "situacao_publicacao": "publicado" if alta else "oculto",
            "evidencia": {
                "fonte": "instagram",
                "username": self.username,
                "permalink": self.permalink,
                "tipo": self.tipo,
                "tipos": self.tipos,
                "motivo": self.motivo,
                "precisa_revisao": self.precisa_revisao,
            },
        }

    def revisao_motivo(self) -> str:
        """Motivo para a fila de revisão humana (tabela ``revisoes``)."""
        if not self.precisa_revisao:
            return ""
        return f"Agente escolar ({self.tipo}): {self.motivo}"


def _titulo_da_legenda(legenda: str, username: str) -> str:
    for linha in (legenda or "").splitlines():
        texto = linha.strip(" \t#")
        if texto:
            return texto[:200]
    return f"Publicação de @{username}"


def _link_oficial(legenda: str, website: str | None) -> str | None:
    urls = _RE_URL.findall(legenda or "")
    for url in urls:
        if any(dominio in url for dominio in DOMINIOS_OFICIAIS):
            return url.rstrip(".,;")
    if urls:
        return urls[0].rstrip(".,;")
    # Só usa o site do perfil quando a legenda cita o domínio dele
    # (ex.: "vunesp.com.br" sem https). Sem isso, um post de evento
    # herdaria um link de vestibular que não tem nada a ver com ele.
    texto_norm = norm(legenda)
    if website and any(dominio in texto_norm for dominio in DOMINIOS_OFICIAIS):
        return website
    return None


def _municipio_no_texto(texto_normalizado: str) -> str | None:
    for municipio in load_region().municipios:
        if norm(municipio) in texto_normalizado:
            return municipio
    return None


def analisar_post(
    post: InstagramPost | dict[str, Any],
    profile: dict[str, Any],
    *,
    ref_year: int | None = None,
) -> ClassificacaoEscolar:
    """Classifica um post de Instagram de uma instituição."""
    if isinstance(post, dict):
        external_id = str(post.get("external_id") or post.get("id") or "")
        permalink = post.get("permalink")
        legenda = post.get("caption") or ""
        published_at = post.get("published_at")
    else:
        external_id = post.external_id
        permalink = post.permalink
        legenda = post.caption or ""
        published_at = post.published_at

    username = str(profile.get("username") or "")
    instituicao, instituicao_id = INSTITUICOES_POR_USERNAME.get(
        username, (profile.get("instituicao"), profile.get("instituicao_id"))
    )
    texto_norm = norm(legenda)
    ano_ref = ref_year
    if ano_ref is None and published_at:
        match = _RE_ANO.search(str(published_at))
        ano_ref = int(match.group(1)) if match else None
    if ano_ref is None:
        ano_ref = date.today().year

    tipos_encontrados = [
        tipo
        for tipo in _PRIORIDADE
        if any(palavra in texto_norm for palavra in _TIPO_KEYWORDS[tipo])
    ]
    tipo = tipos_encontrados[0] if tipos_encontrados else "outro"
    categorias = classify_educational(legenda)

    datas = _escanear_datas(legenda, ano_ref)
    data_limite = None
    data_evento = None
    data_sem_ano = False
    for encontrada in datas:
        if _eh_prazo(legenda, encontrada):
            if data_limite is None:
                data_limite = encontrada.data
                data_sem_ano = data_sem_ano or encontrada.sem_ano
        elif data_evento is None:
            data_evento = encontrada.data
            data_sem_ano = data_sem_ano or encontrada.sem_ano

    vagas_match = _RE_VAGAS.search(legenda or "")
    vagas = vagas_match.group(1) if vagas_match else None
    gratuito = any(
        termo in texto_norm
        for termo in ("gratuito", "gratis", "ensino publico", "sem custo", "entrada franca")
    )
    municipio = _municipio_no_texto(texto_norm) or profile.get("municipio")
    link_oficial = _link_oficial(legenda, profile.get("website"))

    # Confiança: alta só com tipo específico, data com ano e link oficial.
    motivos: list[str] = []
    if not legenda.strip():
        confianca = "baixa"
        motivos.append("legenda vazia")
    elif tipo == "outro":
        confianca = "baixa"
        motivos.append("tipo não identificado na legenda")
    elif tipo in _TIPOS_COM_PRAZO and data_limite is None and data_evento is None:
        confianca = "baixa"
        motivos.append(f"tipo {tipo} sem data na legenda")
    elif data_sem_ano:
        confianca = "media"
        motivos.append("data sem ano (ano assumido pela data da publicação)")
    elif tipo in _TIPOS_COM_PRAZO and data_limite is not None and link_oficial:
        confianca = "alta"
        motivos.append("tipo específico, prazo com ano e link oficial")
    elif data_limite is not None or data_evento is not None:
        confianca = "media"
        motivos.append("data explícita, mas sem link oficial")
    else:
        confianca = "media"
        motivos.append("tipo específico sem data de prazo/evento na legenda")
    if link_oficial is None and confianca == "alta":
        confianca = "media"

    return ClassificacaoEscolar(
        external_id=external_id,
        username=username,
        instituicao=instituicao,
        instituicao_id=instituicao_id,
        municipio=municipio,
        titulo=_titulo_da_legenda(legenda, username),
        tipo=tipo,
        tipos=tipos_encontrados,
        categorias=categorias,
        subcategoria=event_subcategory(legenda),
        data_limite=data_limite,
        data_evento=data_evento,
        data_sem_ano=data_sem_ano,
        vagas=vagas,
        link_oficial=link_oficial,
        gratuito=gratuito,
        confianca=confianca,
        motivo="; ".join(motivos),
        precisa_revisao=confianca != "alta",
        permalink=permalink,
        published_at=published_at,
        caption=legenda,
    )


def filtrar_novos(
    classificacoes: list[ClassificacaoEscolar],
    existentes: list[dict[str, Any]],
) -> tuple[list[ClassificacaoEscolar], list[ClassificacaoEscolar]]:
    """Separa novos de duplicados, reusando a deduplicação híbrida.

    Também deduplica dentro do próprio lote: um post que aparece duas
    vezes na mesma rodada (repost/collab) só entra uma vez.
    """
    novos: list[ClassificacaoEscolar] = []
    duplicados: list[ClassificacaoEscolar] = []
    vistos: list[dict[str, Any]] = list(existentes)
    for item in classificacoes:
        evento = item.to_evento_dict()
        candidato = {
            "external_id": item.external_id,
            "url": item.permalink,
            "title": item.titulo,
            "start_date": evento.get("inicio"),
            "content_hash": content_hash(item.permalink or item.titulo),
        }
        decisao = deduplicate(candidato, vistos)
        if decisao.duplicate:
            duplicados.append(item)
        else:
            novos.append(item)
            vistos.append({**candidato, "id": evento["id"]})
    return novos, duplicados
