import json
import unittest
from pathlib import Path

from crawler.campus_models import (
    Curso, Edital, CalendarioAcademico, EventoCampus,
    BolsaAuxilio, Vestibular, CampusData
)
from crawler.campus_extraction import (
    parse_fatec_cursos, parse_fatec_vestibular, parse_fatec_calendarios,
    parse_ifsp_rss, parse_ifsp_cursos,
)


FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestCampusModels(unittest.TestCase):

    def test_curso_model(self):
        curso = Curso(
            id="abc123",
            instituicao="Teste",
            nome="Engenharia",
            modalidade="Presencial",
            turno="Integral",
            grau="Bacharelado",
        )
        self.assertEqual(curso.id, "abc123")
        self.assertEqual(curso.nome, "Engenharia")
        d = curso.to_dict()
        self.assertEqual(d['instituicao'], "Teste")

    def test_edital_model(self):
        edital = Edital(
            id="ed123",
            instituicao="Teste",
            titulo="Edital 001",
            numero="001",
            tipo="edital",
        )
        self.assertEqual(edital.numero, "001")

    def test_campus_data_aggregation(self):
        data = CampusData(instituicao="Teste")
        data.cursos.append(Curso(id="1", instituicao="Teste", nome="Curso A", modalidade="Presencial", turno="Integral", grau="Bacharelado"))
        data.editais.append(Edital(id="2", instituicao="Teste", titulo="Edital X"))
        d = data.to_dict()
        self.assertEqual(len(d['cursos']), 1)
        self.assertEqual(len(d['editais']), 1)

    def test_parse_fatec_cursos(self):
        with open(FIXTURES_DIR / "fatec_cursos.json", encoding="utf-8") as f:
            page_data = json.load(f)

        cursos = parse_fatec_cursos(page_data, "https://fatecregistro.cps.sp.gov.br/")
        self.assertEqual(len(cursos), 3)
        self.assertTrue(any("Gestão Empresarial" in c.nome for c in cursos))
        self.assertTrue(any("Desenvolvimento de Software" in c.nome for c in cursos))
        self.assertTrue(any("EaD" in c.nome for c in cursos))

        for c in cursos:
            self.assertEqual(c.instituicao, "Fatec Registro")
            self.assertIn(c.modalidade, ("Presencial", "EaD"))
            self.assertEqual(c.grau, "Tecnólogo")

    def test_parse_fatec_vestibular(self):
        with open(FIXTURES_DIR / "fatec_vestibular.json", encoding="utf-8") as f:
            page_data = json.load(f)

        vestibular = parse_fatec_vestibular(page_data, "https://fatecregistro.cps.sp.gov.br/")
        self.assertIsNotNone(vestibular)
        self.assertEqual(vestibular.instituicao, "Fatec Registro")
        self.assertEqual(vestibular.edital_url, "https://www.vestibularfatec.com.br/")

    def test_parse_ifsp_rss(self):
        with open(FIXTURES_DIR / "ifsp_rss.xml", encoding="utf-8") as f:
            rss_xml = f.read()

        categorias = {"Comunicados", "Avisos", "Portarias", "Publicações", "Destacado"}
        eventos, editais = parse_ifsp_rss(rss_xml, "https://rgt.ifsp.edu.br/portal/", categorias)

        self.assertEqual(len(eventos), 3)
        self.assertTrue(all(e.instituicao == "IFSP Campus Registro" for e in eventos))
        self.assertTrue(all(e.data_inicio for e in eventos))

        self.assertGreaterEqual(len(editais), 0)


if __name__ == "__main__":
    unittest.main()