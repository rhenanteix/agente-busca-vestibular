from __future__ import annotations

import unittest

import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from crawler.cache import fetch
from crawler.jobs import (
    STATUS_COMPLETED,
    STATUS_RUNNING,
    claim_job,
    complete_job,
    create_job,
    recover_abandoned,
)
from crawler.persistence.database import create_all_for_tests, make_session_factory
from crawler.persistence.models import Evento, Fonte
from crawler.services.review import apply_review


class Phase2JobsTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        create_all_for_tests(self.engine)
        self.session: Session = make_session_factory(self.engine)()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_job_lifecycle(self):
        create_job(self.session, tipo="crawl", fonte="UNESP", prioridade=1)
        self.session.commit()
        claimed = claim_job(self.session, worker_id="w1")
        self.assertIsNotNone(claimed)
        self.assertEqual(claimed.status, STATUS_RUNNING)
        self.assertEqual(claimed.tentativas, 1)
        complete_job(self.session, claimed.id, {"ok": True})
        self.session.commit()
        self.assertEqual(self.session.get(type(claimed), claimed.id).status, STATUS_COMPLETED)

    def test_recover_abandoned(self):
        create_job(self.session, tipo="crawl")
        self.session.commit()
        claim_job(self.session)
        self.session.commit()
        self.assertEqual(recover_abandoned(self.session, lease_minutes=-11), 1)


class FakeResponse:
    def __init__(self, status_code=200, content=b"", headers=None):
        self.status_code = status_code
        self._content = content
        self.headers = headers or {}

    @property
    def content(self):
        return self._content

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


class FakeHttp:
    def __init__(self, responses):
        self.responses = list(responses)

    def get(self, url, **kwargs):
        return self.responses.pop(0)


class Phase2CacheTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        create_all_for_tests(self.engine)
        self.session = make_session_factory(self.engine)()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_etag_revalidation(self):
        http = FakeHttp([
            FakeResponse(200, b"conteudo", {"ETag": '"abc"', "Content-Type": "text/html"}),
            FakeResponse(304),
        ])
        first = fetch(self.session, "https://example.com", session_http=http)
        self.session.commit()
        self.assertFalse(first.not_modified)
        second = fetch(self.session, "https://example.com", session_http=http)
        self.assertTrue(second.not_modified)


class Phase2ReviewTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        create_all_for_tests(self.engine)
        self.session = make_session_factory(self.engine)()
        self.session.add(Fonte(id="f1", nome="Fonte", url="https://example.com"))
        self.session.add(Evento(
            id="e1",
            fonte_id="f1",
            titulo="Evento",
            status="automatico",
            confianca="automatico",
            situacao_publicacao="publicado",
        ))
        self.session.commit()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_confirmar_gera_historico(self):
        evento = apply_review(self.session, "e1", "confirmar", "edital oficial")
        self.session.commit()
        self.assertEqual(evento.status, "conferido")
        self.assertEqual(evento.situacao_publicacao, "publicado")
        self.assertEqual(len(evento.historico), 1)

    def test_cancelar_exige_observacao(self):
        with self.assertRaises(ValueError):
            apply_review(self.session, "e1", "cancelar")


if __name__ == "__main__":
    unittest.main()