from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sdk" / "python"))

from rota_sdk import RotaClient  # noqa: E402

from api.dependencies import get_session  # noqa: E402
from api.main import app  # noqa: E402
from crawler.collectors.social.instagram import (  # noqa: E402
    InstagramCollector,
    MetaBusinessDiscoveryProvider,
)
from crawler.intelligence.deduplication import deduplicate  # noqa: E402
from crawler.intelligence.regional_agent import RegionalEducationAgent  # noqa: E402
from crawler.multimodal.processor import MultimodalExtractionAgent  # noqa: E402
from crawler.persistence.database import create_all_for_tests, make_session_factory  # noqa: E402
from crawler.persistence.models import (  # noqa: E402
    Evento,
    Institution,
    Oportunidade,
    ProcessoSeletivo,
    SocialProfile,
)
from crawler.regional.scope import classify_regional, is_regional_municipio  # noqa: E402
from mcp.server import handle_request  # noqa: E402


class Phase5Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = create_engine(f"sqlite:///{Path(cls.tmp.name) / 'phase5.db'}")
        create_all_for_tests(cls.engine)
        cls.factory = make_session_factory(cls.engine)
        cls.session = cls.factory()
        cls.session.add_all([
            Institution(id="i1", nome_oficial="IFSP Campus Registro", cidade="Registro", estado="SP"),
            Evento(id="e1", titulo="Oficina gratuita", categoria="free_course", municipio="Registro", regional_scope="regional", gratuito=True, inicio="2027-01-10", fim="2027-01-10", situacao_publicacao="publicado"),
            Evento(id="e2", titulo="Evento de outro campus", municipio="Campinas", regional_scope="out_of_scope", inicio="2027-01-11", fim="2027-01-11", situacao_publicacao="publicado"),
            Oportunidade(id="o1", titulo="Bolsa regional", tipo="bolsa", municipio="Iguape", regional_scope="regional", gratuito=True, inscricoes_fim="2027-02-01", situacao="publicado"),
            ProcessoSeletivo(id="p1", instituicao_id="i1", nome="Vestibular IFSP", municipio="Registro", regional_scope="regional", situacao="aberto"),
            SocialProfile(id="sp1", platform="instagram", username="ifsp_registro", url="https://instagram.com/ifsp_registro", status="ativo"),
        ])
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
        app.dependency_overrides.clear()
        cls.session.close()
        cls.engine.dispose()
        cls.tmp.cleanup()

    def test_regional_scope(self):
        self.assertTrue(is_regional_municipio("Registro"))
        self.assertFalse(is_regional_municipio("Campinas"))
        self.assertEqual(classify_regional(municipio="Registro"), "regional")
        self.assertEqual(classify_regional(municipio="Campinas"), "unknown")
        self.assertEqual(classify_regional(online=True, target_audience="comunidade regional"), "regional_online")

    def test_regional_agent_and_taxonomy(self):
        analysis = RegionalEducationAgent().analyze({"title": "Oficina gratuita de tecnologia", "municipio": "Registro"})
        self.assertIn("free_course", analysis.categories)
        self.assertTrue(analysis.public)
        self.assertEqual(analysis.regional_scope, "regional")

    def test_instagram_collector_incremental_and_unavailable(self):
        collector = InstagramCollector()
        first = collector.collect({"username": "ifsp_registro"})
        second = collector.collect({"username": "ifsp_registro"})
        self.assertEqual(first["status"], "ok")
        self.assertEqual(second["posts"], [])
        unavailable = InstagramCollector(MetaBusinessDiscoveryProvider()).collect({"username": "ifsp_registro"})
        self.assertEqual(unavailable["status"], "unavailable")

    def test_multimodal_ocr(self):
        result = MultimodalExtractionAgent().process(caption="Palestra sobre IA", images=[b"fake-image"])
        self.assertIn("Palestra", result.text)
        self.assertGreater(result.ocr_confidence, 0.0)
        self.assertIn("academic_event", result.categories)

    def test_deduplication(self):
        existing = [{"id": "e1", "external_id": "ig-1", "title": "Oficina", "start_date": "2027-01-10"}]
        decision = deduplicate({"external_id": "ig-1", "title": "Oficina"}, existing)
        self.assertTrue(decision.duplicate)
        self.assertEqual(decision.reason, "external_id")

    def test_regional_api_excludes_out_of_scope(self):
        response = self.client.get("/api/v1/eventos?regional_scope=regional")
        self.assertEqual(response.status_code, 200)
        ids = [row["id"] for row in response.json()["data"]]
        self.assertIn("e1", ids)
        self.assertNotIn("e2", ids)
        self.assertEqual(self.client.get("/api/v1/eventos/gratuitos").json()["pagination"]["total"], 1)
        self.assertEqual(self.client.get("/api/v1/intelligence/overview").json()["eventos"], 2)

    def test_feeds_and_social(self):
        feed = self.client.get("/api/v1/feeds/eventos.xml")
        self.assertEqual(feed.status_code, 200)
        self.assertIn("Oficina gratuita", feed.text)
        self.assertEqual(self.client.get("/api/v1/social/profiles").json()["pagination"]["total"], 1)
        self.assertEqual(self.client.get("/api/v1/calendarios/regional.ics").status_code, 200)

    def test_regional_sdk_and_mcp(self):
        captured = {}

        def handler(request):
            captured["url"] = str(request.url)
            return httpx.Response(200, json={"data": [], "pagination": {"page": 1, "page_size": 20, "total": 0, "total_pages": 0}})

        with RotaClient("https://api.example", transport=httpx.MockTransport(handler)) as client:
            client.regional_events(municipio="Registro")
        self.assertIn("regional_scope=regional", captured["url"])
        tools = handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertIn("list_regional_events", [tool["name"] for tool in tools["result"]["tools"]])

    def test_regional_openapi_contract(self):
        schema = self.client.get("/openapi.json").json()
        self.assertIn("/api/v1/eventos/gratuitos", schema["paths"])
        self.assertIn("/api/v1/calendarios/regional.ics", schema["paths"])
        self.assertIn("/api/v1/intelligence/overview", schema["paths"])


if __name__ == "__main__":
    unittest.main()