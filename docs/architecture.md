# Arquitetura

Monólito modular Python. `crawler/cli.py` orquestra o pipeline:

Configuração → seleção → download HTTP seguro → extração → normalização →
validação → identidade/deduplicação → persistência SQLite → monitoramento →
exportação JSON/CSV/ICS/HTML → notificação/webhook.

- `sources.py`: política HTTP, SSRF, robots, rate limit, retry.
- `extraction.py`: HTML/RSS/PDF.
- `database.py`/`reliability.py`: persistência, identidade, auditoria.
- `campus_*`: adaptadores institucionais e dados estruturados.
- `export.py`/`campus_export.py`: contratos legados e novos.
- `monitor.py`/`campus_monitor.py`: schema único de saúde.

SQLite é o banco da Fase 1. `agenda.db` contém histórico e não deve ser apagado.

## Fase 2

- `api/`: FastAPI sob `/api/v1`, healthchecks, rate limit, API keys e exports.
- `crawler/persistence/`: modelos SQLAlchemy 2.x, repositórios e sessões.
- `crawler/services/review.py`: revisão humana com auditoria no PostgreSQL.
- `crawler/jobs.py`: fila persistente com claim atômico, lease e recuperação.
- `crawler/cache.py`: cache HTTP condicional por ETag/Last-Modified/hash.
- `workers/runner.py`: worker que consome jobs e executa o crawler.
- `migrations/`: Alembic; `crawler/migrate_sqlite.py` copia o legado sem apagar `agenda.db`.
- `docker-compose.yml`: PostgreSQL, migração, API e worker.

O SQLite legado permanece como fonte histórica e compatível; o PostgreSQL é o destino da Fase 2.