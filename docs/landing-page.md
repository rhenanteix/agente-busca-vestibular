# Landing page oficial

## Objetivo

Apresentar a Rota Education API como infraestrutura aberta de dados e inteligência educacional do Vale do Ribeira. A página não é uma plataforma universitária, painel administrativo ou sistema de cadastro.

## Arquivos

- `website/index.html`: landing page de origem.
- `website/assets/css/styles.css`: identidade visual e responsividade.
- `website/assets/js/main.js`: menu, tema, abas, cópia de código e indicadores.
- `website/assets/images/favicon.svg`: ícone vetorial genérico, não é a logo oficial da Ribeira Connect.
- `docs/index.html`: landing publicada na raiz do GitHub Pages.
- `docs/assets/`: cópia estática dos assets.
- `docs/agenda/index.html`: painel legado preservado.
- `scripts/export_transparency.py`: publica landing, assets e snapshots.

## Estratégia de publicação

O GitHub Pages publica a pasta `docs/`. O crawler legado agora grava o painel em `docs/agenda/index.html`, não em `docs/index.html`. O script `scripts/export_transparency.py` copia a landing de `website/index.html` para `docs/index.html` e os assets para `docs/assets/`.

Assim, a próxima execução do crawler não sobrescreve a landing. O painel permanece em `/agenda/index.html`.

## Visualizar localmente

```bash
python3 -m http.server 8000 --directory docs
```

Abra `http://127.0.0.1:8000/`.

Para editar, altere os arquivos em `website/` e execute:

```bash
python scripts/export_transparency.py
```

## Indicadores

A seção de transparência carrega `data/quality.json` dinamicamente. As tentativas de caminho são:

1. `data/quality.json` (GitHub Pages e servidor local em `docs/`).
2. `../docs/data/quality.json` (fallback para abertura direta de `website/index.html`).
3. `docs/data/quality.json`.

Se o arquivo não puder ser carregado, a página exibe `Não disponível` e uma mensagem informativa. Nenhum número fixo é inventado.

## Conteúdo

- Hero com proposta de valor e exemplo de terminal.
- Sobre o projeto e três pilares.
- Ecossistema com sete módulos e status reais.
- Fluxo de dados.
- Cobertura regional parcial.
- Exemplos cURL, Python, JavaScript e TypeScript.
- Transparência com indicadores dinâmicos.
- Tecnologias.
- Roadmap e próximas funcionalidades.
- Documentação.
- Comunidade open source.
- Rodapé.

## Limitações

- A API não possui endereço público fixo; os exemplos usam `ROTA_API_URL`.
- SDKs Python e TypeScript estão no repositório, não publicados em PyPI/NPM.
- Instagram, OCR e transcrição reais dependem de provedores e permissões.
- Cobertura regional é parcial.
- O snapshot estático não substitui consulta ao PostgreSQL.
- A logo oficial da Ribeira Connect não foi inventada.

## Publicação

1. Fazer commit dos arquivos em `website/`, `docs/` e `scripts/`.
2. O workflow `Pages` executa `scripts/export_transparency.py`.
3. O GitHub Pages publica `docs/`.
4. A landing fica na raiz e o painel em `/agenda/index.html`.

Nenhum deploy é executado automaticamente por esta tarefa.