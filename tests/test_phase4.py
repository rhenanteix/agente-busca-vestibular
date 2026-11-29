from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sdk" / "python"))

from rota_sdk import RotaClient  # noqa: E402

from api.dependencies import get_session  # noqa: E402
from api.main import app  # noqa: E402
from crawler.adapters import ExamplePublicAdapter, registry  # noqa: E402
from crawler.datasets import dataset_manifest  # noqa: E402
from crawler.persistence.database import create_all_for_tests, make_session_factory  # noqa: E402
from crawler.persistence.models import (  # noqa: E402
    Course,
    Documento,
    Evento,
    Fonte,
    Institution,
    Noticia,
    Oportunidade,
    ProcessoSeletivo,
    Programa,
)
from crawler.privacy import redact_text  # noqa: E402
from mcp.server import handle_request  # noqa: E402


class Phase4Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = create_engine(f"sqlite:///{Path(cls.tmp.name) / 'phase4.db'}")
        create_all_for_tests(cls.engine)
        cls.factory = make_session_factory(cls.engine)
        cls.session = cls.factory()
        cls.session.add_all([
            Institution(id="i1", nome_oficial="UNESP", cidade="Registro", estado="SP", situacao="ativa"),
            Fonte(id="f1", nome="UNESP", url="https://unesp.br", status="OK"),
            ProcessoSeletivo(id="p1", instituicao_id="i1", nome="Vestibular 2027", situacao="aberto"),
            Documento(id="d1", instituicao_id="i1", titulo="Edital 2027", url="https://unesp.br/edital", tipo="edital", situacao="ativo"),
            Oportunidade(id="o1", instituicao_id="i1", tipo="curso_gratuito", titulo="Curso gratuito", gratuito=True, situacao="publicado"),
            Programa(id="pr1", instituicao_id="i1", nome="Programa de bolsas", tipo="bolsa", gratuito=True),
            Noticia(id="n1", instituicao_id="i1", titulo="Notícia", url="https://unesp.br/noticia", publicado_em="2026-11-01"),
            Evento(id="e1", instituicao_id="i1", titulo="Feira", inicio="2027-01-01", fim="2027-01-02", situacao_publicacao="publicado"),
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

    def test_adapter_registry(self):
        adapter = registry.get("example-public")
        self.assertIsInstance(adapter, ExamplePublicAdapter)
        self.assertTrue(adapter.spec.enabled)
        self.assertEqual(adapter.collect({})[0]["instituicao"]["id"], "i-exemplo")

    def test_education_endpoints(self):
        response = self.client.get("/api/v1/oportunidades")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["pagination"]["total"], 1)
        self.assertEqual(self.client.get("/api/v1/programas").json()["pagination"]["total"], 1)
        self.assertEqual(self.client.get("/api/v1/noticias").json()["pagination"]["total"], 1)
        self.assertEqual(self.client.get("/api/v1/processos-seletivos").json()["pagination"]["total"], 1)
        self.assertGreaterEqual(self.client.get("/api/v1/metadata/coverage").json()["instituicoes"], 1)

    def test_datasets_and_changes(self):
        manifest = self.client.get("/api/v1/datasets").json()
        self.assertIn("instituicoes", [item["id"] for item in manifest])
        dataset = self.client.get("/api/v1/datasets/instituicoes?fmt=json")
        self.assertEqual(dataset.status_code, 200)
        etag = dataset.headers["etag"]
        cached = self.client.get("/api/v1/datasets/instituicoes", headers={"If-None-Match": etag})
        self.assertEqual(cached.status_code, 304)
        changes = self.client.get("/api/v1/changes").json()
        self.assertTrue(any(item["entity_type"] == "opportunity" for item in changes))

    def test_dataset_checksum_and_privacy(self):
        rows = dataset_manifest(self.session)
        self.assertTrue(all(row["checksum_sha256"] for row in rows))
        self.assertEqual(redact_text("CPF 123.456.789-00"), "CPF [CPF REDACTED]")

    def test_python_sdk(self):
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"data": [{"id": "i1"}], "pagination": {"page": 1, "page_size": 20, "total": 1, "total_pages": 1}}))
        with RotaClient("https://api.example", transport=transport) as client:
            page = client.institutions(cidade="Registro")
        self.assertEqual(page["data"][0]["id"], "i1")

    def test_mcp_initialize_and_tools(self):
        response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(response["result"]["protocolVersion"], "2024-11-05")
        tools = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertIn("list_institutions", [tool["name"] for tool in tools["result"]["tools"]])

    def test_cli_health(self):
        class FakeClient:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return None

            def health(self):
                return {"status": "ok"}

        with patch("cli.rota._client", return_value=FakeClient()):
            from cli.rota import main

            self.assertEqual(main(["--format", "json", "api", "health"]), 0)

    def test_end_to_end_adapter_to_sdk(self):
        record = ExamplePublicAdapter().collect({})[0]
        self.session.add(Institution(id=record["instituicao"]["id"], nome_oficial=record["instituicao"]["nome_oficial"]))
        self.session.add(Course(id=record["curso"]["id"], instituicao_id=record["instituicao"]["id"], nome=record["curso"]["nome"]))
        self.session.commit()
        def handler(request):
            response = self.client.request(request.method, request.url.path, params=dict(request.url.params))
            return httpx.Response(response.status_code, json=response.json())

        with RotaClient("http://test", transport=httpx.MockTransport(handler)) as client:
            page = client.courses()
        self.assertTrue(any(item["id"] == "curso-exemplo" for item in page["data"]))

    def test_openapi_contract(self):
        schema = self.client.get("/openapi.json").json()
        self.assertIn("/api/v1/oportunidades", schema["paths"])
        self.assertIn("/api/v1/datasets/{dataset_id}", schema["paths"])
        self.assertTrue(schema["paths"]["/api/v1/instituicoes"]["get"]["operationId"])


if __name__ == "__main__":
    unittest.main()