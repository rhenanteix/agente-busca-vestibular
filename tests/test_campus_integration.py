import datetime as dt
import tempfile
import unittest
from pathlib import Path

from crawler.campus_database import inicializar_campus_db, salvar_cursos
from crawler.campus_export import exportar_campus
from crawler.campus_models import Curso
from crawler.database import conectar


class TestCampusIntegration(unittest.TestCase):
    def test_pipeline_campus_export(self):
        tmp = Path(tempfile.mkdtemp())
        import crawler.campus_export as ce
        ce.FACULDADES_DIR = tmp
        con = conectar(":memory:")
        inicializar_campus_db(con)
        salvar_cursos(con, [Curso("1", "Fatec Registro", "DSM", "Presencial", "Integral", "Tecnólogo")], "2026-11-29T10:00:00")
        exportar_campus(con, dt.date(2026, 11, 29))
        self.assertTrue((tmp / "cursos.json").exists())
        self.assertTrue((tmp / "instituicoes.json").exists())
        con.close()


    def test_exporta_campus_sem_tabelas_inicia_schema(self):
        tmp = Path(tempfile.mkdtemp())
        import crawler.campus_export as ce
        ce.FACULDADES_DIR = tmp
        con = conectar(":memory:")
        exportar_campus(con, dt.date(2026, 11, 29))
        self.assertTrue((tmp / "cursos.json").exists())
        self.assertTrue((tmp / "instituicoes.json").exists())
        con.close()


if __name__ == "__main__":
    unittest.main()