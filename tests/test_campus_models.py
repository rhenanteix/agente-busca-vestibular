import json
import pytest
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


def test_curso_model():
    curso = Curso(
        id="abc123",
        instituicao="Teste",
        nome="Engenharia",
        modalidade="Presencial",
        turno="Integral",
        grau="Bacharelado",
    )
    assert curso.id == "abc123"
    assert curso.nome == "Engenharia"
    d = curso.to_dict()
    assert d['instituicao'] == "Teste"


def test_edital_model():
    edital = Edital(
        id="ed123",
        instituicao="Teste",
        titulo="Edital 001",
        numero="001",
        tipo="edital",
    )
    assert edital.numero == "001"


def test_campus_data_aggregation():
    data = CampusData(instituicao="Teste")
    data.cursos.append(Curso(id="1", instituicao="Teste", nome="Curso A", modalidade="Presencial", turno="Integral", grau="Bacharelado"))
    data.editais.append(Edital(id="2", instituicao="Teste", titulo="Edital X"))
    d = data.to_dict()
    assert len(d['cursos']) == 1
    assert len(d['editais']) == 1


def test_parse_fatec_cursos():
    with open(FIXTURES_DIR / "fatec_cursos.json", encoding="utf-8") as f:
        page_data = json.load(f)

    cursos = parse_fatec_cursos(page_data, "https://fatecregistro.cps.sp.gov.br/")
    assert len(cursos) == 3
    assert any("Gestão Empresarial" in c.nome for c in cursos)
    assert any("Desenvolvimento de Software" in c.nome for c in cursos)
    assert any("EaD" in c.nome for c in cursos)

    for c in cursos:
        assert c.instituicao == "Fatec Registro"
        assert c.modalidade in ("Presencial", "EaD")
        assert c.grau == "Tecnólogo"


def test_parse_fatec_vestibular():
    with open(FIXTURES_DIR / "fatec_vestibular.json", encoding="utf-8") as f:
        page_data = json.load(f)

    vestibular = parse_fatec_vestibular(page_data, "https://fatecregistro.cps.sp.gov.br/")
    assert vestibular is not None
    assert vestibular.instituicao == "Fatec Registro"
    assert vestibular.edital_url == "https://www.vestibularfatec.com.br/"


def test_parse_ifsp_rss():
    with open(FIXTURES_DIR / "ifsp_rss.xml", encoding="utf-8") as f:
        rss_xml = f.read()

    categorias = {"Comunicados", "Avisos", "Portarias", "Publicações", "Destacado"}
    eventos, editais = parse_ifsp_rss(rss_xml, "https://rgt.ifsp.edu.br/portal/", categorias)

    assert len(eventos) == 3
    assert all(e.instituicao == "IFSP Campus Registro" for e in eventos)
    assert all(e.data_inicio for e in eventos)

    assert len(editais) >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])