# Agenda Universitária - Vale do Ribeira

[![CI](https://github.com/rhenanteix/agente-busca-vestibular/actions/workflows/ci.yml/badge.svg)](https://github.com/rhenanteix/agente-busca-vestibular/actions/workflows/ci.yml)
[![Versão](https://img.shields.io/badge/vers%C3%A3o-2.3.0-blue)](https://github.com/rhenanteix/agente-busca-vestibular/releases)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](https://github.com/rhenanteix/agente-busca-vestibular/blob/main/LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB)](https://www.python.org/)
[![Status](https://img.shields.io/badge/status-MVP%20funcional-brightgreen)](https://github.com/rhenanteix/agente-busca-vestibular)

<p align="center">
  <img src="website/assets/images/agenda-universitaria-parceria.png" alt="Agenda Universitária — Parceria Rota Universitária" width="460">
</p>

Coleta, valida e organiza oportunidades educacionais do Vale do Ribeira e de programas nacionais. O projeto mantém um crawler legado em SQLite e uma API moderna em PostgreSQL, com documentação interativa, jobs, cache e observabilidade.

**Problema que resolve:** vestibulares, inscrições, editais, bolsas e calendários acadêmicos estão dispersos em sites de instituições, prefeituras e programas nacionais. O projeto centraliza essas informações em uma agenda pesquisável e exportável.

**Público-alvo:** estudantes, famílias, escolas, organizações de apoio e integradores que precisam acompanhar prazos educacionais.

**Status:** MVP funcional. Fases 1–4 implementadas; Fase 5 de inteligência educacional regional em entrega, com escopo do Vale do Ribeira, taxonomia, deduplicação, Instagram autorizado, multimodal, feeds e calendário regional.

## Índice

- [Funcionalidades](#funcionalidades)
- [Demonstração](#demonstração)
- [Stack](#stack)
- [Pré-requisitos](#pré-requisitos)
- [Instalação](#instalação)
- [Como rodar](#como-rodar)
- [API e Swagger](#api-e-swagger)
- [Uso e exemplos](#uso-e-exemplos)
- [Estrutura de pastas](#estrutura-de-pastas)
- [Variáveis de ambiente](#variáveis-de-ambiente)
- [Testes](#testes)
- [Roadmap](#roadmap)
- [Contribuição](#contribuição)
- [Licença](#licença)
- [Contato](#contato)

## Funcionalidades

- Coleta de fontes institucionais, prefeituras, notícias e programas nacionais.
- Validação de `fontes.json` antes da execução.
- Transporte HTTP com robots.txt, bloqueio de SSRF, redirects validados, retry e limite de tamanho.
- Extração de HTML, RSS e PDF.
- Identidade canônica, deduplicação e histórico de alterações.
- Revisão humana com auditoria.
- Exports JSON, CSV, ICS e painel HTML.
- Webhooks com retry, idempotência e payload versionado.
- API pública `/api/v1` com paginação, filtros e busca.
- API administrativa protegida por `X-API-Key`.
- Fila persistente de jobs com lease e recuperação.
- Cache HTTP condicional por ETag, Last-Modified e hash.
- Migração idempotente de SQLite para PostgreSQL.
- Logging JSON e métricas Prometheus opcionais.
- Docker Compose com PostgreSQL, migração, API e worker.
- Domínios educacionais ampliados: oportunidades, programas e notícias.
- Adaptadores extensíveis, datasets versionados e feed incremental.
- SDKs Python/TypeScript, CLI `rota`, MCP Server e landing page estática.
- Inteligência regional do Vale do Ribeira: escopo por município, taxonomia educacional, deduplicação híbrida e agente regional.
- Coleta autorizada de Instagram com checkpoint incremental, OCR/visão multimodal e perfis sociais.
- Agente escolar: lê os Instagrams de UNESP, Fatec e IFSP Registro, classifica vestibulares, ENEM, SISU, ProUni, FIES, editais, bolsas e eventos, e publica prazos com revisão humana. Ver [docs/agente-escolar.md](docs/agente-escolar.md).
- Endpoints regionais, feeds RSS, calendário ICS e ferramentas MCP para eventos, oportunidades e instituições.
- Data Quality Engine determinística, proveniência por informação, snapshots e API de transparência.
- Data Transparency Center estático com dados reais publicáveis e limitações explícitas.

## Demonstração

Deploy no GitHub Pages:

- [Landing page oficial](https://rhenanteix.github.io/agente-busca-vestibular/)
- [Painel legado de agenda](https://rhenanteix.github.io/agente-busca-vestibular/agenda/index.html)
- [Data Transparency Center](https://rhenanteix.github.io/agente-busca-vestibular/transparency/index.html)
- [Swagger estático](https://rhenanteix.github.io/agente-busca-vestibular/api.html)
- [OpenAPI](https://rhenanteix.github.io/agente-busca-vestibular/openapi.json)

A demonstração usa snapshots estáticos reais dos artefatos publicáveis. A API FastAPI não está hospedada no GitHub Pages. Consulte `docs/landing-page.md` para a estratégia de publicação.

<p align="center">
  <img src="website/assets/images/agenda-universitaria-parceria.png" alt="Agenda Universitária — Parceria Rota Universitária" width="420">
</p>

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.12 |
| Crawler | Requests, BeautifulSoup, lxml, pypdf |
| Fase 1 | SQLite, JSON, CSV, ICS, HTML |
| Fase 2 | PostgreSQL, SQLAlchemy 2.x, Alembic |
| API | FastAPI, Pydantic, Uvicorn |
| Jobs | Fila persistente com PostgreSQL |
| Observabilidade | Logging JSON, Prometheus |
| Infra | Docker, Docker Compose, GitHub Actions |
| Qualidade | Ruff, Bandit, pytest, unittest, pip-audit |

## Pré-requisitos

- Python 3.12.
- Docker e Docker Compose para a stack completa.
- PostgreSQL 16 para a Fase 2.
- Git.

## Instalação

```bash
git clone https://github.com/rhenanteix/agente-busca-vestibular.git
cd agente-busca-vestibular

python3.12 -m venv .venv312
.venv312/bin/python -m pip install -e ".[dev]"

cp .env.example .env
```

Edite o `.env` com os valores do seu ambiente. Nunca versione segredos reais.

## Como rodar

### Docker Compose

```bash
docker compose up --build -d
docker compose ps
curl http://127.0.0.1:8000/health
```

Serviços:

| Serviço | Função |
|---|---|
| `postgres` | Banco PostgreSQL. |
| `migrate` | Aplica `alembic upgrade head`. |
| `api` | FastAPI na porta 8000. |
| `worker` | Consome jobs e executa o crawler. |

Logs:

```bash
docker compose logs -f api worker
```

Encerrar:

```bash
docker compose down
```

### Local

```bash
export DATABASE_URL=postgresql+psycopg://rota:rota@localhost:5432/rota
export ADMIN_API_KEY=[ADMIN_API_KEY]

.venv312/bin/alembic upgrade head
.venv312/bin/uvicorn api.main:app --reload
.venv312/bin/python -m workers.runner
```

### Crawler legado

```bash
.venv312/bin/python crawler.py --validate-config
.venv312/bin/python crawler.py --check
.venv312/bin/python crawler.py --sem-noticias
.venv312/bin/python crawler.py
```

Não use `--reset` em dados reais. Ele apaga `agenda.db`.

### Build

Não há build de aplicação. Os artefatos estáticos do painel ficam em `docs/`. Para build de imagem:

```bash
docker compose build
```

## API e Swagger

A API é FastAPI e gera documentação automaticamente.

| URL | Descrição |
|---|---|
| `/docs` | Swagger UI da API em execução. |
| `/redoc` | ReDoc. |
| `/openapi.json` | OpenAPI 3.1. |
| `/health` | Health curto. |
| `/health/live` | Liveness. |
| `/health/ready` | Readiness com banco. |
| `/metrics` | Métricas Prometheus opcionais. |

Referência completa: [docs/api.md](docs/api.md).

Grupos de endpoints:

| Grupo | Exemplos |
|---|---|
| Público | `/api/v1/instituicoes`, `/api/v1/cursos`, `/api/v1/eventos`, `/api/v1/editais`, `/api/v1/bolsas`, `/api/v1/prazos`, `/api/v1/busca`, `/api/v1/agenda` |
| Regional | `/api/v1/eventos/gratuitos`, `/api/v1/eventos/comunidade`, `/api/v1/oportunidades/abertas`, `/api/v1/calendarios/regional.ics`, `/api/v1/intelligence/overview` |
| Exports | `/api/v1/agenda/export/json`, `/api/v1/agenda/export/csv`, `/api/v1/agenda/export/ics` |
| Administrativo | `/api/v1/admin/fontes`, `/api/v1/admin/execucoes`, `/api/v1/admin/crawl`, `/api/v1/admin/jobs/{job_id}`, `/api/v1/admin/revisoes` |
| Revisão | `/api/v1/admin/eventos/{event_id}/confirmar`, `/cancelar`, `/publicar`, `/ocultar` |

Rotas administrativas exigem `X-API-Key`.

## Uso e exemplos

### Consulta pública

```bash
curl -s "http://127.0.0.1:8000/api/v1/eventos?page=1&page_size=5"
curl -s "http://127.0.0.1:8000/api/v1/cursos?modalidade=EAD&situacao=ativo"
curl -s "http://127.0.0.1:8000/api/v1/prazos/proximos?dias=30"
curl -s "http://127.0.0.1:8000/api/v1/busca?q=pedagogia&limit=20"
curl -s "http://127.0.0.1:8000/api/v1/eventos/gratuitos?municipio=Registro"
curl -s "http://127.0.0.1:8000/api/v1/oportunidades/abertas"
curl -s "http://127.0.0.1:8000/api/v1/calendarios/regional.ics" -o regional.ics
```

### Export da agenda

```bash
curl -s "http://127.0.0.1:8000/api/v1/agenda/export/json"
curl -s "http://127.0.0.1:8000/api/v1/agenda/export/csv" -o agenda.csv
curl -s "http://127.0.0.1:8000/api/v1/agenda/export/ics" -o agenda.ics
```

### Administração

```bash
export ADMIN_API_KEY=[ADMIN_API_KEY]

curl -s -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/fontes"

curl -s -X POST -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/crawl?fonte=UNESP"

curl -s -X POST -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/eventos/e1/confirmar?observacao=edital%20oficial"
```

### Python

```python
import requests

response = requests.get(
    "http://127.0.0.1:8000/api/v1/eventos",
    params={"page": 1, "page_size": 5, "situacao_publicacao": "publicado"},
    timeout=10,
)
response.raise_for_status()
print(response.json())
```

### Migração do legado

```bash
.venv312/bin/python -m crawler.migrate_sqlite --source agenda.db --dry-run
.venv312/bin/python -m crawler.migrate_sqlite --source agenda.db --verify
```

A migração não apaga `agenda.db`.

### Agente escolar (Instagram)

```bash
python scripts/agente_escolar.py --dry-run
python scripts/agente_escolar.py --persist
```

Lê os perfis [@unespregistro](https://www.instagram.com/unespregistro/),
[@fatecregistro](https://www.instagram.com/fatecregistro/) e
[@rgtifsp](https://www.instagram.com/rgtifsp/), classifica vestibulares,
ENEM, SISU, ProUni, FIES, editais, bolsas e eventos, e grava os itens
como eventos da API. Sem token Meta, roda no modo sintético. Detalhes
em [docs/agente-escolar.md](docs/agente-escolar.md).

## Estrutura de pastas

```text
agente-busca-vestibular/
├── api/                 # FastAPI, schemas, segurança e routers
├── crawler/             # Crawler, extração, banco legado e exports
│   ├── persistence/     # SQLAlchemy, repositórios e sessões
│   └── services/        # Revisão humana
├── docker/              # Dockerfiles
├── docs/                # Painel, contratos e documentação
├── migrations/          # Alembic
├── tests/               # Testes unitários e de integração
├── workers/             # Worker de jobs
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
|---|---|---|
| `DATABASE_URL` | Fase 2 | Conexão PostgreSQL. |
| `ADMIN_API_KEY` | Produção | Chave das rotas administrativas. |
| `INTEGRATION_API_KEY` | Produção | Chave de integração reservada. |
| `POSTGRES_PASSWORD` | Docker | Senha do PostgreSQL. |
| `CORS_ALLOWED_ORIGINS` | Não | Origens separadas por vírgula. |
| `RATE_LIMIT_ENABLED` | Não | Ativa o rate limit. |
| `RATE_LIMIT_REQUESTS` | Não | Requisições por janela. |
| `RATE_LIMIT_WINDOW_SECONDS` | Não | Duração da janela. |
| `LOG_LEVEL` | Não | Nível de log. |
| `LOG_FORMAT` | Não | Formato de log. |
| `WORKER_ONCE` | Não | Executa um job e encerra. |
| `SQLITE_SOURCE` | Não | Caminho do SQLite legado. |
| `WEBHOOK_URL` | Não | Webhook opcional. |
| `WEBHOOK_TOKEN` | Não | Token do webhook. |
| `WEBHOOK_STRUCTURED` | Não | Payload v1. |
| `ALLOW_HTTP_WEBHOOK` | Não | Permite webhook HTTP local. |
| `TELEGRAM_BOT_TOKEN` | Não | Telegram opcional. |
| `TELEGRAM_CHAT_ID` | Não | Telegram opcional. |
| `INSTAGRAM_ACCESS_TOKEN` | Agente escolar | Token da conta profissional autorizada (nunca versionar). |
| `INSTAGRAM_BUSINESS_ACCOUNT_ID` | Agente escolar | ID da conta business do Instagram no app Meta. |
| `DELAY` | Não | Delay entre requisições. |
| `CONTATO` | Não | Contato no User-Agent. |

## Testes

```bash
.venv312/bin/python -m unittest discover -s tests
.venv312/bin/pytest -q
.venv312/bin/ruff check crawler api workers migrations tests
/tmp/bandit313/bin/bandit -q -r crawler api workers -x tests
.venv312/bin/pip-audit -r requirements.txt
DATABASE_URL=sqlite:///./ci.db .venv312/bin/alembic upgrade head
rm -f ci.db
```

A suíte atual cobre os testes das Fases 1–6, incluindo API, jobs, cache, revisão, migração, qualidade, proveniência, snapshots e paginação regional. O número exato é exibido pelo `pytest`.

## Roadmap

| Fase | Status |
|---|---|
| Fase 1 - estabilização e confiabilidade | Implementada. |
| Fase 2 - PostgreSQL, API, jobs, cache e observabilidade | Implementada. |
| Fase 3 - IA/RAG e recuperação assistida | Implementada; validação real pendente. |
| Fase 4 - open source, SDKs, CLI, MCP e datasets | Implementada. |
| Fase 5 - inteligência educacional regional | Implementada; provedores reais pendentes. |
| Fase 6 - credibilidade, qualidade e transparência | Implementada; PostgreSQL/pgvector real pendente. |

## Contribuição

1. Faça um fork.
2. Crie uma branch para sua alteração.
3. Rode `ruff`, testes e `pip-audit`.
4. Abra um pull request descrevendo o problema e a solução.
5. Use `[REGRA DE COMMIT]`.

Issues são bem-vindas para bugs, novas fontes e melhorias de documentação.

## Citação acadêmica

Consulte `CITATION.cff`. Exemplo:

```bibtex
@software{rota_education_api_2026,
  author = {Rhenan Silverio Teixeira},
  title = {Rota Education API},
  year = {2026},
  version = {2.4.0},
  url = {https://github.com/rhenanteix/agente-busca-vestibular}
}
```

## Licença

MIT. Consulte [LICENSE](LICENSE). Dados externos seguem `DATA_LICENSE.md` e `DATA_SOURCES.md`.

## Contato

- Autor: Rhenan Silverio Teixeira
- GitHub: [rhenanteix](https://github.com/rhenanteix)
- LinkedIn: [Rhenan Silverio Teixeira](https://www.linkedin.com/in/rhenan-silverio-b52322a8/)
- E-mail: rhenancontato@gmail.com