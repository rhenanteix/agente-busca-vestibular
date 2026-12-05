"""Testes do Agente Escolar do Vale do Ribeira.

Os casos de classificação usam legendas reais validadas em 2026-12-04
nos perfis públicos @unespregistro e @rgtifsp. O caso da Fatec é uma
legenda sintética no mesmo formato, marcada como tal.
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine  # noqa: E402

from crawler.collectors.social.instagram import (  # noqa: E402
    AuthorizedAccountProvider,
    InstagramCollector,
    MetaBusinessDiscoveryProvider,
    MockInstagramProvider,
    create_provider,
)
from crawler.intelligence.agente_escolar import (  # noqa: E402
    analisar_post,
    filtrar_novos,
)
from crawler.persistence.database import create_all_for_tests, make_session_factory  # noqa: E402
from crawler.persistence.models import Evento, Revisao, SocialPost, SocialProfile  # noqa: E402
from crawler.persistence.repositories import EventoRepository  # noqa: E402
from crawler.regional.social_profiles import (  # noqa: E402
    PERFIS_AGENTE_ESCOLAR,
    upsert_social_profiles,
)
from scripts.agente_escolar import rodar  # noqa: E402

PERFIL_UNESP = {
    "username": "unespregistro",
    "instituicao": "UNESP Campus Registro",
    "instituicao_id": "i-unesp-registro",
    "municipio": "Registro",
    "website": "https://www.vunesp.com.br/VNSP2514",
}
PERFIL_IFSP = {
    "username": "rgtifsp",
    "instituicao": "IFSP Campus Registro",
    "instituicao_id": "i-ifsp-registro",
    "municipio": "Registro",
    "website": "https://linktr.ee/ifspcampusregistro",
}
PERFIL_FATEC = {
    "username": "fatecregistro",
    "instituicao": "Fatec Registro",
    "instituicao_id": "i-fatec-registro",
    "municipio": "Registro",
    "website": "https://fatecregistro.cps.sp.gov.br/",
}

# Legenda real, post 02/12/2026, https://www.instagram.com/p/Dgdw4gQjZnB/
LEGENDA_UNESP_ENEM = (
    "Estão abertas as inscrições para o Vestibular Unesp-Enem 2027! 🎓\n\n"
    "A seleção é para quem fez o Exame Nacional do Ensino Médio (Enem) em 2025 e/ou 2026. "
    "São 726 vagas em cursos de 23 cidades de todas as regiões do estado de São Paulo.\n\n"
    "📅 Inscrições até 14 de janeiro de 2027\n"
    "💻 Pelo site da Fundação Vunesp: vunesp.com.br\n\n"
    "Em “Editais e documentos”, no site, estão a resolução e todos os critérios "
    "do processo seletivo.\n\n"
    "Conhece alguém que fez o Enem? Compartilhe este post!\n\n"
    "#unesp #FCAVR #vestibular #enem #vestibularunesp"
)

# Texto real da bio do @rgtifsp, como legenda de post do processo seletivo.
LEGENDA_IFSP_TECNICOS = (
    "Processo Seletivo para Cursos Técnicos Noturnos 2027! Inscrições até 04/12\n"
    "• Edificações • Logística • Mecatrônica"
)

# Legenda real, reel 05/11/2026, sobre o evento de 04/11.
LEGENDA_UNESP_EVENTO = (
    "No dia 4/11, o Câmpus da Unesp de Registro foi palco de dois importantes eventos: "
    "o 10º Encontro de Extensão e a XX Semana Nacional do Livro e da Biblioteca."
)

# Legenda sintética, no formato usado pela Fatec — não é um post real.
LEGENDA_FATEC_SINTETICA = (
    "Vestibular Fatec 2027: inscrições abertas! São 40 vagas para Análise e "
    "Desenvolvimento de Sistemas em Registro. "
    "Inscrições até 09/01/2027 pelo site https://fatecregistro.cps.sp.gov.br/"
)


def _post(external_id: str, legenda: str, published_at: str, permalink: str | None = None):
    return {
        "external_id": external_id,
        "permalink": permalink or f"https://www.instagram.com/p/{external_id}/",
        "caption": legenda,
        "published_at": published_at,
        "media_type": "carousel",
        "image_urls": [],
    }


class AgenteEscolarClassificacaoTest(unittest.TestCase):
    def test_unesp_enem_2027(self):
        item = analisar_post(
            _post("17921060973262998", LEGENDA_UNESP_ENEM, "2026-12-02T15:44:26-03:00"),
            PERFIL_UNESP,
        )
        self.assertIn(item.tipo, ("vestibular", "enem"))
        self.assertIn("vestibular", item.tipos)
        self.assertIn("enem", item.tipos)
        self.assertEqual(item.data_limite, date(2027, 1, 14))
        self.assertEqual(item.vagas, "726")
        self.assertEqual(item.link_oficial, "https://www.vunesp.com.br/VNSP2514")
        self.assertEqual(item.municipio, "Registro")
        self.assertEqual(item.confianca, "alta")
        self.assertFalse(item.precisa_revisao)

        evento = item.to_evento_dict()
        self.assertEqual(evento["id"], "ig-17921060973262998")
        self.assertEqual(evento["categoria"], "admissions")
        self.assertEqual(evento["inicio"], "2027-01-14")
        self.assertEqual(evento["registration_end"], "2027-01-14")
        self.assertEqual(evento["situacao_publicacao"], "publicado")
        self.assertEqual(evento["confianca"], "automatico")
        self.assertEqual(evento["regional_scope"], "regional")

    def test_ifsp_tecnicos_prazo_sem_ano_vai_para_revisao(self):
        item = analisar_post(
            _post("ig-ifsp-1", LEGENDA_IFSP_TECNICOS, "2026-12-01T10:00:00-03:00"),
            PERFIL_IFSP,
        )
        self.assertEqual(item.tipo, "vestibular")
        self.assertEqual(item.data_limite, date(2026, 12, 4))
        self.assertTrue(item.data_sem_ano)
        self.assertEqual(item.confianca, "media")
        self.assertTrue(item.precisa_revisao)
        self.assertTrue(item.revisao_motivo())

        evento = item.to_evento_dict()
        self.assertEqual(evento["situacao_publicacao"], "oculto")
        self.assertEqual(evento["confianca"], "previsao")

    def test_unesp_encontro_extensao_e_evento_nao_prazo(self):
        item = analisar_post(
            _post("ig-unesp-evento", LEGENDA_UNESP_EVENTO, "2026-11-05T09:30:21-03:00"),
            PERFIL_UNESP,
        )
        self.assertIn(item.tipo, ("evento", "extensao"))
        self.assertEqual(item.data_evento, date(2026, 11, 4))
        self.assertIsNone(item.data_limite)

    def test_fatec_sintetica(self):
        item = analisar_post(
            _post("ig-fatec-1", LEGENDA_FATEC_SINTETICA, "2026-12-03T10:00:00-03:00"),
            PERFIL_FATEC,
        )
        self.assertEqual(item.tipo, "vestibular")
        self.assertEqual(item.data_limite, date(2027, 1, 9))
        self.assertEqual(item.vagas, "40")
        self.assertIn("cps.sp.gov.br", item.link_oficial or "")

    def test_legenda_vazia_vai_para_revisao(self):
        item = analisar_post(_post("ig-vazio", "", "2026-12-03T10:00:00-03:00"), PERFIL_UNESP)
        self.assertEqual(item.tipo, "outro")
        self.assertEqual(item.confianca, "baixa")
        self.assertTrue(item.precisa_revisao)

    def test_filtrar_novos_deduplica_por_external_id(self):
        base = analisar_post(
            _post("17921060973262998", LEGENDA_UNESP_ENEM, "2026-12-02T15:44:26-03:00"),
            PERFIL_UNESP,
        )
        copia = analisar_post(
            _post("17921060973262998", LEGENDA_UNESP_ENEM, "2026-12-02T15:44:26-03:00"),
            PERFIL_UNESP,
        )
        outros = analisar_post(
            _post("ig-outro", LEGENDA_UNESP_EVENTO, "2026-11-05T09:30:21-03:00"),
            PERFIL_UNESP,
        )
        novos, duplicados = filtrar_novos([base, copia, outros], [])
        self.assertEqual([item.external_id for item in novos], ["17921060973262998", "ig-outro"])
        self.assertEqual([item.external_id for item in duplicados], ["17921060973262998"])

        novos, duplicados = filtrar_novos(
            [base], [{"external_id": "17921060973262998", "title": base.titulo}]
        )
        self.assertEqual(novos, [])
        self.assertEqual(len(duplicados), 1)


class AgenteEscolarProvedorTest(unittest.TestCase):
    def test_provedores_reais_indisponiveis_sem_token(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("INSTAGRAM_ACCESS_TOKEN", None)
            os.environ.pop("INSTAGRAM_BUSINESS_ACCOUNT_ID", None)
            self.assertFalse(MetaBusinessDiscoveryProvider().available)
            self.assertFalse(AuthorizedAccountProvider().available)
            self.assertRaises(RuntimeError, MetaBusinessDiscoveryProvider().fetch, {"username": "rgtifsp"})
            self.assertIsInstance(create_provider("auto"), MockInstagramProvider)

    def test_business_discovery_com_token_mockado(self):
        payload = {
            "business_discovery": {
                "id": "17841452977284383",
                "media": {
                    "data": [
                        {
                            "id": "18000000000000001",
                            "caption": LEGENDA_IFSP_TECNICOS,
                            "media_type": "CAROUSEL_ALBUM",
                            "permalink": "https://www.instagram.com/p/ABC/",
                            "timestamp": "2026-12-01T10:00:00+0000",
                        }
                    ]
                },
            }
        }
        resposta = mock.Mock(status_code=200)
        resposta.json.return_value = payload
        env = {
            "INSTAGRAM_ACCESS_TOKEN": "token-de-teste",
            "INSTAGRAM_BUSINESS_ACCOUNT_ID": "17841464766971285",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            with mock.patch(
                "crawler.collectors.social.instagram.requests.get",
                return_value=resposta,
            ) as get_mock:
                posts = MetaBusinessDiscoveryProvider().fetch({"username": "rgtifsp"})
        self.assertEqual(len(posts), 1)
        self.assertEqual(posts[0].external_id, "18000000000000001")
        self.assertEqual(posts[0].media_type, "carousel")
        url_chamada = get_mock.call_args.args[0]
        self.assertNotIn("token-de-teste", url_chamada)

    def test_coletor_checkpoint_com_mock(self):
        collector = InstagramCollector()
        primeiro = collector.collect({"username": "rgtifsp"})
        segundo = collector.collect({"username": "rgtifsp"})
        self.assertEqual(primeiro["status"], "ok")
        self.assertEqual(len(primeiro["posts"]), 1)
        self.assertEqual(segundo["posts"], [])


class AgenteEscolarPersistenciaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "agente.db"
        self.engine = create_engine(f"sqlite:///{self.db_path}")
        create_all_for_tests(self.engine)
        self.factory = make_session_factory(self.engine)
        self.session = self.factory()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()
        self.tmp.cleanup()

    def test_upsert_perfis_idempotente(self):
        self.assertEqual(len(PERFIS_AGENTE_ESCOLAR), 3)
        ids = upsert_social_profiles(self.session)
        self.session.commit()
        self.assertEqual(sorted(ids), ["sp-fatecregistro", "sp-rgtifsp", "sp-unespregistro"])
        ids2 = upsert_social_profiles(self.session)
        self.session.commit()
        self.assertEqual(ids, ids2)
        total = self.session.query(SocialProfile).count()
        self.assertEqual(total, 3)

    def test_evento_classificado_aparece_nos_prazos_proximos(self):
        item = analisar_post(
            _post("17921060973262998", LEGENDA_UNESP_ENEM, "2026-12-02T15:44:26-03:00"),
            PERFIL_UNESP,
        )
        self.session.add(Evento(**item.to_evento_dict()))
        self.session.commit()
        proximos = EventoRepository(self.session).list_upcoming(days=60, regional_scope="regional")
        self.assertEqual([row["id"] for row in proximos.data], ["ig-17921060973262998"])

    def test_script_dry_run_e_persist(self):
        resumo = rodar(limit=5, provedor="mock", persist=False)
        self.assertEqual(resumo["provedor"], "mock")
        self.assertEqual(resumo["total_novos"], 3)
        self.assertEqual(len(resumo["perfis"]), 3)

        db_url = f"sqlite:///{self.db_path}"
        with mock.patch.dict(os.environ, {"DATABASE_URL": db_url}, clear=False):
            resumo_persist = rodar(limit=5, provedor="mock", persist=True)
        self.assertEqual(resumo_persist["total_novos"], 3)
        self.assertEqual(self.session.query(SocialProfile).count(), 3)
        self.assertEqual(self.session.query(Evento).count(), 3)
        self.assertEqual(self.session.query(SocialPost).count(), 3)
        self.assertGreaterEqual(self.session.query(Revisao).count(), 1)

        # Segunda rodada não duplica nada.
        with mock.patch.dict(os.environ, {"DATABASE_URL": db_url}, clear=False):
            resumo2 = rodar(limit=5, provedor="mock", persist=True)
        self.assertEqual(resumo2["total_novos"], 0)
        self.assertEqual(self.session.query(Evento).count(), 3)


class AgenteEscolarApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient

        from api.dependencies import get_session
        from api.main import app

        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = create_engine(f"sqlite:///{Path(cls.tmp.name) / 'api.db'}")
        create_all_for_tests(cls.engine)
        cls.factory = make_session_factory(cls.engine)
        cls.session = cls.factory()
        upsert_social_profiles(cls.session)
        cls.session.commit()
        os.environ["ADMIN_API_KEY"] = "test-admin"
        from api.config import load_settings

        load_settings.cache_clear()

        def _override_session():
            yield cls.session

        app.dependency_overrides[get_session] = _override_session
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        from api.main import app

        app.dependency_overrides.clear()
        cls.session.close()
        cls.engine.dispose()
        cls.tmp.cleanup()

    def test_social_profiles_expoe_os_3_perfis(self):
        response = self.client.get("/api/v1/social/profiles")
        self.assertEqual(response.status_code, 200)
        usernames = [row["username"] for row in response.json()["data"]]
        self.assertEqual(usernames, ["fatecregistro", "rgtifsp", "unespregistro"])


if __name__ == "__main__":
    unittest.main()
