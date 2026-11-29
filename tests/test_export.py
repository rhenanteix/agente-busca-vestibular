import datetime as dt
import json
import os
import tempfile
import unittest
from pathlib import Path

from crawler.database import conectar, salvar
from crawler.export import exportar, exportar_agenda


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


class TestExport(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        import crawler.export as ex
        ex.SAIDA = self.tmp
        self.con = conectar(":memory:")
        self.e1 = salvar(self.con, [evento_completo()], agora())[0]
        self.e1 = dict(self.e1, id=self.con.execute("SELECT id FROM eventos WHERE titulo='Vestibular 2027' AND inicio='2027-05-01'").fetchone()[0])
        self.e2 = salvar(self.con, [evento_completo({
            "inicio": "2027-06-01", "fim": "2027-06-08",
            "status": "alterado", "confianca": "automatico",
            "observacao": "Data alterada por edital",
        }, verificado=0)], "2027-04-10T11:00:00+00:00")[0]
        self.e2 = dict(self.e2, id=self.con.execute("SELECT id FROM eventos WHERE titulo='Vestibular 2027' AND inicio='2027-06-01'").fetchone()[0])
        self.e3 = salvar(self.con, [evento_completo({
            "titulo": "Cancelado", "inicio": "2027-07-01", "fim": "2027-07-02",
            "status": "cancelado", "ativo": 0,
        }, verificado=0)], agora())[0]
        self.e3 = dict(self.e3, id=self.con.execute("SELECT id FROM eventos WHERE titulo='Cancelado'").fetchone()[0])
        self.rows, self.docs, self.pp = exportar(self.con, dt.date(2027, 4, 10), todos=True)
        self.data = json.loads((self.tmp / "eventos.json").read_text(encoding="utf-8"))

    def test_json_contem_campos_exigidos(self):
        obrigatorios = ["id","status","confianca","fonte_url","fonte_titulo","trecho",
                        "primeira_verificacao","ultima_verificacao","data_alterada_em",
                        "observacao","revisado_em","ativo","cancelado","atualizado_em"]
        for r in self.data:
            for c in obrigatorios:
                self.assertIn(c, r)
            self.assertIn("cidade", r)

    def test_json_preserva_campos_antigos(self):
        r = self.data[0]
        antigos = ["escopo","instituicao","tipo","titulo","inicio","fim","url","verificado","obs","cidade"]
        for c in antigos:
            self.assertIn(c, r)

    def test_csv_contem_cabecalho_com_campos(self):
        texto = (self.tmp / "eventos.csv").read_text(encoding="utf-8-sig")
        cabecalho = texto.splitlines()[0]
        for c in ["id","status","confianca","fonte_url","fonte_titulo","trecho","ativo","cancelado","atualizado_em","escopo","instituicao","titulo"]:
            self.assertIn(c, cabecalho)

    def test_ics_tem_estrutura_valida(self):
        ics = (self.tmp / "eventos.ics").read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("END:VCALENDAR", ics)
        self.assertIn("DTSTART;VALUE=DATE", ics)
        self.assertIn("SUMMARY:", ics)

    def test_ids_estaveis_entre_exportacoes(self):
        ids1 = [r["id"] for r in self.data]
        exportar(self.con, dt.date(2027, 4, 10), todos=True)
        d2 = json.loads((self.tmp / "eventos.json").read_text(encoding="utf-8"))
        ids2 = [r["id"] for r in d2]
        self.assertEqual(ids1, ids2)
        self.assertEqual(self.data[0]["id"], self.e1["id"])

    def test_agenda_tem_campos_exigidos(self):
        out = exportar_agenda(self.rows)
        obrig = ["status","confianca","fonte_url","fonte_titulo","trecho","primeira_verificacao",
                 "ultima_verificacao","data_alterada_em","observacao","revisado_em","ativo","cancelado","atualizado_em"]
        for r in out:
            for c in obrig:
                self.assertIn(c, r)
        data = json.loads((self.tmp / "agenda_rota_universitaria.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data), len(out))

    def test_agenda_id_usa_id_do_banco(self):
        out = exportar_agenda(self.rows)
        self.assertEqual(out[0]["id"], self.e1["id"])

    def test_cancelado_marcado(self):
        canc = [r for r in self.data if r["titulo"] == "Cancelado"][0]
        self.assertTrue(canc["cancelado"])
        self.assertEqual(canc["status"], "cancelado")

    def test_alterado_preserva_data_alterada(self):
        alt = [r for r in self.data if r["inicio"] == "2027-06-01"][0]
        self.assertEqual(alt["status"], "alterado")
        self.assertEqual(alt["data_alterada_em"], "2027-04-10T11:00:00+00:00")
        self.assertEqual(alt["observacao"], "Data alterada por edital")

    def tearDown(self):
        self.con.close()
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
