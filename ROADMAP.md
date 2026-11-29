# Roadmap

## Fase 1 - Estabilização e confiabilidade (em execução)

- [x] Configuração validada antes da coleta.
- [x] Transporte HTTP seguro e centralizado.
- [x] Identidade persistente e deduplicação.
- [x] Revisão humana protegida.
- [x] Exportação/ICS/webhooks.
- [x] Campus integrado.
- [x] CI e documentação base.
- [ ] Diagnóstico completo de todas as fontes críticas.
- [ ] Cobertura total dos contratos de export.

## Fase 2 - Escala e qualidade

- [x] PostgreSQL/SQLAlchemy/Alembic.
- [x] FastAPI `/api/v1`, healthchecks, rate limit e API keys.
- [x] Fila persistente de jobs e worker.
- [x] Cache HTTP condicional e coletas incrementais.
- [x] Observabilidade JSON/Prometheus.
- [x] Migração SQLite→PostgreSQL sem apagar `agenda.db`.
- [x] Docker Compose, CI e testes da Fase 2.
- [ ] Integração completa do crawler legado com persistência PostgreSQL.
- [ ] LLM/RAG e recuperação assistida de fontes.