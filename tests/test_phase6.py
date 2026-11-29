from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from api.dependencies import get_session  # noqa: E402
from api.main import app  # noqa: E402
from crawler.persistence.database import create_all_for_tests, make_session_factory  # noqa: E402
from crawler.persistence.models import Evento, Fonte, Institution  # noqa: E402
from crawler.quality.service import DataQualityService  # noqa: E402
from crawler.quality.snapshots import build_snapshot, save_snapshot  # noqa: E402
from crawler.quality.states import (  # noqa: E402
    SOURCE_BLOCKED,
    SOURCE_HEALTHY,
    SOURCE_NO_NEWS,
    VERIFICATION_ESTIMATED,
    VERIFICATION_HUMAN,
    VERIFICATION_PENDING,
    lifecycle_status,
    normalize_source_status,
    verification_status,
)


class Phase6Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.engine = create_engine(f"sqlite:///{Path(cls.tmp.name) / 'phase6.db'}")
        create_all_for_tests(cls.engine)
        cls.factory = make_session_factory(cls.engine)
        cls.session = cls.factory()
        cls.session.add_all([
            Institution(id="i1", nome_oficial="IFSP Campus Registro", cidade="Registro", estado="SP", natureza="publica", abrangencia="regional"),
            Fonte(id="f1", nome="IFSP", url="https://ifsp.edu.br", status="SEM_NOVIDADES", ultima_execucao_sucesso=datetime(2026, 11, 29, 12, tzinfo=timezone.utc)),
            Fonte(id="f2", nome="Bloqueada", url="https://example.org/robots", status="BLOQUEADO_POR_ROBOTS"),
            Evento(
                id="e1",
                titulo="Oficina gratuita",
                categoria="free_course",
                municipio="Registro",
                regional_scope="regional",
                gratuito=True,
                inicio="2027-01-10",
                fim="2027-01-10",
                situacao_publicacao="publicado",
                confianca="conferido",
                evidencia={"url": "https://ifsp.edu.br/edital", "trecho": "Oficina gratuita em Registro."},
            ),
            Evento(id="e2", titulo="Evento de outro campus", municipio="Campinas", regional_scope="out_of_scope", inicio="2027-01-11", fim="2027-01-11", situacao_publicacao="publicado"),
            Evento(id="e3", titulo="Evento sem evidência", municipio="Iguape", regional_scope="regional", inicio="2027-01-12", fim="2027-01-12", situacao_publicacao="publicado", confianca="previsao"),
        ])
        for index in range(205):
            cls.session.add(Evento(
                id=f"p{index}",
                titulo=f"Evento regional {index}",
                municipio="Registro",
                regional_scope="regional",
                inicio="2027-02-01",
                fim="2027-02-01",
                situacao_publicacao="publicado",
            ))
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

    def test_states_are_deterministic(self):
        self.assertEqual(normalize_source_status("SEM_NOVIDADES"), SOURCE_NO_NEWS)
        self.assertEqual(normalize_source_status("BLOQUEADO_POR_ROBOTS"), SOURCE_BLOCKED)
        self.assertEqual(normalize_source_status("OK"), SOURCE_HEALTHY)
        self.assertEqual(verification_status({"confianca": "conferido"}), VERIFICATION_HUMAN)
        self.assertEqual(verification_status({"confianca": "previsao"}), VERIFICATION_ESTIMATED)
        self.assertEqual(verification_status({"titulo": "x"}), VERIFICATION_PENDING)
        self.assertEqual(lifecycle_status({"inicio": "2027-01-01", "fim": "2027-01-02"}), "upcoming")

    def test_quality_and_source_status(self):
        report = DataQualityService(self.session).report(regional_only=True)
        self.assertEqual(report["metrics"]["fontes_sem_novidades"], 1)
        self.assertEqual(report["metrics"]["fontes_bloqueadas"], 1)
        self.assertGreaterEqual(report["metrics"]["registros_pendentes"], 1)
        coverage = self.client.get("/api/v1/intelligence/coverage").json()
        self.assertEqual(coverage["fontes_ativas"], 1)
        self.assertEqual(coverage["fontes_bloqueadas"], 1)

    def test_regional_pagination_filters_before_limit(self):
        response = self.client.get("/api/v1/eventos/proximos?dias=365&page=1&page_size=200")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["pagination"]["total"], 207)
        self.assertEqual(len(body["data"]), 200)
        page2 = self.client.get("/api/v1/eventos/proximos?dias=365&page=2&page_size=200").json()
        self.assertEqual(len(page2["data"]), 7)
        ids = [row["id"] for row in body["data"]]
        self.assertNotIn("e2", ids)

    def test_transparency_endpoints_and_snapshot(self):
        summary = self.client.get("/api/v1/transparency/summary").json()
        self.assertIn("metrics", summary)
        sources = self.client.get("/api/v1/transparency/sources").json()
        self.assertEqual(sources["total"], 2)
        evidence = self.client.get("/api/v1/eventos/e1/evidencias").json()
        self.assertEqual(evidence["verification_status"], VERIFICATION_HUMAN)
        snapshot = build_snapshot(self.session)
        save_snapshot(self.session, snapshot)
        self.session.commit()
        history = self.client.get("/api/v1/transparency/history").json()
        self.assertEqual(history["pagination"]["total"], 1)
        self.assertTrue(history["data"][0]["checksum"])

    def test_openapi_has_transparency_contract(self):
        schema = self.client.get("/openapi.json").json()
        self.assertIn("/api/v1/transparency/quality", schema["paths"])
        self.assertIn("/api/v1/eventos/{evento_id}/evidencias", schema["paths"])


if __name__ == "__main__":
    unittest.main()