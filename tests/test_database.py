import datetime as dt
import unittest

from crawler.database import conectar, salvar


def agora():
    return "2027-04-10T10:00:00+00:00"


def novo_evento(inicio="2027-05-01", fim="2027-05-10", status="automatico", base=False, **extra):
    e = {
        "escopo": "regional",
        "instituicao": "IFSP",
        "tipo": "inscricao",
        "titulo": "Vestibular 2027",
        "inicio": inicio,
        "fim": fim,
        "url": "https://ifsp.edu.br/vestibular",
        "fonte_url": "https://ifsp.edu.br/vestibular",
        "fonte_titulo": "IFSP",
        "trecho": "Vestibular 2027",
        "observacao": "",
        "obs": "",
        "status": status,
        "verificado": 0,
    }
    e.update(extra)
    if base:
        e["_base"] = True
    return e


def ultimo_id(con):
    return con.execute("SELECT id FROM eventos ORDER BY ultima_vez DESC LIMIT 1").fetchone()[0]


class TestConectar(unittest.TestCase):
    def test_cria_tabelas_e_colunas_de_confiabilidade(self):
        con = conectar(":memory:")
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("eventos", tables)
        self.assertIn("documentos", tables)
        self.assertIn("historico", tables)
        cols = {r[1] for r in con.execute("PRAGMA table_info(eventos)")}
        for col in ("status", "confianca", "fonte_url", "fonte_titulo",
                    "primeira_verificacao", "ultima_verificacao", "identidade",
                    "ativo", "observacao", "trecho", "ano"):
            self.assertIn(col, cols)


class TestSalvarCriacao(unittest.TestCase):
    def test_cria_evento_novo(self):
        con = conectar(":memory:")
        n = salvar(con, [novo_evento()], agora())
        self.assertEqual(len(n), 1)
        eid = ultimo_id(con)
        row = con.execute("SELECT id,status,confianca,ativo,identidade,ano FROM eventos WHERE id=?", (eid,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[1], "automatico")
        self.assertEqual(row[2], "automatico")
        self.assertEqual(row[3], 1)
        self.assertEqual(row[5], 2027)
        hist = con.execute("SELECT acao FROM historico WHERE evento_id=?", (eid,)).fetchall()
        self.assertEqual(hist[0][0], "created")

    def test_primeira_ultima_verificacao_preenchidas(self):
        con = conectar(":memory:")
        n = salvar(con, [novo_evento()], agora())
        eid = ultimo_id(con)
        row = con.execute("SELECT primeira_verificacao,ultima_verificacao,primeira_vez,ultima_vez FROM eventos WHERE id=?", (eid,)).fetchone()
        self.assertEqual(row, (agora(), agora(), agora(), agora()))

    def test_nao_duplica_evento_igual(self):
        con = conectar(":memory:")
        salvar(con, [novo_evento()], agora())
        n2 = salvar(con, [novo_evento()], "2027-04-10T11:00:00+00:00")
        self.assertEqual(n2, [])
        count = con.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
        self.assertEqual(count, 1)


class TestAlteracaoDeData(unittest.TestCase):
    def test_mudanca_de_data_marca_alterado_e_preserva_anterior(self):
        con = conectar(":memory:")
        salvar(con, [novo_evento(inicio="2027-05-01", fim="2027-05-10")], agora())
        n = salvar(con, [novo_evento(inicio="2027-05-05", fim="2027-05-12")], agora())
        self.assertEqual(len(n), 1)
        self.assertEqual(n[0]["status"], "alterado")
        self.assertEqual(n[0]["anterior"], {"inicio": "2027-05-01", "fim": "2027-05-10"})
        eid = ultimo_id(con)
        row = con.execute("SELECT status,data_alterada_em FROM eventos WHERE id=?", (eid,)).fetchone()
        self.assertEqual(row[0], "alterado")
        self.assertEqual(row[1], agora())
        hist = con.execute("SELECT acao,antes,depois FROM historico WHERE evento_id=? AND acao='data_alterada'", (eid,)).fetchall()
        self.assertEqual(len(hist), 1)

    def test_evento_cancelado_nao_reativado_por_coleta(self):
        con = conectar(":memory:")
        salvar(con, [novo_evento(status="cancelado")], agora())
        n = salvar(con, [novo_evento()], agora())
        self.assertEqual(n, [])
        row = con.execute("SELECT status FROM eventos").fetchone()
        self.assertEqual(row[0], "cancelado")


class TestBaseEstaticaNaoDesfazRevisao(unittest.TestCase):
    def test_base_com_data_diferente_nao_sobrescreve_revisao(self):
        con = conectar(":memory:")
        salvar(con, [novo_evento(status="conferido", verificado=1)], agora())
        n = salvar(con, [novo_evento(inicio="2027-06-01", fim="2027-06-08", base=True)], agora())
        self.assertEqual(n, [])
        row = con.execute("SELECT status,verificado FROM eventos").fetchone()
        self.assertEqual(row[0], "conferido")
        self.assertEqual(row[1], 1)


class TestHistoricoPreservado(unittest.TestCase):
    def test_historico_nao_eh_apagado_ao_atualizar(self):
        con = conectar(":memory:")
        salvar(con, [novo_evento(inicio="2027-05-01")], agora())
        salvar(con, [novo_evento(inicio="2027-05-05")], agora())
        salvar(con, [novo_evento(inicio="2027-05-09")], agora())
        qtd = con.execute("SELECT COUNT(*) FROM historico").fetchone()[0]
        self.assertEqual(qtd, 3)  # created + 2 data_alterada


if __name__ == "__main__":
    unittest.main()
