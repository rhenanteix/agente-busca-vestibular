import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

import requests

from crawler.database import conectar
from crawler.monitor import due, error_status, finish, setup, source, start
from crawler.reliability import now


class TestMonitor(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.con = conectar(":memory:")

    def test_setup_cria_tabelas(self):
        setup(self.con)
        tables = {r[0] for r in self.con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("execucoes", tables)
        self.assertIn("fontes_estado", tables)
        self.assertIn("fontes_execucoes", tables)

    def test_setup_migra_fontes_estado_antigo(self):
        self.con.execute(
            "CREATE TABLE fontes_estado (url TEXT PRIMARY KEY, nome TEXT, status TEXT, "
            "ultimo_sucesso TEXT, ultima_falha TEXT, falhas_consecutivas INTEGER DEFAULT 0, "
            "erro TEXT, atualizado_em TEXT)"
        )
        setup(self.con)
        cols = {r[1] for r in self.con.execute("PRAGMA table_info(fontes_estado)")}
        self.assertIn("estrategia", cols)
        self.assertIn("falha_maxima", cols)
        self.assertIn("ultimo_registro", cols)

    def test_start_registra_inicio(self):
        setup(self.con)
        run = start(self.con)
        self.assertIsInstance(run, int)
        row = self.con.execute("SELECT inicio,fim,duracao,status FROM execucoes WHERE id=?", (run,)).fetchone()
        self.assertIsNotNone(row)
        self.assertIsNotNone(row[0])
        self.assertIsNone(row[1])
        self.assertEqual(row[2], None)
        self.assertEqual(row[3], "EXECUTANDO")

    def test_due_sem_registro_retorna_true(self):
        setup(self.con)
        f = {"url": "https://exemplo.com/x", "intervalo_coleta_horas": 24}
        self.assertTrue(due(self.con, f))

    def test_due_dentro_do_intervalo_retorna_false(self):
        setup(self.con)
        f = {"url": "https://exemplo.com/y", "intervalo_coleta_horas": 24}
        self.con.execute("INSERT INTO fontes_estado(url,nome,status,atualizado_em) VALUES(?,?,?,?)",
                         (f["url"], "x", "OK", now()))
        self.assertFalse(due(self.con, f))

    def test_due_fora_do_intervalo_retorna_true(self):
        setup(self.con)
        f = {"url": "https://exemplo.com/z", "intervalo_coleta_horas": 1}
        antigo = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)).isoformat(timespec="seconds")
        self.con.execute("INSERT INTO fontes_estado(url,nome,status,atualizado_em) VALUES(?,?,?,?)",
                         (f["url"], "x", "OK", antigo))
        self.assertTrue(due(self.con, f))

    def test_source_registra_sucesso_e_falha(self):
        setup(self.con)
        run = start(self.con)
        f = {"url": "https://exemplo.com/f1", "nome": "Fonte 1", "intervalo_coleta_horas": 0}
        begin = now()
        source(self.con, run, f, begin, events=3, news=2, links=1)
        row = self.con.execute("SELECT status,eventos,novidades,links,erro FROM fontes_execucoes WHERE url=?",
                               (f["url"],)).fetchone()
        self.assertEqual(row, ("OK", 3, 2, 1, ""))
        estado = self.con.execute("SELECT status,falhas_consecutivas,ultimo_sucesso FROM fontes_estado WHERE url=?",
                                  (f["url"],)).fetchone()
        self.assertEqual(estado[0], "OK")
        self.assertEqual(estado[1], 0)
        self.assertIsNotNone(estado[2])

    def test_source_registra_falha_e_incrementa_consecutivas(self):
        setup(self.con)
        run = start(self.con)
        f = {"url": "https://exemplo.com/f2", "nome": "Fonte 2", "intervalo_coleta_horas": 0}
        begin = now()
        source(self.con, run, f, begin, events=0, news=0, links=0,
               error=requests.exceptions.Timeout("tempo esgotado"))
        row = self.con.execute("SELECT status,falhas,erro FROM fontes_execucoes WHERE url=?", (f["url"],)).fetchone()
        self.assertEqual(row[0], "TIMEOUT")
        self.assertIn("tempo esgotado", row[2])
        estado = self.con.execute("SELECT falhas_consecutivas,ultima_falha FROM fontes_estado WHERE url=?",
                                  (f["url"],)).fetchone()
        self.assertEqual(estado[0], 1)
        self.assertIsNotNone(estado[1])

    def test_error_status_mapeia_erros(self):
        self.assertEqual(error_status(__import__("requests").exceptions.SSLError("x")), "SSL_ERROR")
        self.assertEqual(error_status(__import__("requests").exceptions.Timeout("x")), "TIMEOUT")
        self.assertEqual(error_status(RuntimeError("BLOQUEADO_POR_ROBOTS")), "BLOQUEADO_POR_ROBOTS")
        self.assertEqual(error_status(RuntimeError("PARSE_ERROR")), "PARSE_ERROR")
        self.assertEqual(error_status(RuntimeError("PDF_SEM_TEXTO")), "PDF_SEM_TEXTO")
        self.assertEqual(error_status(RuntimeError("outro erro qualquer")), "ERRO")

    def test_finish_finaliza_execucao_e_gera_arquivos(self):
        setup(self.con)
        run = start(self.con)
        f = {"url": "https://exemplo.com/f3", "nome": "Fonte 3", "intervalo_coleta_horas": 0}
        begin = now()
        source(self.con, run, f, begin, events=1, news=1, links=0)
        finish(self.con, run, self.tmp)
        exec_row = self.con.execute("SELECT status,fim,duracao,eventos,novidades,links,falhas FROM execucoes WHERE id=?",
                                    (run,)).fetchone()
        self.assertEqual(exec_row[0], "OK")
        self.assertIsNotNone(exec_row[1])
        self.assertIsNotNone(exec_row[2])
        self.assertEqual(exec_row[3:], (1, 1, 0, 0))
        fontes_json = json.loads((self.tmp / "fontes.json").read_text(encoding="utf-8"))
        self.assertIn("atualizado_em", fontes_json)
        self.assertEqual(len(fontes_json["fontes"]), 1)
        fontes_txt = (self.tmp / "fontes.txt").read_text(encoding="utf-8")
        self.assertIn("Fonte 3", fontes_txt)

    def tearDown(self):
        self.con.close()
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
