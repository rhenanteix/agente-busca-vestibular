# Agenda Universitária - Vale do Ribeira

Coleta, valida e publica **vestibulares, inscrições, isenção de taxa, matrículas, editais, bolsas, calendários e eventos acadêmicos** das instituições do Vale do Ribeira e dos programas nacionais (ENEM, Encceja, Sisu, ProUni, Fies).

O projeto tem duas camadas que coexistem:

- **Fase 1 — legado estável:** crawler Python, SQLite `agenda.db`, exports JSON/CSV/ICS/HTML, painel e webhooks.
- **Fase 2 — escala e API:** PostgreSQL, FastAPI, jobs/workers, cache condicional, observabilidade e migração idempotente do legado.

Nada do legado foi removido. O `agenda.db` continua sendo o banco do crawler; o PostgreSQL é o banco de leitura da API e destino da migração da Fase 2.

## Stack

| Camada | Tecnologia |
|---|---|
| Crawler | Python 3.12, Requests, BeautifulSoup, lxml, pypdf |
| Fase 1 | SQLite, JSON/CSV/ICS, painel HTML |
| Fase 2 | PostgreSQL, SQLAlchemy 2.x, Alembic, FastAPI, Pydantic |
| Jobs | Fila persistente com lease/claim atômico |
| Observabilidade | Logging JSON, Prometheus opcional |
| Infra | Docker Compose, GitHub Actions |
| Qualidade | Ruff, Bandit, pytest, unittest, pip-audit |

## Arquitetura

```text
fontes.json
    │
    ▼
crawler/config.py  ── validação/expansão
    │
    ▼
crawler/sources.py ── HTTP seguro, robots, SSRF, retry
    │
    ▼
crawler/extraction.py ── HTML/RSS/PDF → blocos → datas
    │
    ▼
crawler/database.py ── SQLite agenda.db (legado)
    │
    ├── crawler/export.py ── JSON/CSV/ICS/HTML/webhook
    │
    └── workers/runner.py ── job → crawler → migrate_sqlite
                                │
                                ▼
                         PostgreSQL (Fase 2)
                                │
                                ▼
                         FastAPI /api/v1
                                │
                                ├── API pública
                                ├── API administrativa
                                └── /docs (Swagger)
```

### Diretórios principais

| Caminho | Função |
|---|---|
| `crawler/` | Crawler, configuração, extração, datas, banco legado, exports, monitor, revisão. |
| `crawler/persistence/` | Modelos SQLAlchemy, engine, sessões e repositórios. |
| `crawler/services/` | Revisão humana com auditoria no PostgreSQL. |
| `crawler/jobs.py` | Fila persistente de jobs. |
| `crawler/cache.py` | Cache HTTP condicional. |
| `crawler/migrate_sqlite.py` | Migração SQLite→PostgreSQL. |
| `api/` | FastAPI, schemas, segurança, middlewares e routers. |
| `workers/` | Worker de jobs. |
| `migrations/` | Migrações Alembic. |
| `tests/` | Testes da Fase 1 e Fase 2. |
| `docs/` | Contratos, arquitetura, saúde, troubleshooting e API. |
| `docker/` | Dockerfiles da API e do worker. |

## Como rodar

### Requisitos

- Python 3.12 recomendado. O projeto usa dependências que não compilam no Python 3.14 local.
- Docker e Docker Compose para a stack completa.
- PostgreSQL 16 para a Fase 2.

### Opção A — Docker Compose

```bash
cp .env.example .env
```

Edite o `.env`:

```env
POSTGRES_PASSWORD=uma-senha-forte
ADMIN_API_KEY=uma-chave-administrativa
INTEGRATION_API_KEY=uma-chave-de-integracao
CORS_ALLOWED_ORIGINS=http://localhost:3000
```

Subir a stack:

```bash
docker compose up --build -d
docker compose ps
curl http://127.0.0.1:8000/health
```

Serviços:

| Serviço | Função |
|---|---|
| `postgres` | Banco PostgreSQL 16. |
| `migrate` | Aplica `alembic upgrade head` e termina. |
| `api` | FastAPI na porta 8000. |
| `worker` | Consome jobs, executa crawler e migra para PostgreSQL. |

Logs:

```bash
docker compose logs -f api worker
```

Encerrar:

```bash
docker compose down
```

### Opção B — Local

```bash
python3.12 -m venv .venv312
.venv312/bin/python -m pip install -e ".[dev]"
```

Configure o banco:

```bash
export DATABASE_URL=postgresql+psycopg://rota:rota@localhost:5432/rota
export ADMIN_API_KEY=uma-chave-administrativa
```

Aplique o schema e migre os dados históricos:

```bash
.venv312/bin/alembic upgrade head
.venv312/bin/python -m crawler.migrate_sqlite --source agenda.db --dry-run
.venv312/bin/python -m crawler.migrate_sqlite --source agenda.db --verify
```

Suba API e worker:

```bash
.venv312/bin/uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
.venv312/bin/python -m workers.runner
```

Para testar sem PostgreSQL:

```bash
export DATABASE_URL=sqlite:///./phase2.db
.venv312/bin/alembic upgrade head
.venv312/bin/python -m crawler.migrate_sqlite --source agenda.db --verify
```

### Comandos Makefile

```bash
make install
make lint
make test
make migrate
make api
make worker
make docker-up
make docker-down
```

## API e Swagger

A Fase 2 já inclui documentação interativa automática do FastAPI.

| URL | Descrição |
|---|---|
| `http://127.0.0.1:8000/docs` | Swagger UI. |
| `http://127.0.0.1:8000/redoc` | ReDoc. |
| `http://127.0.0.1:8000/openapi.json` | Spec OpenAPI 3.1. |
| `http://127.0.0.1:8000/health` | Health curto. |
| `http://127.0.0.1:8000/health/live` | Liveness. |
| `http://127.0.0.1:8000/health/ready` | Readiness com checagem do banco. |
| `http://127.0.0.1:8000/metrics` | Métricas Prometheus, se a dependência estiver disponível. |

A spec é gerada a partir dos schemas Pydantic e dos routers. Não é preciso escrever Swagger manualmente.

Exportar a spec:

```bash
curl -s http://127.0.0.1:8000/openapi.json -o docs/openapi.json
```

### Base da API

- URL base: `http://127.0.0.1:8000/api/v1`
- Content-Type: `application/json`
- Paginação: `page`, `page_size` (máximo 200), `sort`, `order`
- Resposta paginada:

```json
{
  "data": [],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 0,
    "total_pages": 0
  }
}
```

- Erros seguem RFC 9457 (`application/problem+json`) e incluem `request_id`.
- Rate limit padrão: 120 requisições por 60 segundos por IP.
- Rotas públicas não exigem chave.
- Rotas administrativas exigem `X-API-Key`.

### Endpoints públicos

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/instituicoes` | Lista instituições. |
| GET | `/api/v1/instituicoes/{instituicao_id}` | Detalha instituição. |
| GET | `/api/v1/instituicoes/{instituicao_id}/campi` | Campi da instituição. |
| GET | `/api/v1/instituicoes/{instituicao_id}/cursos` | Cursos da instituição. |
| GET | `/api/v1/instituicoes/{instituicao_id}/vestibulares` | Vestibulares da instituição. |
| GET | `/api/v1/instituicoes/{instituicao_id}/editais` | Editais da instituição. |
| GET | `/api/v1/instituicoes/{instituicao_id}/bolsas` | Bolsas da instituição. |
| GET | `/api/v1/campi` | Lista campi. |
| GET | `/api/v1/campi/{campus_id}` | Detalha campus. |
| GET | `/api/v1/cursos` | Lista cursos. |
| GET | `/api/v1/cursos/{curso_id}` | Detalha curso. |
| GET | `/api/v1/vestibulares` | Lista processos seletivos. |
| GET | `/api/v1/vestibulares/{processo_id}` | Detalha processo seletivo. |
| GET | `/api/v1/editais` | Lista documentos/editais. |
| GET | `/api/v1/editais/{documento_id}` | Detalha documento. |
| GET | `/api/v1/bolsas` | Lista bolsas. |
| GET | `/api/v1/bolsas/{bolsa_id}` | Detalha bolsa. |
| GET | `/api/v1/eventos` | Lista eventos. |
| GET | `/api/v1/eventos/{evento_id}` | Detalha evento. |
| GET | `/api/v1/calendarios` | Lista calendários acadêmicos. |
| GET | `/api/v1/calendarios/{calendario_id}` | Detalha calendário. |
| GET | `/api/v1/prazos` | Lista prazos/eventos. |
| GET | `/api/v1/prazos/proximos` | Prazos próximos; `dias` padrão 15. |
| GET | `/api/v1/prazos/inscricoes-abertas` | Processos com inscrições abertas. |
| GET | `/api/v1/busca` | Busca textual; `q` obrigatório, `limit` padrão 50. |
| GET | `/api/v1/agenda` | Agenda no contrato legado. |
| GET | `/api/v1/agenda/export/json` | Export JSON da agenda. |
| GET | `/api/v1/agenda/export/csv` | Export CSV da agenda. |
| GET | `/api/v1/agenda/export/ics` | Export ICS da agenda. |

Filtros comuns por recurso:

| Recurso | Filtros |
|---|---|
| Instituições | `cidade`, `estado`, `natureza`, `situacao` |
| Campi | `instituicao_id`, `cidade`, `estado` |
| Cursos | `instituicao_id`, `campus_id`, `modalidade`, `turno`, `grau`, `situacao` |
| Vestibulares | `instituicao_id`, `ano`, `semestre`, `situacao` |
| Editais | `instituicao_id`, `tipo`, `situacao` |
| Bolsas | `instituicao_id`, `categoria`, `situacao` |
| Eventos | `instituicao_id`, `categoria`, `tipo`, `status`, `confianca`, `inicio`, `fim`, `atualizado_desde` |
| Calendários | `instituicao_id`, `ano`, `semestre` |
| Prazos | `instituicao_id`, `categoria`, `status` |

Exemplos:

```bash
curl -s "http://127.0.0.1:8000/api/v1/eventos?page=1&page_size=5"
curl -s "http://127.0.0.1:8000/api/v1/cursos?modalidade=EAD&situacao=ativo"
curl -s "http://127.0.0.1:8000/api/v1/prazos/proximos?dias=30"
curl -s "http://127.0.0.1:8000/api/v1/busca?q=pedagogia&limit=20"
curl -s "http://127.0.0.1:8000/api/v1/agenda/export/ics"
```

### Endpoints administrativos

Requerem `X-API-Key` com o valor de `ADMIN_API_KEY`.

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/admin/fontes` | Lista fontes e saúde. |
| GET | `/api/v1/admin/fontes/health` | Resumo de saúde das fontes. |
| GET | `/api/v1/admin/fontes/{fonte_id}` | Detalha fonte. |
| GET | `/api/v1/admin/execucoes` | Lista execuções. |
| GET | `/api/v1/admin/execucoes/{execucao_id}` | Detalha execução. |
| POST | `/api/v1/admin/crawl` | Cria job de coleta; `fonte` opcional. |
| GET | `/api/v1/admin/jobs/{job_id}` | Consulta job. |
| GET | `/api/v1/admin/revisoes` | Lista revisões; `status` opcional. |
| POST | `/api/v1/admin/eventos/{event_id}/confirmar` | Confirma evento; exige `observacao`. |
| POST | `/api/v1/admin/eventos/{event_id}/cancelar` | Cancela evento; exige `observacao`. |
| POST | `/api/v1/admin/eventos/{event_id}/publicar` | Publica evento; exige `observacao`. |
| POST | `/api/v1/admin/eventos/{event_id}/ocultar` | Oculta evento. |

Exemplos:

```bash
export ADMIN_API_KEY=uma-chave-administrativa

curl -s -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/fontes"

curl -s -X POST -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/crawl?fonte=UNESP"

curl -s -X POST -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/eventos/e1/confirmar?observacao=edital%20oficial"
```

A documentação completa e navegável está em `docs/api.md` e em `/docs`.

## Crawler legado

```bash
# Validar fontes.json
python crawler.py --validate-config

# Modo check: valida acesso e extração sem gravar
python crawler.py --check

# Coleta rápida, sem Google News
python crawler.py --sem-noticias

# Coleta completa
python crawler.py

# Somente uma fonte
python crawler.py --only IFSP

# Somente campus
python crawler.py --campus

# Saúde das fontes
python crawler.py --health

# Dry-run: não grava banco, exports ou notificações
python crawler.py --dry-run
```

**Atenção:** não use `--reset` em dados reais. Ele apaga `agenda.db`. Nunca apague `agenda.db` manualmente.

## Revisão humana

CLI legada:

```bash
python -m crawler.review listar --db agenda.db
python -m crawler.review historico <id> --db agenda.db
python -m crawler.review confirmar <id> --observacao "edital oficial" --db agenda.db
python -m crawler.review alterar <id> --inicio 2027-06-01 --fim 2027-06-08 --observacao "mudança por edital" --db agenda.db
python -m crawler.review cancelar <id> --observacao "edital revogado" --db agenda.db
python -m crawler.review ocultar <id> --observacao "não publicar" --db agenda.db
```

Pela API, use os endpoints administrativos de revisão. Toda ação grava `historico` com antes/depois, autor e timestamp.

Regras:

- Confirmar, cancelar e publicar exigem evidência oficial em `observacao`.
- A revisão nunca altera o `id` do evento.
- Datas em ISO `YYYY-MM-DD`; fim não pode ser anterior ao início.
- Fonte de revisão deve ser HTTPS.

## Migração SQLite → PostgreSQL

A migração é idempotente e lê o SQLite em modo somente leitura.

```bash
# Diagnóstico sem escrever
python -m crawler.migrate_sqlite --source agenda.db --dry-run

# Migração com contagem de origem/destino
python -m crawler.migrate_sqlite --source agenda.db --batch-size 500 --verify
```

Tabelas copiadas: instituições derivadas, eventos, documentos, cursos, bolsas, calendários, vestibulares, fontes, execuções, fontes/execuções, histórico, revisões, webhooks e aliases.

O worker executa essa migração automaticamente após cada coleta bem-sucedida. Para dados históricos, rode a migração local antes de iniciar a API.

## Jobs e worker

O worker:

1. Recupera jobs abandonados.
2. Reivindica um job com `FOR UPDATE SKIP LOCKED` no PostgreSQL.
3. Executa o crawler legado.
4. Migra o SQLite resultante para o PostgreSQL.
5. Finaliza o job ou agenda nova tentativa.

Variáveis:

| Variável | Padrão | Descrição |
|---|---|---|
| `WORKER_ONCE` | `0` | Se `1`, executa um job e encerra. |
| `SQLITE_SOURCE` | `agenda.db` | Banco legado lido após a coleta. |
| `DATABASE_URL` | — | Destino PostgreSQL. |

## Observabilidade

- Logs JSON com `timestamp`, `level`, `service`, `environment`, `request_id`, `job_id` e `message`.
- `X-Request-ID` em todas as respostas.
- Métricas Prometheus opcionais em `/metrics`:
  - `rota_http_requests_total`
  - `rota_http_latency_seconds`
  - `rota_collections_total`
  - `rota_jobs_total`
  - `rota_cache_total`

## Configuração

| Variável | Padrão | Descrição |
|---|---|---|
| `DATABASE_URL` | — | PostgreSQL da Fase 2. |
| `DATABASE_POOL_SIZE` | `5` | Pool de conexões. |
| `DATABASE_MAX_OVERFLOW` | `10` | Overflow do pool. |
| `APP_NAME` | `Rota AI` | Nome exibido no Swagger. |
| `APP_ENV` | `development` | Ambiente. |
| `DEBUG` | `0` | Debug; proibido em produção. |
| `CORS_ALLOWED_ORIGINS` | vazio | Origens separadas por vírgula. |
| `ADMIN_API_KEY` | — | Chave das rotas administrativas. |
| `INTEGRATION_API_KEY` | — | Chave de integração reservada. |
| `RATE_LIMIT_ENABLED` | `1` | Ativa rate limit. |
| `RATE_LIMIT_REQUESTS` | `120` | Requisições por janela. |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Janela do rate limit. |
| `LOG_LEVEL` | `INFO` | Nível de log. |
| `LOG_FORMAT` | `json` | Formato de log. |
| `CRAWLER_CONCURRENCY` | `3` | Concorrência do crawler. |
| `CRAWLER_TIMEOUT` | `30` | Timeout HTTP. |
| `CRAWLER_MAX_RETRIES` | `3` | Retentativas. |
| `WEBHOOK_URL` | — | Webhook opcional. |
| `WEBHOOK_TOKEN` | — | Token Bearer do webhook. |
| `WEBHOOK_STRUCTURED` | `0` | `1` envia payload v1. |
| `ALLOW_HTTP_WEBHOOK` | `0` | Permite HTTP local. |
| `TELEGRAM_BOT_TOKEN` | — | Telegram opcional. |
| `TELEGRAM_CHAT_ID` | — | Telegram opcional. |
| `DELAY` | `1.0` | Delay entre requisições. |
| `CONTATO` | `uso educacional` | Contato no User-Agent. |

## Contratos de dados

- `docs/eventos.json` / `docs/eventos.csv`: eventos completos.
- `docs/agenda_rota_universitaria.json` / `.csv`: contrato de integração.
- `docs/faculdades/*.json`: cursos, editais, calendários, eventos, bolsas e vestibulares.
- `docs/events.schema.json`: schema base.
- `situacao_publicacao`: `publicado|oculto|cancelado`.
- `situacao_temporal`: `futuro|em_andamento|encerrado|sem_data`.

Mudanças incompatíveis exigem versão nova do contrato e migração explícita.

## Testes e qualidade

```bash
python -m unittest discover -s tests
pytest --cov=crawler --cov=api --cov=workers --cov-report=term-missing
ruff check crawler api workers migrations tests
bandit -q -r crawler api workers -x tests
DATABASE_URL=sqlite:///./ci.db alembic upgrade head
```

A suíte atual cobre 152 testes, incluindo API, jobs, cache, revisão e migração.

## CI

- `.github/workflows/ci.yml`: Ruff, testes, migração, Bandit e pip-audit.
- `.github/workflows/crawler.yml`: coleta agendada, validação de artefatos e publicação.

## Segurança

- Não versionar `agenda.db` com dados de produção, tokens ou credenciais.
- Segredos somente via ambiente ou GitHub Secrets.
- Webhooks de produção exigem HTTPS; HTTP local requer `ALLOW_HTTP_WEBHOOK=1`.
- Downloads respeitam robots.txt, limites de tamanho, redirects validados e bloqueio SSRF.
- CSV usa prefixo seguro contra formula injection.
- API administrativa exige `X-API-Key`.
- PostgreSQL deve usar usuário dedicado e senha via ambiente/secret.
- Em produção, `ADMIN_API_KEY` e `INTEGRATION_API_KEY` são obrigatórias.

## Backup e restauração

```bash
cp agenda.db agenda.db.bak.$(date +%Y%m%d)
cp -r docs docs.bak.$(date +%Y%m%d)
```

Restauração:

```bash
cp agenda.db.bak.<data> agenda.db
python crawler.py
```

Não use `--reset` para restaurar.

## Troubleshooting

| Problema | Ação |
|---|---|
| `Configuração inválida` | `python crawler.py --validate-config`. |
| `BLOQUEADO_POR_ROBOTS` | Não contornar; procurar fonte oficial alternativa. |
| `Download excede limite` | Reduzir `max_follow` ou usar fonte menor. |
| `Webhook HTTP bloqueado` | Usar HTTPS ou `ALLOW_HTTP_WEBHOOK=1` apenas local. |
| API não sobe | Verificar `DATABASE_URL`, `ADMIN_API_KEY` e `alembic upgrade head`. |
| `503 ADMIN_API_KEY não configurada` | Definir `ADMIN_API_KEY`. |
| `429` | Reduzir `RATE_LIMIT_REQUESTS` ou aguardar a janela. |
| Migração | Rodar `--dry-run` antes de `--verify`. |
| Docker | `docker compose logs api worker` e `docker compose ps`. |
| Export inválido | `python -m crawler.export`. |

## Limites conhecidos

- O crawler não foi testado em todos os sites reais; rode `--check` e ajuste `fontes.json`.
- Datas lidas de texto podem errar contexto; confirme `automatico` no edital oficial.
- Sites só com imagem/JavaScript pesado não são lidos.
- A API não lê `agenda.db`; ela lê PostgreSQL.
- O worker faz a ponte legado→PostgreSQL; a coleta futura deve persistir diretamente no PostgreSQL.
- LLM/RAG e recuperação assistida de fontes estão fora desta fase.

## Roadmap

| Fase | Status |
|---|---|
| Fase 1 — estabilização e confiabilidade | Concluída. |
| Fase 2 — PostgreSQL, API, jobs, cache, observabilidade | Implementada. |
| Fase 3 — coleta nativa em PostgreSQL, LLM/RAG e recuperação assistida | Pendente. |

## Documentação relacionada

- `docs/api.md` — referência completa da API.
- `docs/architecture.md` — arquitetura.
- `docs/data-contracts.md` — contratos.
- `docs/source-health.md` — saúde das fontes.
- `docs/testing.md` — testes.
- `docs/troubleshooting.md` — troubleshooting.
- `RELATORIO_FASE_2.md` — relatório da Fase 2.
- `CHANGELOG.md` — histórico.