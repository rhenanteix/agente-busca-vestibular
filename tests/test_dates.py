import datetime as dt
import unittest

from crawler.dates import extract_dates


def D(y, m, d):
    return dt.date(y, m, d)


class TestDatasTextuais(unittest.TestCase):
    def test_dia_mes_sem_ano(self):
        self.assertEqual(
            extract_dates("30 de abril", 2027), [(D(2027, 4, 30), D(2027, 4, 30))]
        )

    def test_intervalo_mesmo_mes(self):
        self.assertEqual(
            extract_dates("2 a 10 de maio", 2027),
            [(D(2027, 5, 2), D(2027, 5, 10))],
        )

    def test_intervalo_com_e(self):
        self.assertEqual(
            extract_dates("5 e 12 de junho", 2027),
            [(D(2027, 6, 5), D(2027, 6, 12))],
        )

    def test_intervalo_com_ate(self):
        self.assertEqual(
            extract_dates("10 até 20 de julho", 2027),
            [(D(2027, 7, 10), D(2027, 7, 20))],
        )

    def test_meses_abreviados(self):
        self.assertEqual(
            extract_dates("5 de abr a 10 de mai", 2027),
            [(D(2027, 4, 5), D(2027, 5, 10))],
        )

    def test_ordinal(self):
        self.assertEqual(
            extract_dates("1º de janeiro", 2027), [(D(2027, 1, 1), D(2027, 1, 1))]
        )


class TestDatasNumericas(unittest.TestCase):
    def test_dd_mm_yyyy(self):
        self.assertEqual(
            extract_dates("02/05/2027", 2026), [(D(2027, 5, 2), D(2027, 5, 2))]
        )

    def test_dd_mm_yy(self):
        self.assertEqual(
            extract_dates("02/05/27", 2026), [(D(2027, 5, 2), D(2027, 5, 2))]
        )

    def test_intervalo_numerico(self):
        self.assertEqual(
            extract_dates("02/05/2027 a 10/05/2027", 2026),
            [(D(2027, 5, 2), D(2027, 5, 10))],
        )

    def test_nao_confunde_com_outros_numeros(self):
        self.assertEqual(
            extract_dates("valor 1234 reais", 2027), []
        )


class TestIntervalosCruzamAno(unittest.TestCase):
    def test_dezembro_a_janeiro_passa_proximo_ano(self):
        self.assertEqual(
            extract_dates("30 de dezembro a 5 de janeiro", 2027),
            [(D(2027, 12, 30), D(2028, 1, 5))],
        )


class TestDatasImpossiveis(unittest.TestCase):
    def test_30_de_fevereiro_ignorado(self):
        self.assertEqual(extract_dates("30 de fevereiro de 2027", 2027), [])

    def test_dia_inexistente_ignorado(self):
        self.assertEqual(extract_dates("32 de janeiro de 2027", 2027), [])


class TestIntervaloFimAnteriorAoInicio(unittest.TestCase):
    def test_fim_antes_do_inicio_ignorado(self):
        self.assertEqual(extract_dates("10 de maio a 2 de maio", 2027), [])


class TestContextoDeAno(unittest.TestCase):
    def test_usa_ano_de_referencia_quando_nao_houver_ano(self):
        self.assertEqual(
            extract_dates("inscrições até 15 de março", 2027),
            [(D(2027, 3, 15), D(2027, 3, 15))],
        )

    def test_ano_no_texto_sobrepoe_referencia(self):
        self.assertEqual(
            extract_dates("edital 2029, inscrições em 10 de abril", 2027),
            [(D(2029, 4, 10), D(2029, 4, 10))],
        )


if __name__ == "__main__":
    unittest.main()
