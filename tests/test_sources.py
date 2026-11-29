import unittest
from unittest.mock import patch, MagicMock

import requests

from crawler import sources
from crawler.sources import pode_acessar, baixar, host


class TestSources(unittest.TestCase):
    def setUp(self):
        sources._robots.clear()
        self.fonte = {"url": "https://exemplo.com/", "nome": "Exemplo", "verify_ssl": True}

    @patch("crawler.sources.requests.get")
    def test_pode_acessar_robots_200_permite(self, mock_get):
        mock_get.return_value = MagicMock(status_code=200, text="User-agent: *\nAllow: /")
        self.assertTrue(pode_acessar("https://exemplo.com/page", self.fonte))

    @patch("crawler.sources.requests.get")
    def test_pode_acessar_robots_403_bloqueia_tudo(self, mock_get):
        mock_get.return_value = MagicMock(status_code=403)
        self.assertFalse(pode_acessar("https://exemplo.com/page", self.fonte))

    @patch("crawler.sources.requests.get")
    def test_pode_acessar_robots_401_bloqueia_tudo(self, mock_get):
        mock_get.return_value = MagicMock(status_code=401)
        self.assertFalse(pode_acessar("https://exemplo.com/page", self.fonte))

    @patch("crawler.sources.requests.get")
    def test_pode_acessar_robots_indisponivel_levanta(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError("sem rede")
        with self.assertRaises(requests.exceptions.ConnectionError):
            pode_acessar("https://exemplo.com/page", self.fonte)

    @patch("crawler.sources.requests.get")
    def test_baixar_timeout_em_todas_chamadas(self, mock_get):
        mock_get.return_value = MagicMock(status_code=200, content=b"ok", headers={})
        r = baixar("https://exemplo.com/", verify=True, tentativas=2)
        self.assertEqual(r.status_code, 200)
        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["timeout"], (10, 25))
        self.assertIn("User-Agent", kwargs["headers"])

    def test_host_remove_www(self):
        self.assertEqual(host("https://www.exemplo.com/path"), "exemplo.com")
        self.assertEqual(host("https://exemplo.com/"), "exemplo.com")


if __name__ == "__main__":
    unittest.main()
