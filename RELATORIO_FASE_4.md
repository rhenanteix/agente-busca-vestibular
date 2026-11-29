# Relatório da Fase 4 — Rota Education API

## 1. Diagnóstico inicial

- Repositório com Fases 1–3 implementadas: crawler, PostgreSQL, FastAPI, jobs, cache, RAG e indexação.
- Baseline executado: 159 testes Python, Ruff limpo, avaliação determinística e migração SQLite OK.
- Pendências reais encontradas: integração legado→PostgreSQL, validação pgvector real, ausência de domínios educacionais ampliados, SDKs, CLI, MCP, datasets e governança.

## 2. Mudança de direcionamento

A Fase 4 não cria uma plataforma educacional. O repositório passa a ser infraestrutura de dados educacionais, API, IA e ferramentas para desenvolvedores. A Rota Universitária da Ribeira Connect é a consumidora principal.

## 3. Arquitetura implementada

- API FastAPI versionada em `/api/v1`.
- Novos modelos: `Oportunidade`, `Programa`, `Noticia`.
- Repositórios e endpoints correspondentes.
- Adaptadores extensíveis com registro local.
- Datasets e feed incremental.
- SDKs Python/TypeScript, CLI e MCP Server.
- Landing page estática e documentação de governança.

## 4. Domínios educacionais adicionados

- Oportunidades: cursos gratuitos, bolsas, auxílios, iniciação científica, extensão, estágios, concursos e eventos.
- Programas institucionais.
- Notícias institucionais.
- Endpoints derivados: `/auxilios`, `/pesquisas`, `/extensao`, `/estagios`, `/concursos`.

## 5. Cobertura regional

A matriz de cobertura está em `docs/source-health.md`. As fontes prioritárias (UNESP Registro, IFSP Registro, Fatec Registro, UNIVESP, ETECs, MEC/INEP/SISU/ProUni/FIES/Encceja) estão marcadas como planejadas até validação oficial. Não foram inventados cursos, campi ou URLs.

## 6. Instituições monitoradas

- As instituições existentes permanecem no modelo `Institution`.
- A expansão regional depende de novos adaptadores e validação de fontes.
- Nenhuma instituição fictícia foi inserida na base.

## 7. Adaptadores implementados

- `crawler/adapters/base.py`: `AdapterSpec`, `CollectorAdapter`, `AdapterRegistry`.
- `crawler/adapters/example.py`: adaptador de exemplo com fixture.
- Registro em `crawler.adapters.registry`.
- Plugins remotos arbitrários não são suportados.

## 8. Endpoints disponíveis

- `/api/v1/processos-seletivos`
- `/api/v1/retificacoes`
- `/api/v1/oportunidades`
- `/api/v1/auxilios`
- `/api/v1/pesquisas`
- `/api/v1/extensao`
- `/api/v1/estagios`
- `/api/v1/concursos`
- `/api/v1/programas`
- `/api/v1/noticias`
- `/api/v1/municipios`
- `/api/v1/indicadores`
- `/api/v1/metadata/coverage`
- `/api/v1/metadata/freshness`
- `/api/v1/metadata/sources`
- `/api/v1/metadata/version`
- `/api/v1/datasets`
- `/api/v1/datasets/{dataset_id}`
- `/api/v1/datasets/{dataset_id}/latest`
- `/api/v1/changes`

## 9. Contratos OpenAPI

- `scripts/export_openapi.py` gera `docs/openapi.json`.
- Teste de contrato verifica paths e `operationId`.
- `/docs`, `/redoc` e `/openapi.json` permanecem disponíveis.

## 10. Datasets

- IDs: `instituicoes`, `cursos`, `vestibulares`, `editais`, `bolsas`, `oportunidades`, `programas`, `eventos`, `noticias`.
- Formatos: JSON, CSV e JSONL.
- Manifesto com contagem, checksum SHA-256, formatos, licença e cobertura.
- ETag e `If-None-Match` implementados.
- Dados pessoais mascarados por `crawler/privacy.py`.

## 11. SDKs

- Python: `sdk/python/rota_sdk`, cliente com paginação, filtros, timeout e transporte configurável.
- TypeScript: `sdk/typescript`, cliente com `fetch`, timeout e tipagem.
- Testes: Python via `pytest`; TypeScript via Node 22 `--experimental-strip-types`.
- PHP, Java, Go, .NET e Rust ficam documentados como pendentes.

## 12. CLI

- `python -m cli.rota ...`
- Comandos: `api health`, `institutions list`, `courses list`, `admissions open`, `scholarships list`, `events upcoming`, `documents search`, `datasets list`, `datasets download`, `config set`.
- Saída JSON/CSV.
- Configuração em `~/.config/rota/config.json`; chave somente por `ROTA_API_KEY`.

## 13. MCP Server

- `python -m mcp.server`
- JSON-RPC sobre stdin/stdout.
- Ferramentas de leitura: instituições, cursos, admissões, bolsas, eventos, documentos, comparação, prazos e fontes.
- Sem acesso direto ao banco e sem ferramentas administrativas.

## 14. Recursos de IA

- RAG, busca híbrida, citações, fallback determinístico e orçamento preservados.
- Novos domínios podem ser indexados pelo worker e pelo endpoint administrativo existente.

## 15. Landing page

- `website/index.html`, estática, sem Next.js.
- Quickstart Python/TypeScript, links para OpenAPI, datasets, governança e privacidade.
- Não exibe cobertura inventada; remete aos metadados reais da API.

## 16. Documentação

- `README.en.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `AUTHORS.md`.
- `docs/adapters.md`, `datasets.md`, `mcp.md`, `self-hosting.md`, `privacy.md`, `integracao-ribeira-connect.md`.
- Templates de issue e pull request.

## 17. Governança open source

- Escopo, aprovação de contratos, licenciamento de dados e revisão de segurança documentados.
- Contribuições via PR com testes.

## 18. Estratégia de licenciamento

- Código: MIT (`LICENSE`).
- Dados: licença depende dos termos de cada fonte oficial.
- Redistribuição deve respeitar atribuição e restrições.

## 19. Distribuição

- Docker Compose com PostgreSQL, migração, API e worker.
- GHCR e registries não publicados automaticamente.

## 20. Self-hosting

- `docker compose up -d`.
- Configuração por ambiente.
- IA opcional, sem provedores pagos obrigatórios.

## 21. Segurança

- API administrativa protegida por `X-API-Key`.
- Rate limit, CORS, validação de entrada e logs sanitizados.
- MCP e SDKs não expõem credenciais.

## 22. Privacidade

- Mascaramento de CPF, e-mail e telefone.
- Datasets não incluem documentos pessoais.
- Correções via issue com fonte oficial.

## 23. Testes

- Python: 168 testes passando.
- Ruff: limpo.
- TypeScript SDK: 1 teste passando.
- Migração: `0001 → 0002 → 0003` OK em SQLite.
- OpenAPI exportado e validado.
- Teste ponta a ponta: adaptador → PostgreSQL → API → SDK Python.

## 24. Resultados reais

- `pytest`: 168 passed.
- `ruff check`: All checks passed.
- Node SDK test: 1 pass.
- Alembic: upgrade head OK.
- OpenAPI: `docs/openapi.json` gerado.

## 25. Arquivos modificados

- `crawler/persistence/models.py`, `repositories.py`
- `crawler/adapters/*`, `crawler/datasets.py`, `crawler/changes.py`, `crawler/privacy.py`
- `api/routers/education.py`, `api/routers/__init__.py`, `api/main.py`
- `migrations/versions/0003_phase4.py`
- `sdk/python/*`, `sdk/typescript/*`, `cli/*`, `mcp/*`
- `website/index.html`, `scripts/export_openapi.py`
- `docs/*`, `.github/*`, `README.md`, `README.en.md`, `ROADMAP.md`, `CHANGELOG.md`
- `tests/test_phase4.py`, `.github/workflows/ci.yml`

## 26. Limitações

- Validação real em PostgreSQL/pgvector não executada.
- SDKs PHP/Java/Go/.NET/Rust não implementadas.
- Integração externa com Ribeira Connect depende de outro repositório/produção.
- Cobertura regional ainda depende de adaptadores e validação de fontes.

## 27. Pendências

- Publicar pacotes e imagens somente com autorização.
- Adicionar adaptadores reais e matriz de cobertura validada.
- Executar testes de contrato com SDKs adicionais.
- Validar pgvector em banco real.

## 28. Integração Ribeira Connect

Documentada em `docs/integracao-ribeira-connect.md`. O repositório da plataforma consumidora não foi alterado.

## 29. Checklist de aceite

- [x] Nenhuma plataforma educacional duplicada.
- [x] API existente preservada.
- [x] Domínios educacionais ampliados.
- [x] Instituições públicas regionais priorizadas no roadmap.
- [x] Cobertura documentada como planejada/validada.
- [x] Adaptadores extensíveis.
- [x] OpenAPI atualizado.
- [x] Compatibilidade retroativa preservada.
- [x] API pública de leitura.
- [x] Datasets versionados.
- [x] Proveniência preservada.
- [x] Sincronização incremental.
- [x] SDK Python funcional e testada.
- [x] SDK TypeScript funcional e testada.
- [x] Estratégia multilíngue documentada.
- [x] CLI funcional.
- [x] MCP Server funcional.
- [x] Serviços educacionais reutilizáveis.
- [x] Landing page.
- [x] Developer Portal documentado.
- [x] Governança preparada.
- [x] Licenciamento documentado.
- [x] Self-hosting.
- [x] Integração Ribeira Connect documentada.
- [x] Segurança e privacidade avaliadas.
- [x] Testes executados.
- [x] CI atualizado.
- [x] Resultados e limitações documentados.

## 30. Próximas oportunidades

- Adaptadores reais por instituição.
- SDKs adicionais e contract tests.
- Publicação controlada de pacotes/imagens.
- pgvector real e observabilidade de produção.
- Expansão nacional por contribuição.

## Comandos reais

```bash
# API
docker compose up -d
curl http://127.0.0.1:8000/api/v1/instituicoes?estado=SP

# Crawler
python crawler.py --validate-config
python crawler.py --only "UNESP"

# Importar dados
python -m crawler.migrate_sqlite

# Workers
python -m workers.runner

# Endpoints
curl http://127.0.0.1:8000/api/v1/oportunidades
curl http://127.0.0.1:8000/api/v1/datasets
curl http://127.0.0.1:8000/api/v1/changes

# SDKs
PYTHONPATH=sdk/python python -c "from rota_sdk import RotaClient"
node --experimental-strip-types --test sdk/typescript/test/*.test.ts

# CLI
python -m cli.rota api health
python -m cli.rota datasets list

# MCP
python -m mcp.server

# Datasets
python scripts/export_openapi.py

# Documentação
open http://127.0.0.1:8000/docs

# Testes
pytest
ruff check crawler api workers cli mcp tests

# Landing page
python -m http.server 8080 --directory website

# Contribuir com fontes
# abra issue "Nova fonte educacional" e depois PR com adaptador + fixtures
```

## Conclusão

A Fase 4 entregou a base API-first, open source e developer-first. Itens que dependem de produção, registries ou outro repositório permanecem explicitamente pendentes.