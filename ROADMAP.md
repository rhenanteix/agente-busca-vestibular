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
- [x] LLM/RAG e recuperação assistida de fontes.

## Fase 3 - IA e recuperação assistida

- [x] Processamento e extração de documentos com evidências.
- [x] Chunking, embeddings e busca híbrida.
- [x] RAG com citações e fallback determinístico.
- [x] Agentes, ferramentas e orquestração limitada.
- [x] Segurança, custos, observabilidade e memória.
- [x] Avaliação determinística e relatório.
- [x] Indexação no worker e endpoint administrativo.
- [ ] Validação final em PostgreSQL/pgvector real.

## Fase 4 - Open Source, Developer Experience e Expansão

- [x] Auditoria das fases anteriores e baseline de testes.
- [x] Domínios educacionais: oportunidades, programas e notícias.
- [x] Adaptadores extensíveis com registro e exemplo.
- [x] Endpoints de oportunidades, programas, notícias, municípios e indicadores.
- [x] OpenAPI exportável e contratos versionados.
- [x] Datasets JSON/CSV/JSONL com manifesto e checksum.
- [x] Feed incremental `/changes` com ETag.
- [x] SDK Python funcional e testada.
- [x] SDK TypeScript funcional e testada.
- [x] CLI pública `rota`.
- [x] MCP Server mínimo.
- [x] Landing page estática.
- [x] Governança, templates e documentação.
- [x] Self-hosting e privacidade.
- [x] CI ampliado.
- [ ] SDKs PHP/Java/Go/.NET/Rust.
- [ ] Publicação em registries e GHCR.
- [ ] Integração externa com Ribeira Connect em produção.
- [ ] Validação final em PostgreSQL/pgvector real.

## Fase 5 - Inteligência educacional regional

- [x] Escopo regional do Vale do Ribeira com 23 municípios.
- [x] Classificação de escopo e instituições regionais conhecidas.
- [x] Taxonomia educacional, deduplicação híbrida e agente regional.
- [x] Coleta autorizada de Instagram com checkpoint incremental.
- [x] OCR/visão multimodal e transcrição opcional.
- [x] Endpoints regionais, feeds RSS e calendário ICS.
- [x] Perfis e publicações sociais.
- [x] SDKs Python/TypeScript e ferramentas MCP regionais.
- [x] Migração `0004_phase5` e testes automatizados.
- [x] Documentação regional e relatório da fase.
- [ ] Validar códigos IBGE e novas inclusões com fontes oficiais.
- [ ] Configurar provedores reais de Instagram, OCR e transcrição.
- [ ] Validar comportamento regional em PostgreSQL/pgvector real.

## Fase 6 - Credibilidade, Transparência e Qualidade dos Dados

- [x] Licenciamento e governança de dados documentados.
- [x] CITATION.cff e autoria verificável.
- [x] Data Quality Engine determinística.
- [x] Estados de verificação, ciclo de vida, publicação, frescor e fonte.
- [x] Proveniência e evidências por evento.
- [x] Indicadores reais com denominadores e limitações.
- [x] Snapshots de qualidade e histórico.
- [x] API de transparência.
- [x] Data Transparency Center estático.
- [x] Paginação regional corrigida antes da limitação.
- [x] `SEM_NOVIDADES` tratado como saudável.
- [x] CI com PostgreSQL/pgvector e migração real.
- [x] Workflow manual de release.
- [ ] Validar Instagram, OCR e transcrição com provedores reais.
- [ ] Validar pgvector e concorrência em produção.
- [ ] Capturar screenshots reais com Playwright quando disponível.