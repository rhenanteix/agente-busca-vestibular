import datetime as dt
import unittest

from crawler.database import conectar, salvar
from crawler.review import review, ACOES


def agora():
    return "2027-04-10T10:00:00+00:00"


def evento_completo(override=None, **extra):
    e = {
        "escopo": "regional",
        "instituicao": "IFSP",
        "tipo": "inscricao",
        "titulo": "Vestibular 2027",
        "inicio": "2027-05-01",
        "fim": "2027-05-10",
        "url": "https://ifsp.edu.br/vestibular",
        "fonte_url": "https://ifsp.edu.br/vestibular",
        "fonte_titulo": "IFSP",
        "trecho": "Vestibular 2027 - inscrições",
        "observacao": "",
        "obs": "",
        "status": "automatico",
        "confianca": "automatico",
        "verificado": 0,
        "ativo": 1,
    }
    e.update(extra)
    if override:
        e.update(override)
    return e


def ultimo_id(con, titulo, inicio):
    return con.execute(
        "SELECT id FROM eventos WHERE titulo=? AND inicio=?", (titulo, inicio)
    ).fetchone()[0]


class TestReviewAcoesPermitidas(unittest.TestCase):
    def test_acoes_permitidas(self):
        self.assertEqual(set(ACOES), {'confirmar', 'alterar', 'cancelar', 'ocultar', 'publicar'})


class TestReviewExistente(unittest.TestCase):
    def setUp(self):
        self.con = conectar(":memory:")
        salvar(self.con, [evento_completo()], agora())
        self.eid = ultimo_id(self.con, "Vestibular 2027", "2027-05-01")

    def test_revisao_nao_altera_id(self):
        after = review(self.con, self.eid, 'confirmar', 'edital oficial nº 123')
        self.assertEqual(after['id'], self.eid)
        row = self.con.execute("SELECT id FROM eventos WHERE id=?", (self.eid,)).fetchone()
        self.assertEqual(row[0], self.eid)

    def test_evento_inexistente(self):
        with self.assertRaises(ValueError):
            review(self.con, 'nao_existe', 'confirmar', 'obs')

    def test_acao_nao_permitida(self):
        with self.assertRaises(ValueError):
            review(self.con, self.eid, 'inexistente', 'obs')

    def test_confirmar_exige_observacao(self):
        with self.assertRaises(ValueError):
            review(self.con, self.eid, 'confirmar', '')

    def test_confirmar_marca_conferido_e_verificado(self):
        after = review(self.con, self.eid, 'confirmar', 'edital oficial nº 123')
        self.assertEqual(after['status'], 'conferido')
        self.assertEqual(after['confianca'], 'conferido')
        self.assertEqual(after['verificado'], 1)
        self.assertEqual(after['observacao'], 'edital oficial nº 123')
        self.assertIsNotNone(after['revisado_em'])

    def test_cancelar_exige_observacao(self):
        with self.assertRaises(ValueError):
            review(self.con, self.eid, 'cancelar', '')

    def test_cancelar_marca_cancelado_e_inativo(self):
        after = review(self.con, self.eid, 'cancelar', 'edital revogado')
        self.assertEqual(after['status'], 'cancelado')
        self.assertEqual(after['confianca'], 'cancelado')
        self.assertEqual(after['verificado'], 0)
        self.assertEqual(after['ativo'], 0)

    def test_alterar_data_valida(self):
        after = review(self.con, self.eid, 'alterar', 'mudança por edital',
                       start='2027-06-01', end='2027-06-08')
        self.assertEqual(after['status'], 'alterado')
        self.assertEqual(after['inicio'], '2027-06-01')
        self.assertEqual(after['fim'], '2027-06-08')
        self.assertEqual(after['data_alterada_em'], after['revisado_em'])

    def test_alterar_data_invalida(self):
        with self.assertRaises(ValueError):
            review(self.con, self.eid, 'alterar', 'obs', start='2027-06-10', end='2027-06-01')

    def test_alterar_data_formato_invalido(self):
        with self.assertRaises(ValueError):
            review(self.con, self.eid, 'alterar', 'obs', start='01/06/2027')

    def test_ocultar_desativa(self):
        after = review(self.con, self.eid, 'ocultar', 'não publicar')
        self.assertEqual(after['ativo'], 0)

    def test_publicar_observacao_obrigatoria(self):
        with self.assertRaises(ValueError):
            review(self.con, self.eid, 'publicar', '')

    def test_publicar_salva_observacao(self):
        after = review(self.con, self.eid, 'publicar', 'observação de acompanhamento')
        self.assertEqual(after['observacao'], 'observação de acompanhamento')
        self.assertEqual(after['obs'], 'observação de acompanhamento')

    def test_fonte_nao_https_rejeitada(self):
        with self.assertRaises(ValueError):
            review(self.con, self.eid, 'confirmar', 'obs', source='http://x.com')

    def test_fonte_https_aceita(self):
        after = review(self.con, self.eid, 'confirmar', 'obs', source='https://ifsp.edu.br/novo')
        self.assertEqual(after['fonte_url'], 'https://ifsp.edu.br/novo')
        self.assertEqual(after['url'], 'https://ifsp.edu.br/novo')

    def test_historico_gravado(self):
        review(self.con, self.eid, 'confirmar', 'edital oficial nº 123', autor='fulano')
        hist = self.con.execute(
            "SELECT acao, autor, antes, depois, criado_em FROM historico WHERE evento_id=? ORDER BY id",
            (self.eid,)).fetchall()
        # Pelo menos o 'created' do salvamento mais o 'confirmar' da revisão.
        self.assertGreaterEqual(len(hist), 2)
        ultima = hist[-1]
        self.assertEqual(ultima[0], 'confirmar')
        self.assertEqual(ultima[1], 'fulano')
        self.assertIsNotNone(ultima[3])  # depois
        self.assertIsNotNone(ultima[4])  # timestamp

    def test_historico_preserva_antes_e_depois_alteracao(self):
        review(self.con, self.eid, 'alterar', 'mudança', start='2027-06-01', end='2027-06-08')
        hist = self.con.execute(
            "SELECT antes, depois FROM historico WHERE evento_id=? AND acao='alterar'",
            (self.eid,)).fetchall()
        self.assertEqual(len(hist), 1)
        antes = json_loads(hist[0][0])
        depois = json_loads(hist[0][1])
        self.assertEqual(antes['inicio'], '2027-05-01')
        self.assertEqual(depois['inicio'], '2027-06-01')


def json_loads(s):
    import json
    return json.loads(s)


class TestReviewListar(unittest.TestCase):
    def setUp(self):
        self.con = conectar(":memory:")
        salvar(self.con, [evento_completo(status='automatico')], agora())
        salvar(self.con, [evento_completo(titulo='Outro', status='conferido', verificado=1)], agora())

    def test_listar_pendentes(self):
        rows = self.con.execute(
            "SELECT id FROM eventos WHERE ativo=1 AND status IN "
            "('automatico','previsao','alterado') ORDER BY inicio").fetchall()
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
