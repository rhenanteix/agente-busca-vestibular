import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from crawler.common import csv_seguro, safe_json_embed
from crawler.database import conectar, salvar
from crawler.export import exportar


class TestSecurityExports(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        import crawler.export as ex
        ex.SAIDA = self.tmp
        self.con = conectar(":memory:")

    def test_json_embed_bloqueia_script(self):
        texto = safe_json_embed({"x": "</script><script>alert(1)</script>"})
        self.assertNotIn("</script>", texto)
        self.assertIn("\\u003c", texto)

    def test_csv_formula_escape(self):
        self.assertEqual(csv_seguro("=1+1"), "'=1+1")
        self.assertEqual(csv_seguro("normal"), "normal")

    def test_painel_nao_contem_script_injetado(self):
        e = {
            "escopo": "regional", "instituicao": "</script><script>alert(1)</script>",
            "tipo": "inscricao", "titulo": "x", "inicio": "2027-05-01", "fim": "2027-05-01",
            "url": "https://example.com/x", "fonte_url": "https://example.com/x",
            "fonte_titulo": "x", "trecho": "x", "status": "automatico", "verificado": 0,
        }
        salvar(self.con, [e], "2027-04-10T10:00:00+00:00")
        exportar(self.con, dt.date(2027, 4, 10), todos=True)
        html = (self.tmp / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("</script><script>alert(1)</script>", html)

    def tearDown(self):
        self.con.close()


if __name__ == "__main__":
    unittest.main()