import datetime as dt
import time
from abc import ABC, abstractmethod
from typing import Any
from urllib.parse import urljoin

import requests

from .campus_extraction import (
    parse_fatec_bolsas,
    parse_fatec_calendarios,
    parse_fatec_cursos,
    parse_fatec_editais,
    parse_fatec_eventos,
    parse_fatec_vestibular,
    parse_ifsp_bolsas,
    parse_ifsp_calendario,
    parse_ifsp_cursos,
    parse_ifsp_editais_portarias,
    parse_ifsp_rss,
    parse_ifsp_vestibular,
    parse_unesp_calendarios,
    parse_unesp_cursos,
    parse_unesp_editais,
    parse_unesp_eventos,
    parse_unesp_vestibular,
    parse_univr_bolsas,
    parse_univr_calendarios,
    parse_univr_editais,
    parse_univr_estagios,
    parse_univr_vestibular,
)
from .campus_models import (
    CampusData,
)
from .common import DEFAULT_TIMEOUT, DELAY, MAX_PDF_MB, UA
from .sources import baixar, pode_acessar


class CampusSource(ABC):
    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.nome = config.get("nome", "Campus")
        self.base_url = config.get("url", "")
        self.user_agent = config.get("user_agent", UA)
        self.verify_ssl = config.get("verify_ssl", True)
        self.delay = config.get("delay", DELAY)
        self.timeout = config.get("timeout", DEFAULT_TIMEOUT)

    def _baixar(self, url: str, tentativas: int = 3) -> requests.Response:
        return baixar(
            url,
            self.verify_ssl,
            tentativas=tentativas,
            user_agent=self.user_agent,
            fonte=self.config,
            max_bytes=MAX_PDF_MB * 1_000_000,
            timeout=int(self.timeout),
        )

    def _pode_acessar(self, url: str) -> bool:
        return pode_acessar(url, self.config)

    @abstractmethod
    def coletar(self) -> CampusData:
        pass


class UnespRegistroSource(CampusSource):
    XAJAX_ENDPOINT = "https://www.registro.unesp.br/biblioteca/xajax/xajax_js/xajax_core.js"
    HASH_FRAGMENTS = {
        "cursos": "#!/cursos",
        "vestibular": "#!/vestibular",
        "noticias": "#!/noticias",
        "editais": "#!/editais",
        "calendario": "#!/calendario",
        "eventos": "#!/eventos",
    }

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.rendered_cache = {}

    def _xajax_call(self, fragment: str) -> str | None:
        try:
            if not self._pode_acessar(self.base_url):
                raise RuntimeError("BLOQUEADO POR ROBOTS")
            payload = {
                "xajax": "exibeCorpo",
                "xajaxargs[]": [fragment],
                "xajaxr": str(int(time.time() * 1000)),
            }
            headers = {
                "User-Agent": self.user_agent,
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Requested-With": "XMLHttpRequest",
            }
            r = requests.post(
                self.base_url,
                data=payload,
                headers=headers,
                timeout=(10, self.timeout),
                verify=self.verify_ssl,
            )
            if r.status_code == 200:
                return r.text
        except Exception:
            return None
        return None

    def _get_rendered_html(self, page_key: str) -> str | None:
        if page_key in self.rendered_cache:
            return self.rendered_cache[page_key]

        fragment = self.HASH_FRAGMENTS.get(page_key)
        if not fragment:
            return None

        html = self._xajax_call(fragment)
        if html:
            self.rendered_cache[page_key] = html
        return html

    def coletar(self) -> CampusData:
        agora = dt.datetime.now().isoformat(timespec="seconds")
        data = CampusData(instituicao=self.nome, atualizado_em=agora)

        cursos_html = self._get_rendered_html("cursos")
        if cursos_html:
            data.cursos = parse_unesp_cursos(cursos_html, self.base_url)

        vestibular_html = self._get_rendered_html("vestibular")
        if vestibular_html:
            data.vestibular = parse_unesp_vestibular(vestibular_html, self.base_url)

        calendario_html = self._get_rendered_html("calendario")
        if calendario_html:
            data.calendarios = parse_unesp_calendarios(calendario_html, self.base_url)

        noticias_html = self._get_rendered_html("noticias")
        if noticias_html:
            data.eventos = parse_unesp_eventos(noticias_html, self.base_url)

        editais_html = self._get_rendered_html("editais")
        if editais_html:
            data.editais = parse_unesp_editais(editais_html, self.base_url)

        return data


class FatecRegistroSource(CampusSource):
    WP_API_BASE = "https://fatecregistro.cps.sp.gov.br/wp-json/wp/v2/"

    PAGE_IDS = {
        "cursos": 4446,
        "vestibular": 3465,
        "calendario": None,
        "fies": None,
    }

    CATEGORIES = {
        "destaque": 4,
        "eventos": 6,
        "fatec": 10,
        "manchete": 5,
        "noticias": 7,
    }

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)

    def _wp_get(self, endpoint: str, params: dict | None = None) -> dict | None:
        try:
            r = self._baixar(self.WP_API_BASE + endpoint)
            if r.status_code == 200:
                return r.json()
        except Exception as exc:
            print(f"Falha ao consultar fonte campus: {type(exc).__name__}")
        return None

    def _wp_get_page(self, page_id: int) -> dict | None:
        return self._wp_get(f"pages/{page_id}")

    def _wp_search_pages(self, search: str) -> list | None:
        return self._wp_get("pages", {"search": search, "per_page": 20})

    def _wp_get_posts(self, categories: list[int], per_page: int = 50) -> list | None:
        cats = ",".join(str(c) for c in categories)
        return self._wp_get("posts", {"categories": cats, "per_page": per_page, "orderby": "date", "order": "desc"})

    def coletar(self) -> CampusData:
        agora = dt.datetime.now().isoformat(timespec="seconds")
        data = CampusData(instituicao=self.nome, atualizado_em=agora)

        cursos_page = self._wp_get_page(self.PAGE_IDS["cursos"])
        if not cursos_page:
            search = self._wp_search_pages("cursos")
            if search:
                cursos_page = search[0]
        if cursos_page:
            data.cursos = parse_fatec_cursos(cursos_page, self.base_url)

        vestibular_page = self._wp_get_page(self.PAGE_IDS["vestibular"])
        if vestibular_page:
            data.vestibular = parse_fatec_vestibular(vestibular_page, self.base_url)

        calendario_pages = self._wp_search_pages("calendario")
        if calendario_pages:
            data.calendarios = parse_fatec_calendarios(calendario_pages, self.base_url)

        fies_pages = self._wp_search_pages("fies")
        if fies_pages:
            data.bolsas = parse_fatec_bolsas(fies_pages, self.base_url)

        posts = self._wp_get_posts(list(self.CATEGORIES.values()))
        if posts:
            data.eventos = parse_fatec_eventos(posts, self.base_url)
            data.editais = parse_fatec_editais(posts, self.base_url)

        return data


class UnivrSource(CampusSource):
    WP_API_BASE = "https://portal.unisepe.com.br/univr/wp-json/wp/v2/"

    PAGE_IDS = {
        "calendario": 1147,
        "editais": 788,
        "fies": 664,
        "estagios": 5084,
        "cpa_noticias": 768,
        "revistas": 4697,
        "ouvidoria": 1559,
    }

    DOMINIOS_EXTRAS = ["portal.unisepe.com.br", "unisepe.com.br"]

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)

    def _wp_get(self, endpoint: str, params: dict | None = None) -> Any | None:
        try:
            r = self._baixar(self.WP_API_BASE + endpoint)
            if r.status_code == 200:
                return r.json()
        except Exception as exc:
            print(f"Falha ao consultar fonte campus: {type(exc).__name__}")
        return None

    def _wp_get_page(self, page_id: int) -> dict | None:
        return self._wp_get(f"pages/{page_id}")

    def _wp_search_pages(self, search: str) -> list | None:
        return self._wp_get("pages", {"search": search, "per_page": 20})

    def coletar(self) -> CampusData:
        agora = dt.datetime.now().isoformat(timespec="seconds")
        data = CampusData(instituicao=self.nome, atualizado_em=agora)

        calendario_page = self._wp_get_page(self.PAGE_IDS["calendario"])
        if calendario_page:
            data.calendarios = parse_univr_calendarios(calendario_page, self.base_url)

        editais_page = self._wp_get_page(self.PAGE_IDS["editais"])
        if editais_page:
            data.editais = parse_univr_editais(editais_page, self.base_url)

        fies_page = self._wp_get_page(self.PAGE_IDS["fies"])
        if fies_page:
            data.bolsas = parse_univr_bolsas(fies_page, self.base_url)

        estagios_page = self._wp_get_page(self.PAGE_IDS["estagios"])
        if estagios_page:
            data.bolsas.extend(parse_univr_estagios(estagios_page, self.base_url))

        vestibular_pages = self._wp_search_pages("vestibular")
        if vestibular_pages:
            data.vestibular = parse_univr_vestibular(vestibular_pages, self.base_url)

        return data


class IfspRegistroSource(CampusSource):
    RSS_URL = "https://rgt.ifsp.edu.br/portal/ultimas-noticias?format=feed&type=rss"
    PAGES = {
        "cursos": "/portal/grp-cursos",
        "calendario": "/portal/calendario-academico",
        "processos_seletivos": "/portal/processos-seletivos",
        "editais_portarias": "/portal/dados-abertos/397-portarias",
        "assistencia": "/portal/assistência-estudantil",
    }

    CATEGORIAS_RELEVANTES = {"Comunicados", "Avisos", "Portarias", "Publicações", "Destacado"}

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)

    def _get_page_html(self, path: str) -> str | None:
        url = urljoin(self.base_url, path)
        try:
            r = self._baixar(url)
            if r.status_code == 200:
                return r.text
        except Exception as exc:
            print(f"Falha ao consultar fonte campus: {type(exc).__name__}")
        return None

    def _get_rss(self) -> str | None:
        try:
            r = self._baixar(self.RSS_URL)
            if r.status_code == 200:
                return r.text
        except Exception as exc:
            print(f"Falha ao consultar fonte campus: {type(exc).__name__}")
        return None

    def coletar(self) -> CampusData:
        agora = dt.datetime.now().isoformat(timespec="seconds")
        data = CampusData(instituicao=self.nome, atualizado_em=agora)

        cursos_html = self._get_page_html(self.PAGES["cursos"])
        if cursos_html:
            data.cursos = parse_ifsp_cursos(cursos_html, self.base_url)

        calendario_html = self._get_page_html(self.PAGES["calendario"])
        if calendario_html:
            data.calendarios = parse_ifsp_calendario(calendario_html, self.base_url)

        processos_html = self._get_page_html(self.PAGES["processos_seletivos"])
        if processos_html:
            data.vestibular = parse_ifsp_vestibular(processos_html, self.base_url)

        rss_xml = self._get_rss()
        if rss_xml:
            eventos, editais = parse_ifsp_rss(rss_xml, self.base_url, self.CATEGORIAS_RELEVANTES)
            data.eventos = eventos
            data.editais = editais

        assistencia_html = self._get_page_html(self.PAGES["assistencia"])
        if assistencia_html:
            data.bolsas = parse_ifsp_bolsas(assistencia_html, self.base_url)

        editais_html = self._get_page_html(self.PAGES["editais_portarias"])
        if editais_html:
            data.editais.extend(parse_ifsp_editais_portarias(editais_html, self.base_url))

        return data


def get_source(config: dict[str, Any]) -> CampusSource:
    nome = config.get("nome", "").lower()
    if "unesp" in nome:
        return UnespRegistroSource(config)
    elif "fatec" in nome:
        return FatecRegistroSource(config)
    elif "univr" in nome:
        return UnivrSource(config)
    elif "ifsp" in nome:
        return IfspRegistroSource(config)
    raise ValueError(f"Fonte desconhecida: {config.get('nome')}")


def get_source_for_config(config: dict[str, Any]) -> CampusSource | None:
    if not config.get("campus"):
        return None
    return get_source(config)