import unittest
from unittest.mock import Mock, patch, MagicMock
import json
import tempfile
from pathlib import Path

from crawler.campus_sources import (
    UnespRegistroSource, FatecRegistroSource,
    UnivrSource, IfspRegistroSource, get_source
)
from crawler.campus_database import (
    inicializar_campus_db, salvar_cursos, salvar_editais,
    salvar_calendarios, salvar_eventos_campus, salvar_bolsas,
    salvar_vestibular, carregar_tudo_campus
)
from crawler.campus_models import Curso, Edital, CalendarioAcademico, EventoCampus, BolsaAuxilio, Vestibular


FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestCampusSources(unittest.TestCase):

    def test_get_source_unesp(self):
        config = {"nome": "UNESP Campus Registro", "url": "https://www.registro.unesp.br/"}
        source = get_source(config)
        self.assertIsInstance(source, UnespRegistroSource)

    def test_get_source_fatec(self):
        config = {"nome": "Fatec Registro", "url": "https://fatecregistro.cps.sp.gov.br/"}
        source = get_source(config)
        self.assertIsInstance(source, FatecRegistroSource)

    def test_get_source_univr(self):
        config = {"nome": "UNIVR", "url": "https://portal.unisepe.com.br/univr/"}
        source = get_source(config)
        self.assertIsInstance(source, UnivrSource)

    def test_get_source_ifsp(self):
        config = {"nome": "IFSP Campus Registro", "url": "https://rgt.ifsp.edu.br/portal/"}
        source = get_source(config)
        self.assertIsInstance(source, IfspRegistroSource)

    def test_get_source_unknown(self):
        config = {"nome": "Desconhecida", "url": "https://example.com/"}
        with self.assertRaises(ValueError):
            get_source(config)

    def test_campus_database_init(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test.db"
            import sqlite3
            con = sqlite3.connect(str(db_path))
            con = inicializar_campus_db(con)

            tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            self.assertIn('campus_cursos', tables)
            self.assertIn('campus_editais', tables)
            self.assertIn('campus_calendarios', tables)
            self.assertIn('campus_eventos', tables)
            self.assertIn('campus_bolsas', tables)
            self.assertIn('campus_vestibular', tables)

    def test_salvar_e_carregar_cursos(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test.db"
            import sqlite3
            con = sqlite3.connect(str(db_path))
            con = inicializar_campus_db(con)

            agora = "2026-11-29T10:00:00"
            cursos = [
                Curso(id="1", instituicao="Teste", nome="Curso A", modalidade="Presencial", turno="Integral", grau="Bacharelado"),
                Curso(id="2", instituicao="Teste", nome="Curso B", modalidade="EaD", turno="EaD", grau="Tecnólogo"),
            ]
            count = salvar_cursos(con, cursos, agora)
            self.assertEqual(count, 2)

            dados = carregar_tudo_campus(con, "Teste")
            self.assertEqual(len(dados['cursos']), 2)

    def test_salvar_e_carregar_editais(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test.db"
            import sqlite3
            con = sqlite3.connect(str(db_path))
            con = inicializar_campus_db(con)

            agora = "2026-11-29T10:00:00"
            editais = [
                Edital(id="1", instituicao="Teste", titulo="Edital 001", numero="001", tipo="edital"),
                Edital(id="2", instituicao="Teste", titulo="Portaria 002", numero="002", tipo="portaria"),
            ]
            count = salvar_editais(con, editais, agora)
            self.assertEqual(count, 2)

            dados = carregar_tudo_campus(con, "Teste")
            self.assertEqual(len(dados['editais']), 2)

    def test_salvar_e_carregar_vestibular(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test.db"
            import sqlite3
            con = sqlite3.connect(str(db_path))
            con = inicializar_campus_db(con)

            agora = "2026-11-29T10:00:00"
            vestibular = Vestibular(
                id="1", instituicao="Teste", edicao="2027/1",
                inscricoes_inicio="2026-08-01", inscricoes_fim="2026-09-30",
                prova_data="2026-11-15", cursos=["Curso A", "Curso B"]
            )
            count = salvar_vestibular(con, vestibular, agora)
            self.assertEqual(count, 1)

            dados = carregar_tudo_campus(con, "Teste")
            self.assertEqual(len(dados['vestibular']), 1)
            self.assertEqual(dados['vestibular'][0]['edicao'], "2027/1")


if __name__ == "__main__":
    unittest.main()