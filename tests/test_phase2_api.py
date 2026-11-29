from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from api.dependencies import get_session
from api.main import app
from crawler.persistence.database import create_all_for_tests, make_session_factory
from crawler.persistence.models import (
    Bolsa,
    Calendario,
    Course,
    Documento,
    Evento,
    Fonte,
    Institution,
    ProcessoSeletivo,
)


class Phase2ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmp.name) / "phase2.db"
        cls.engine = create_engine(f"sqlite:///{cls.db_path}")
        create_all_for_tests(cls.engine)
        cls.factory = make_session_factory(cls.engine)
        cls.session = cls.factory()
        cls.session.add_all([
            Institution(id="i1", nome_oficial="UNESP", cidade="Registro", estado="SP", situacao="ativa"),
            Fonte(id="f1", nome="UNESP", url="https://unesp.br", status="OK"),
            Evento(
                id="e1",
                instituicao_id="i1",
                fonte_id="f1",
                categoria="inscricao",
                tipo="inscricao",
                titulo="Inscrições abertas",
                inicio="2027-01-01",
                fim="2027-01-10",
                status="automatico",
                confianca="automatico",
                situacao_publicacao="publicado",
            ),
            Course(id="c1", instituicao_id="i1", nome="Pedagogia", grau="graduação", situacao="ativo"),
            ProcessoSeletivo(id="p1", instituicao_id="i1", nome="Vestibular 2027", situacao="previsto"),
            Documento(id="d1", instituicao_id="i1", titulo="Edital 2027", url="https://unesp.br/edital", situacao="ativo"),
            Bolsa(id="b1", instituicao_id="i1", nome="Bolsa social", situacao="previsto"),
            Calendario(id="cal1", instituicao_id="i1", ano=2027, semestre=1),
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

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_public_listagens(self):
        response = self.client.get("/api/v1/instituicoes")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["pagination"]["total"], 1)
        response = self.client.get("/api/v1/eventos")
        self.assertEqual(response.json()["pagination"]["total"], 1)

    def test_agenda_export_csv(self):
        response = self.client.get("/api/v1/agenda/export/csv")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response.headers["content-type"])
        self.assertIn("Inscrições abertas", response.text)

    def test_admin_requires_api_key(self):
        response = self.client.get("/api/v1/admin/fontes")
        self.assertEqual(response.status_code, 401)
        response = self.client.get("/api/v1/admin/fontes", headers={"X-API-Key": "test-admin"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["pagination"]["total"], 1)


if __name__ == "__main__":
    unittest.main()