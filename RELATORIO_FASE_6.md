# Relatório da Fase 6 — Credibilidade, Transparência e Qualidade dos Dados

## 1. Objetivo

Consolidar qualidade determinística, proveniência, evidências, transparência operacional, governança e cobertura regional do Vale do Ribeira, preservando o histórico das Fases 1–5.

## 2. Qualidade determinística

- `crawler/quality/states.py`: estados de verificação, ciclo de vida, publicação, frescor e fonte.
- `crawler/quality/service.py`: serviços de qualidade, saúde de fontes, cobertura, proveniência e relatório.
- `crawler/quality/snapshots.py`: construção, persistência e listagem de snapshots.
- `crawler/persistence/models.py`: modelo `QualitySnapshot`.
- `migrations/versions/0005_phase6.py`: tabela `quality_snapshots` e extensão `vector` apenas no PostgreSQL.

Estados implementados:

- Verificação: `human_verified`, `automatically_validated`, `pending_review`, `estimated`, `conflicting`, `unverified`.
- Ciclo de vida: `upcoming`, `ongoing`, `completed`, `cancelled`, `unknown`.
- Publicação: `published`, `hidden`, `cancelled`, `draft`.
- Frescor: `fresh` (<= 7 dias), `aging` (<= 30 dias), `stale` (> 30 dias), `unknown`.
- Fonte: `healthy`, `no_news`, `blocked`, `unavailable`, `error`, `partial`, `stale`, `unknown`.

## 3. API de transparência

Novos endpoints:

- `/api/v1/transparency/summary`
- `/api/v1/transparency/quality`
- `/api/v1/transparency/coverage`
- `/api/v1/transparency/freshness`
- `/api/v1/transparency/sources`
- `/api/v1/transparency/history`
- `/api/v1/transparency/updates`
- `/api/v1/transparency/methodology`
- `/api/v1/eventos/{evento_id}/evidencias`
- `/api/v1/eventos/{evento_id}/historico`

A versão da API foi atualizada para `2.4.0`. O OpenAPI exportado contém 104 paths.

## 4. Data Transparency Center

- `website/transparency/index.html`: página estática.
- `docs/transparency/index.html`: artefato publicado.
- `docs/landing/index.html`: landing estática.
- `scripts/export_transparency.py`: gera snapshots reais a partir de `docs/fontes.json` e `docs/eventos.json`.
- `.github/workflows/pages.yml`: executa o export antes do upload do GitHub Pages.

O snapshot estático não consulta PostgreSQL e declara essa limitação explicitamente.

## 5. Indicadores reais do snapshot

Fonte: `docs/data/quality.json`, gerado em 29/11/2026.

- Fontes cadastradas: 78.
- Fontes monitoradas: 17.
- Fontes saudáveis: 0.
- Fontes sem novidades: 11.
- Fontes bloqueadas: 39.
- Fontes indisponíveis: 6.
- Registros: 19.
- Registros com evidência válida: 0.
- Registros revisados: 0.
- Registros pendentes: 17.
- Eventos: 19.
- Instituições no snapshot: 3.
- Última coleta bem-sucedida: 2026-11-29T19:23:46+00:00.
- Distribuição de frescor: 14 fresh, 5 aging, 0 stale, 0 unknown.

Métricas sem dados suficientes permanecem `null` ou zero, conforme a limitação documentada.

## 6. Correções estruturais

- Paginação de `eventos/proximos` e `OportunidadeRepository.list_open` corrigida para filtrar e contar antes de limitar.
- `SEM_NOVIDADES` passou a ser tratado como saudável, não como falha.
- Ordem dos routers ajustada para rotas regionais estáticas não serem capturadas por rotas dinâmicas.
- Checkpoint incremental do Instagram corrigido para não reprocessar publicações já vistas.
- Migração `0005_phase6` não executa `CREATE EXTENSION` em SQLite.
- `site_oficial` não é recriado indevidamente; já existia na migração `0001_phase2`.

## 7. SDKs e MCP

- Python: `transparency_summary`, `transparency_quality`, `transparency_coverage`, `transparency_freshness`, `transparency_sources`, `transparency_history`, `transparency_updates`, `transparency_methodology`, `event_evidences`, `event_history`.
- TypeScript: `transparencySummary`, `transparencyQuality`, `transparencyCoverage`, `transparencyFreshness`, `transparencySources`, `transparencyHistory`, `transparencyUpdates`, `transparencyMethodology`, `eventEvidences`, `eventHistory`.
- MCP: `get_transparency_summary`, `get_transparency_quality`, `get_transparency_coverage`, `get_transparency_freshness`, `get_transparency_sources`, `get_transparency_history`, `get_transparency_updates`, `get_transparency_methodology`, `get_event_evidences`, `get_event_history`.

## 8. Governança e documentação

- `DATA_LICENSE.md`: licença de software, dados próprios e fontes externas.
- `DATA_SOURCES.md`: instituições prioritárias, matriz de cobertura e status de fontes.
- `DATA_QUALITY.md`: estados, regras, indicadores e proveniência.
- `CITATION.cff`: citação acadêmica e autoria.
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `GOVERNANCE.md`, `MAINTAINERS.md`, `SECURITY.md`: atualizados.
- `README.md` e `README.en.md`: demonstração, transparência, roadmap e citação.
- `CHANGELOG.md`: versão 2.4.0.
- `ROADMAP.md`: Fase 6 e pendências.

## 9. CI e release

- `.github/workflows/ci.yml`: serviço PostgreSQL com pgvector, `DATABASE_URL` de teste e migração `upgrade head` → `downgrade 0004_phase5` → `upgrade head`.
- `.github/workflows/release.yml`: workflow manual de validação, testes, migração, snapshot estático e evidências.
- Nenhum release, deploy ou publicação de pacote foi executado nesta fase.

## 10. Testes executados

- `pytest -q`: 182 testes passando.
- `ruff check crawler api cli mcp tests scripts sdk/python`: All checks passed.
- Node 22 `--experimental-strip-types --test sdk/typescript/test/*.test.ts`: 2 testes passando.
- Migração SQLite: `upgrade head`, `downgrade 0004_phase5` e `upgrade head` concluídos.
- OpenAPI: 104 paths; endpoints de transparência presentes.
- `git diff --check`: sem erros de whitespace.
- `mypy` não executado porque o binário não está disponível em `.venv312/bin/mypy`.

## 11. Segurança e privacidade

- Endpoints públicos não expõem registros ocultos, credenciais ou logs internos.
- Snapshots não incluem dados pessoais.
- `robots.txt` continua respeitado; bloqueios não são contornados.
- Mocks permanecem identificados como sintéticos.
- Nenhuma credencial real foi versionada.

## 12. Pendências

- Validar PostgreSQL/pgvector real e concorrência.
- Configurar provedores reais de Instagram, OCR e transcrição.
- Validar códigos IBGE e novas fontes regionais.
- Adicionar adaptadores reais por instituição e matriz de cobertura validada.
- Publicar pacotes, imagens ou release somente com autorização explícita.
- Executar `git push`, merge ou deploy somente quando solicitado.