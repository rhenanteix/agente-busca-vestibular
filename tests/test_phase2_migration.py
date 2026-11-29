from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine

from crawler.migrate_sqlite import migrate
from crawler.persistence.database import create_all_for_tests


class Phase2MigrationTest(unittest.TestCase):
    def test_migrate_sqlite_to_postgres_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.db"
            target = Path(tmp) / "target.db"
            con = sqlite3.connect(source)
            con.executescript(
                """
                CREATE TABLE eventos (
                    id TEXT PRIMARY KEY, instituicao TEXT, tipo TEXT, titulo TEXT,
                    inicio TEXT, fim TEXT, status TEXT, ativo INTEGER,
                    ultima_verificacao TEXT, ultima_vez TEXT, evidencia TEXT
                );
                CREATE TABLE documentos (
                    id TEXT PRIMARY KEY, instituicao TEXT, titulo TEXT, tipo TEXT,
                    url TEXT, pub TEXT, primeira_vez TEXT, ultima_vez TEXT
                );
                CREATE TABLE fontes_estado (
                    url TEXT PRIMARY KEY, nome TEXT, status TEXT,
                    falhas_consecutivas INTEGER, ultima_falha TEXT,
                    atualizado_em TEXT, ultimo_sucesso TEXT
                );
                INSERT INTO eventos VALUES
                    ('e1', 'UNESP', 'inscricao', 'Inscrições', '2027-01-01', '2027-01-10', 'automatico', 1, '2026-11-29T00:00:00Z', '2026-11-29T00:00:00Z', NULL);
                INSERT INTO documentos VALUES
                    ('d1', 'UNESP', 'Edital', 'edital', 'https://unesp.br/edital', '2026-11-01', '2026-11-29T00:00:00Z', '2026-11-29T00:00:00Z');
                INSERT INTO fontes_estado VALUES
                    ('https://unesp.br', 'UNESP', 'OK', 0, NULL, '2026-11-29T00:00:00Z', '2026-11-29T00:00:00Z');
                """
            )
            con.commit()
            con.close()

            os.environ["DATABASE_URL"] = f"sqlite:///{target}"
            engine = create_engine(f"sqlite:///{target}")
            create_all_for_tests(engine)
            engine.dispose()

            report = migrate(str(source), verify=True)
            self.assertEqual(report["target"]["eventos"], 1)
            self.assertEqual(report["target"]["documentos"], 1)
            self.assertEqual(report["target"]["fontes"], 1)


if __name__ == "__main__":
    unittest.main()