import datetime as dt
import sqlite3
import unittest

from crawler.database import conectar
from crawler.reliability import (
    STATUSES,
    TYPES,
    audit,
    identity,
    migrate,
    now,
    record,
    validate_event,
)

BASE_EVENT = {
    "instituicao": "IFSP",
    "tipo": "inscricao",
    "titulo": "Vestibular 2027",
    "inicio": "2027-05-01",
    "fim": "2027-05-10",
    "url": "https://example.com/edital",
    "fonte_url": "https://example.com/edital",
    "status": "automatico",
}


def fresh_con():
    return conectar(":memory:")


class TestStatussValidos(unittest.TestCase):
    def test_statuses_permitidos(self):
        self.assertEqual(
            STATUSES,
            {"conferido", "previsao", "automatico", "desatualizado", "cancelado", "alterado"},
        )

    def test_tipos_permitidos(self):
        self.assertIn("inscricao", TYPES)
        self.assertIn("evento", TYPES)


class TestValidateEvent(unittest.TestCase):
    def test_evento_valido(self):
        validate_event(dict(BASE_EVENT))

    def test_status_invalido_rejeitado(self):
        e = dict(BASE_EVENT, status="invalido")
        with self.assertRaises(ValueError):
            validate_event(e)

    def test_fim_antes_do_inicio_rejeitado(self):
        e = dict(BASE_EVENT, inicio="2027-05-10", fim="2027-05-01")
        with self.assertRaises(ValueError):
            validate_event(e)

    def test_data_fora_da_janela_rejeitada(self):
        e = dict(BASE_EVENT, inicio="2030-01-01", fim="2030-01-02")
        with self.assertRaises(ValueError):
            validate_event(e)

    def test_tipo_invalido_rejeitado(self):
        e = dict(BASE_EVENT, tipo="inexistente")
        with self.assertRaises(ValueError):
            validate_event(e)

    def test_instituicao_vazia_rejeitada(self):
        e = dict(BASE_EVENT, instituicao="")
        with self.assertRaises(ValueError):
            validate_event(e)

    def test_esquema_invalido_rejeitado(self):
        e = dict(BASE_EVENT, url="ftp://example.com/x", fonte_url="ftp://example.com/x")
        with self.assertRaises(ValueError):
            validate_event(e)

    def test_data_impossivel_rejeitada(self):
        e = dict(BASE_EVENT, inicio="2027-02-30", fim="2027-02-30")
        with self.assertRaises(ValueError):
            validate_event(e)


class TestIdentity(unittest.TestCase):
    def test_identidade_deterministica(self):
        a = identity(dict(BASE_EVENT))
        b = identity(dict(BASE_EVENT))
        self.assertEqual(a, b)
        self.assertEqual(len(a), 64)

    def test_datas_sao_retiradas_da_identidade(self):
        e1 = dict(BASE_EVENT, titulo="Vestibular 2027 de 01 a 10 de maio")
        e2 = dict(BASE_EVENT, titulo="Vestibular 2027 de 15 a 20 de junho")
        self.assertEqual(identity(e1), identity(e2))

    def test_mesma_instituicao_tipo_diferente_titulo_muda(self):
        e1 = dict(BASE_EVENT, titulo="Vestibular 2027")
        e2 = dict(BASE_EVENT, titulo="Outro evento")
        self.assertNotEqual(identity(e1), identity(e2))


class TestAudit(unittest.TestCase):
    def test_audit_grava_historico(self):
        con = fresh_con()
        migrate(con)
        con.execute(
            "INSERT INTO eventos(id,instituicao,tipo,titulo,inicio,fim,url,status,confianca,"
            "fonte_url,fonte_titulo,primeira_verificacao,ultima_verificacao,observacao,ativo,identidade,trecho,ano)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("evt1", "IFSP", "inscricao", "Vestibular", "2027-05-01", "2027-05-10",
             "https://x.com", "automatico", "automatico", "https://x.com", "IFSP",
             now(), now(), "", 1, "ident", "Vestibular", 2027),
        )
        before = {"inicio": "2027-05-01"}
        after = {"inicio": "2027-05-02"}
        audit(con, "evt1", "alterado", before, after, now(), "revisor")
        rows = con.execute("SELECT acao, antes, depois, autor FROM historico WHERE evento_id='evt1'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "alterado")
        self.assertEqual(rows[0][3], "revisor")


class TestRecord(unittest.TestCase):
    def test_record_retorna_dict(self):
        con = fresh_con()
        migrate(con)
        con.execute(
            "INSERT INTO eventos(id,instituicao,tipo,titulo,inicio,fim,url,status,confianca,"
            "fonte_url,fonte_titulo,primeira_verificacao,ultima_verificacao,observacao,ativo,identidade,trecho,ano)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("evt1", "IFSP", "inscricao", "Vestibular", "2027-05-01", "2027-05-10",
             "https://x.com", "automatico", "automatico", "https://x.com", "IFSP",
             now(), now(), "", 1, "ident", "Vestibular", 2027),
        )
        r = record(con, "evt1")
        self.assertIsNotNone(r)
        self.assertEqual(r["id"], "evt1")
        self.assertEqual(r["instituicao"], "IFSP")
        self.assertIsNone(record(con, "nao_existe"))


class TestMigrate(unittest.TestCase):
    def test_migrate_adiciona_colunas_novas(self):
        con = sqlite3.connect(":memory:")
        con.execute(
            "CREATE TABLE eventos("
            "id TEXT PRIMARY KEY, escopo TEXT, instituicao TEXT, tipo TEXT, titulo TEXT,"
            "inicio TEXT, fim TEXT, url TEXT, verificado INTEGER DEFAULT 0, obs TEXT,"
            "primeira_vez TEXT, ultima_vez TEXT)"
        )
        migrate(con)
        cols = {r[1] for r in con.execute("PRAGMA table_info(eventos)")}
        for col in ("status", "confianca", "fonte_url", "fonte_titulo",
                    "primeira_verificacao", "ultima_verificacao", "data_alterada_em",
                    "observacao", "ativo", "identidade", "revisado_em", "trecho", "ano"):
            self.assertIn(col, cols)

    def test_migrate_cria_tabela_historico(self):
        con = sqlite3.connect(":memory:")
        con.execute(
            "CREATE TABLE eventos("
            "id TEXT PRIMARY KEY, escopo TEXT, instituicao TEXT, tipo TEXT, titulo TEXT,"
            "inicio TEXT, fim TEXT, url TEXT, verificado INTEGER DEFAULT 0, obs TEXT,"
            "primeira_vez TEXT, ultima_vez TEXT)"
        )
        migrate(con)
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("historico", tables)

    def test_migrate_nao_apaga_eventos_existentes(self):
        con = sqlite3.connect(":memory:")
        con.execute(
            "CREATE TABLE eventos("
            "id TEXT PRIMARY KEY, escopo TEXT, instituicao TEXT, tipo TEXT, titulo TEXT,"
            "inicio TEXT, fim TEXT, url TEXT, verificado INTEGER DEFAULT 0, obs TEXT,"
            "primeira_vez TEXT, ultima_vez TEXT)"
        )
        con.execute(
            "INSERT INTO eventos VALUES('e1','nacional','IFSP','inscricao','Vestibular',"
            "'2027-05-01','2027-05-10','https://x.com',1,'obs','2027-01-01','2027-01-02')"
        )
        before = con.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
        migrate(con)
        after = con.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
        self.assertEqual(before, after)

    def test_migrate_backfill_status_sem_status(self):
        con = sqlite3.connect(":memory:")
        con.execute(
            "CREATE TABLE eventos("
            "id TEXT PRIMARY KEY, escopo TEXT, instituicao TEXT, tipo TEXT, titulo TEXT,"
            "inicio TEXT, fim TEXT, url TEXT, verificado INTEGER DEFAULT 0, obs TEXT,"
            "primeira_vez TEXT, ultima_vez TEXT)"
        )
        con.execute(
            "INSERT INTO eventos VALUES('e1','nacional','IFSP','inscricao','Vestibular',"
            "'2027-05-01','2027-05-10','https://x.com',1,'PREVISÃO x','2027-01-01','2027-01-02')"
        )
        con.execute(
            "INSERT INTO eventos VALUES('e2','nacional','IFSP','inscricao','Vestibular 2',"
            "'2027-05-01','2027-05-10','https://x.com',1,'','2027-01-01','2027-01-02')"
        )
        migrate(con)
        s1 = con.execute("SELECT status FROM eventos WHERE id='e1'").fetchone()[0]
        s2 = con.execute("SELECT status FROM eventos WHERE id='e2'").fetchone()[0]
        self.assertEqual(s1, "previsao")
        self.assertEqual(s2, "conferido")

    def test_migrate_gera_identidade(self):
        con = sqlite3.connect(":memory:")
        con.execute(
            "CREATE TABLE eventos("
            "id TEXT PRIMARY KEY, escopo TEXT, instituicao TEXT, tipo TEXT, titulo TEXT,"
            "inicio TEXT, fim TEXT, url TEXT, verificado INTEGER DEFAULT 0, obs TEXT,"
            "primeira_vez TEXT, ultima_vez TEXT)"
        )
        con.execute(
            "INSERT INTO eventos VALUES('e1','regional','IFSP','inscricao','Vestibular 01 a 10 de maio',"
            "'2027-05-01','2027-05-10','https://x.com',1,'','2027-01-01','2027-01-02')"
        )
        migrate(con)
        ident = con.execute("SELECT identidade FROM eventos WHERE id='e1'").fetchone()[0]
        self.assertIsNotNone(ident)
        self.assertEqual(len(ident), 64)

    def test_now_retorna_iso_com_fuso(self):
        n = now()
        self.assertTrue(n.endswith("+00:00") or "+00:00" in n)


if __name__ == "__main__":
    unittest.main()
