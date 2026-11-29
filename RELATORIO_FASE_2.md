# Relatório da Fase 2

## Escopo entregue

- PostgreSQL via SQLAlchemy 2.x e Alembic.
- API FastAPI em `/api/v1` com paginação, filtros, exports e healthchecks.
- Autenticação administrativa por `X-API-Key`, rate limit e erros RFC 9457.
- Fila persistente de jobs com claim atômico, lease, retry e recuperação.
- Worker que executa o crawler legado e copia o resultado para o PostgreSQL.
- Cache HTTP condicional por ETag, Last-Modified e hash de conteúdo.
- Revisão humana com auditoria (`historico`) no PostgreSQL.
- Migração idempotente SQLite→PostgreSQL sem apagar `agenda.db`.
- Docker Compose com PostgreSQL, migração, API e worker.
- CI ampliado, Ruff, Bandit, testes e documentação.

## Preservação do legado

- `agenda.db` não foi apagado nem alterado.
- IDs, datas ISO, JSON/CSV/ICS e contratos da Rota Universitária permanecem.
- A migração lê o SQLite em modo somente leitura e faz `merge` idempotente no destino.
- O worker continua executando o crawler legado; a persistência PostgreSQL ocorre após a coleta.

## Validação executada

- Ruff: `ruff check crawler api workers migrations tests` — OK.
- Bandit: `bandit -q -r crawler api workers -x tests` — OK.
- pip-audit: `pip-audit -r requirements.txt` — sem vulnerabilidades conhecidas.
- Testes: 152 testes `unittest`/`pytest` — OK.
- Alembic: `DATABASE_URL=sqlite:///./ci-phase2.db alembic upgrade head` — OK.
- Migração real em banco temporário: 210 eventos, 1541 documentos, 86 registros de histórico, 8 execuções, 78 fontes, 522 fontes/execuções e 41 aliases; contagens de origem e destino conferem.
- Docker Compose: `docker compose config` — OK.

## Limitações e próximos passos

- Não houve execução contra um PostgreSQL real neste ambiente; a validação foi feita com SQLite e configuração do Compose.
- O worker faz a ponte legado→PostgreSQL; a coleta futura deve passar a persistir diretamente no PostgreSQL.
- LLM/RAG e recuperação assistida de fontes permanecem fora desta fase.
- Produção deve definir `ADMIN_API_KEY`, `INTEGRATION_API_KEY`, senha do PostgreSQL e `CORS_ALLOWED_ORIGINS`.