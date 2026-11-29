import json
import unittest
from unittest.mock import MagicMock, patch

from crawler.sources import HttpPolicyError, baixar, validar_destino


class TestHttpSecurity(unittest.TestCase):
    def test_bloqueia_loopback(self):
        with self.assertRaises(HttpPolicyError):
            validar_destino("http://127.0.0.1/x")

    def test_bloqueia_private_literal(self):
        with self.assertRaises(HttpPolicyError):
            validar_destino("http://10.0.0.1/x")

    def test_redirect_invalido_bloqueado(self):
        fonte = {"nome": "x", "delay": 0}
        with patch("crawler.sources.requests.get") as get:
            get.return_value = MagicMock(status_code=302, headers={"Location": "http://127.0.0.1/x"})
            with self.assertRaises(HttpPolicyError):
                baixar("https://example.com/x", fonte=fonte, max_bytes=100, tentativas=1)

    def test_limite_tamanho(self):
        fonte = {"nome": "x", "delay": 0}
        with patch("crawler.sources.requests.get") as get:
            resp = MagicMock(status_code=200, headers={"Content-Type": "text/html"})
            resp.iter_content.return_value = [b"a" * 200]
            get.return_value = resp
            with self.assertRaises(HttpPolicyError):
                baixar("https://example.com/x", fonte=fonte, max_bytes=10, tentativas=1)


if __name__ == "__main__":
    unittest.main()