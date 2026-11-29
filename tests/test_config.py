import copy
import unittest

from crawler.config import expandir, validar_config


BASE_CFG = {
    "municipios": ["Registro"],
    "fontes": [
        {
            "nome": "INEP - ENEM",
            "escopo": "nacional",
            "categoria": "educacao",
            "url": "https://www.gov.br/inep/pt-br/areas-de-atuacao/avaliacao-e-exames-educacionais/enem",
            "follow_pattern": "gov\\.br/inep/.*(enem|edital|isenc)",
            "max_follow": 15,
        },
        {
            "nome": "IFSP Campus Registro",
            "escopo": "regional",
            "categoria": "faculdade",
            "url": "https://rgt.ifsp.edu.br/",
            "cidade": "Registro",
            "max_follow": 20,
        },
        {
            "nome": "Editais UNIVR",
            "escopo": "regional",
            "categoria": "educacao",
            "url": "",
            "cidade": "Registro",
            "modelo_url": "https://portal.unisepe.com.br/unisepe/lp/assets/editais/{cod}_{ano}{sem}.pdf",
            "codigos": ["E0001"],
        },
        {
            "nome": "Fuvest desativada",
            "escopo": "estadual",
            "categoria": "educacao",
            "url": "https://www.fuvest.br/",
            "ativo": False,
        },
    ],
    "gnews_gerais": [
        {"escopo": "regional", "categoria": "faculdade", "consulta": "Enem 2027 inscrições"}
    ],
}


class TestConfig(unittest.TestCase):
    def test_validar_config_valido(self):
        cfg = copy.deepcopy(BASE_CFG)
        validar_config(cfg)
        # fonte_id gerado para cada fonte
        for f in cfg["fontes"]:
            self.assertIn("fonte_id", f)
            self.assertEqual(len(f["fonte_id"]), 16)

    def test_validar_config_escopo_invalido(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["escopo"] = "invalido"
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_categoria_invalida(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["categoria"] = "invalida"
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_url_invalida(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["url"] = "ftp://x.com"
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_https_exigido(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["exigir_https"] = True
        cfg["fontes"][0]["url"] = "http://x.com/"
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_url_duplicada(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"].append(dict(cfg["fontes"][0]))
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_modelo_url_incompleto(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][2]["modelo_url"] = "https://x.com/{ano}.pdf"
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_regex_invalido(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["follow_pattern"] = "([abc"
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_ignorar_robots_sem_justificativa(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["ignorar_robots"] = True
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_confianca_padrao_invalida(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["confianca_padrao"] = "conferido"
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_numerico_invalido(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["fontes"][0]["max_follow"] = -1
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_validar_config_gnews_gerais_invalido(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["gnews_gerais"][0]["consulta"] = ""
        with self.assertRaises(ValueError):
            validar_config(cfg)

    def test_expandir_nao_inclui_desativadas(self):
        fontes = expandir(BASE_CFG)
        nomes = [f["nome"] for f in fontes]
        self.assertNotIn("Fuvest desativada", nomes)

    def test_expandir_modelo_url_gera_variacoes(self):
        fontes = expandir(BASE_CFG)
        editais = [f for f in fontes if f["nome"] == "Editais UNIVR" and "modelo_url" not in f]
        self.assertTrue(len(editais) >= 1)
        for e in editais:
            self.assertIn("E0001", e["url"])
            self.assertTrue(e["url"].startswith("https://"))

    def test_expandir_gnews_por_municipio(self):
        cfg = copy.deepcopy(BASE_CFG)
        cfg["gnews_por_municipio"] = [{"escopo": "regional", "categoria": "faculdade",
                                       "consulta": "{m} vestibular"}]
        fontes = expandir(cfg)
        nomes = [f["nome"] for f in fontes]
        self.assertIn("Notícias (Google News)", nomes)
        regioes = [f for f in fontes if f.get("filtro") == "Registro"]
        self.assertTrue(any("Registro" in f["url"] for f in fontes if f.get("filtro") == "Registro"))


if __name__ == "__main__":
    unittest.main()
