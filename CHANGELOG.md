# Changelog

## 2.2.0 - Fase 4

- Domínios educacionais `oportunidades`, `programas` e `noticias`.
- Adaptadores extensíveis com registro e exemplo.
- Endpoints `/oportunidades`, `/programas`, `/noticias`, `/municipios`, `/indicadores`, `/metadata/*`.
- Datasets JSON/CSV/JSONL com manifesto, checksum e ETag.
- Feed incremental `/changes`.
- SDK Python e TypeScript, CLI `rota` e MCP Server.
- Landing page estática, governança, privacidade e self-hosting.
- CI ampliado e OpenAPI exportável.

## 2.1.0 - Fase 2

- PostgreSQL/SQLAlchemy/Alembic com migração idempotente do SQLite legado.
- FastAPI `/api/v1`, healthchecks, rate limit, API keys e exports JSON/CSV/ICS.
- Fila persistente de jobs com lease/claim atômico e worker.
- Cache HTTP condicional por ETag/Last-Modified/hash.
- Observabilidade JSON e métricas Prometheus opcionais.
- Docker Compose, CI ampliado e testes de API/jobs/cache/revisão/migração.

## 2.0.0 - Fase 1

- Validação obrigatória de `fontes.json` antes da coleta e novos modos `--validate-config`, `--dry-run`, `--campus`, `--health`.
- Transporte HTTP centralizado com SSRF, redirects validados, streaming, limite de tamanho, retry e robots.
- Identidade canônica, aliases, deduplicação e proteção de revisões humanas.
- Exportação preserva status/confiabilidade, ICS com UID persistente e validação de artefatos.
- Webhooks com retry/backoff, idempotência e registro persistente.
- Monitoramento unificado e integração dos módulos de campus.
- CI separado da coleta, lint/testes/segurança e remoção de caches do versionamento.