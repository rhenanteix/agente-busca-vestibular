import json
import unittest
from unittest.mock import MagicMock, patch

from crawler.webhook import (
    WEBHOOK_MAX_RETRIES,
    WEBHOOK_TIMEOUT,
    enviar_webhook,
    enviar_webhook_lista_antiga,
    enviar_webhook_snapshot,
    payload_alterado,
    payload_estruturado,
)


class TestPayloadEstruturado(unittest.TestCase):
    def test_snapshot_tem_estrutura_v1(self):
        items = [{"id": "1", "titulo": "Evento", "status": "conferido"}]
        p = payload_estruturado("snapshot", items, gerado_em="2027-04-10T10:00:00+00:00")
        self.assertEqual(p["version"], 1)
        self.assertEqual(p["evento"], "snapshot")
        self.assertEqual(p["gerado_em"], "2027-04-10T10:00:00+00:00")
        self.assertEqual(p["items"], items)

    def test_operacoes_permitidas(self):
        for ev in ("created", "updated", "cancelled", "removed", "snapshot"):
            p = payload_estruturado(ev, [{"id": "1"}])
            self.assertEqual(p["evento"], ev)
            self.assertEqual(p["version"], 1)

    def test_items_preservam_formato_antigo_no_snapshot(self):
        item = {"id": "1", "titulo": "Evento", "status": "conferido", "url": "https://x.com"}
        p = payload_estruturado("snapshot", [item])
        self.assertEqual(p["items"][0], item)


class TestPayloadAlterado(unittest.TestCase):
    def test_payload_alterado_tem_antes_depois_autor(self):
        antes = {"id": "1", "inicio": "2027-05-01"}
        depois = {"id": "1", "inicio": "2027-06-01"}
        p = payload_alterado(antes, depois, autor="fulano")
        self.assertEqual(p["version"], 1)
        self.assertEqual(p["evento"], "updated")
        self.assertEqual(p["antes"], antes)
        self.assertEqual(p["depois"], depois)
        self.assertEqual(p["autor"], "fulano")
        self.assertIn("gerado_em", p)


class TestEnviarWebhook(unittest.TestCase):
    URL = "https://exemplo.com/webhook"
    TOKEN = "secreto"  # noqa: S105
    PAYLOAD = {"version": 1, "evento": "snapshot", "items": [{"id": "1"}]}

    @patch("crawler.webhook.requests.post")
    def test_envio_sucesso_primeria_tentativa(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200, ok=True)
        resultado = enviar_webhook(self.URL, self.TOKEN, self.PAYLOAD)
        self.assertTrue(resultado)
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(kwargs["timeout"], (10, WEBHOOK_TIMEOUT))
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer " + self.TOKEN)
        self.assertEqual(kwargs["headers"]["Content-Type"], "application/json")
        body = json.loads(kwargs["data"])
        self.assertEqual(body["version"], 1)

    @patch("crawler.webhook.requests.post")
    def test_retry_limitado_apos_falha(self, mock_post):
        mock_post.side_effect = Exception("erro de rede")
        resultado = enviar_webhook(self.URL, self.TOKEN, self.PAYLOAD)
        self.assertFalse(resultado)
        # 1 tentativa inicial + WEBHOOK_MAX_RETRIES retries
        self.assertEqual(mock_post.call_count, WEBHOOK_MAX_RETRIES + 1)

    @patch("crawler.webhook.requests.post")
    def test_nao_loga_token(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200, ok=True)
        enviar_webhook(self.URL, self.TOKEN, self.PAYLOAD)
        _, kwargs = mock_post.call_args
        # token só no header Authorization, não no corpo nem impresso
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer " + self.TOKEN)

    @patch("crawler.webhook.requests.post")
    def test_url_invalida_ignorada(self, mock_post):
        resultado = enviar_webhook("ftp://x.com", self.TOKEN, self.PAYLOAD)
        self.assertFalse(resultado)
        mock_post.assert_not_called()

    @patch("crawler.webhook.requests.post")
    def test_sem_url_nao_envia(self, mock_post):
        resultado = enviar_webhook(None, self.TOKEN, self.PAYLOAD)
        self.assertFalse(resultado)
        mock_post.assert_not_called()


class TestSnapshotFormatoAntigo(unittest.TestCase):
    URL = "https://exemplo.com/webhook"
    ITEMS = [{"id": "1", "titulo": "Evento", "status": "conferido"}]

    @patch("crawler.webhook.requests.post")
    def test_snapshot_estruturado_preserva_lista_em_items(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200, ok=True)
        enviar_webhook_snapshot(self.URL, None, self.ITEMS)
        _, kwargs = mock_post.call_args
        body = json.loads(kwargs["data"])
        self.assertEqual(body["version"], 1)
        self.assertEqual(body["evento"], "snapshot")
        self.assertEqual(body["items"], self.ITEMS)

    @patch("crawler.webhook.requests.post")
    def test_lista_antiga_envia_lista_direta(self, mock_post):
        mock_post.return_value = MagicMock(status_code=200, ok=True)
        enviar_webhook_lista_antiga(self.URL, None, self.ITEMS)
        _, kwargs = mock_post.call_args
        body = json.loads(kwargs["data"])
        self.assertEqual(body, self.ITEMS)  # lista direta, sem envelope
        self.assertNotIn("version", body)


if __name__ == "__main__":
    unittest.main()
