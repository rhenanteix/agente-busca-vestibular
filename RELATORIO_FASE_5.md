# Relatório da Fase 5 — Inteligência Educacional Regional

## 1. Objetivo

Entregar inteligência educacional regional para o Vale do Ribeira sem duplicar a plataforma consumidora. O repositório permanece como infraestrutura de dados, API, IA e ferramentas para desenvolvedores.

## 2. Escopo regional

- Configuração em `config/regions/vale-do-ribeira.json`.
- 23 municípios do cadastro regional existente.
- Códigos IBGE e novas inclusões permanecem pendentes de validação oficial.
- Estados implementados: `regional`, `regional_online`, `regional_institution`, `external_relevant`, `out_of_scope` e `unknown`.
- Classificação por município, cidade da instituição, cidade do campus, público-alvo e vínculo institucional.

## 3. Inteligência educacional

- `crawler/intelligence/taxonomy.py`: categorias educacionais, palavras-chave e subcategorias de eventos.
- `crawler/intelligence/deduplication.py`: deduplicação por `external_id`, URL, hash de conteúdo e título + data.
- `crawler/intelligence/regional_agent.py`: análise regional com categorias, escopo, publicação e exigência de evidência.
- `crawler/regional/`: região, municípios e registro mestre de instituições conhecidas.

## 4. Coleta social autorizada

- `crawler/collectors/social/instagram.py` implementa provedores mock, manual, Meta Business Discovery e conta autorizada.
- O provedor padrão é sintético e não acessa a rede.
- O provedor Meta retorna indisponível até haver aplicativo aprovado, token e permissões institucionais.
- Checkpoint incremental por perfil evita reprocessar publicações já vistas.
- Novos modelos `SocialProfile` e `SocialPost` persistem perfis, permissões, status de verificação e publicações.

## 5. Multimodal

- `crawler/multimodal/ocr.py`: OCR local com provedor mock e espaço para Tesseract.
- `crawler/multimodal/vision.py`: extração de texto de imagens.
- `crawler/multimodal/transcription.py`: transcrição de áudio opcional, desabilitada por padrão.
- `crawler/multimodal/processor.py`: combina legenda, OCR e categorias educacionais.
- O OCR padrão é sintético; produção exige provedor real configurado.

## 6. API regional

Principais endpoints:

- Eventos: `/api/v1/eventos/proximos`, `/eventos/gratuitos`, `/eventos/comunidade`.
- Oportunidades: `/api/v1/oportunidades/abertas`, `/oportunidades/recentes`.
- Processos seletivos: `/api/v1/processos-seletivos/abertos`.
- Instituições e municípios: `/api/v1/instituicoes/{id}/eventos`, `/api/v1/municipios/{municipio}/eventos`.
- Calendário: `/api/v1/calendario/regional`, `/api/v1/calendarios/regional.ics`.
- Feeds: `/api/v1/feeds/eventos.xml`, `/vestibulares.xml`, `/bolsas.xml`.
- Social: `/api/v1/social/profiles`, `/api/v1/social/posts`.
- Inteligência: `/api/v1/intelligence/overview`, `/coverage`, `/opportunities`, `/educational-trends`.

A ordem dos routers foi ajustada para que rotas regionais estáticas não sejam capturadas por rotas dinâmicas como `/eventos/{evento_id}`.

## 7. SDKs e MCP

- Python: `regional_events`, `free_events`, `open_admissions`, `community_opportunities`, `regional_calendar` e `intelligence`.
- TypeScript: `regionalEvents`, `freeEvents`, `openAdmissions`, `communityOpportunities`, `regionalCalendar` e `intelligence`.
- MCP: ferramentas `list_regional_events`, `list_free_events`, `list_community_opportunities`, `search_educational_events`, `search_regional_opportunities`, `get_institution_events` e `get_regional_calendar`.

## 8. Dados e migração

- Migração `0004_phase5` adiciona campos regionais e tabelas `social_profiles` e `social_posts`.
- `site_oficial` já existia na migração `0001_phase2`; por isso não foi recriada na Fase 5.
- Migração validada em SQLite: `upgrade head`, `downgrade 0003_phase4` e `upgrade head`.
- Repositórios regionais e `OportunidadeRepository.list_open` atualizados.
- `crawler/datasets.py` aplica `sanitize_row` antes de exportar JSON/CSV/JSONL.

## 9. Documentação

- `docs/regional.md`: escopo, componentes, endpoints, deduplicação, privacidade e limitações.
- `docs/api.md`: seção de inteligência regional.
- `README.md`: status, funcionalidades, grupos de endpoints e exemplos regionais.
- `ROADMAP.md`: Fase 5 e pendências.
- `CHANGELOG.md`: versão 2.3.0.
- `docs/openapi.json`: regenerado com os novos caminhos.

## 10. Testes executados

- `pytest -q`: 177 testes passando.
- `ruff check crawler api cli mcp tests scripts`: All checks passed.
- Node 22 `--experimental-strip-types --test sdk/typescript/test/*.test.ts`: 2 testes passando.
- Migração SQLite: upgrade/downgrade/upgrade concluídos.
- OpenAPI: 94 paths; rotas regionais presentes.
- `mypy` não executado porque o binário não está disponível em `.venv312/bin/mypy`.

## 11. Segurança e privacidade

- Provedores sociais e OCR padrão não acessam a rede.
- Perfis e publicações exigem autorização institucional.
- Dados pessoais são mascarados por `crawler/privacy.py`.
- Nenhuma instituição, curso ou URL fictícia foi inserida na base.
- Nenhuma credencial real foi versionada.

## 12. Pendências

- Validar códigos IBGE e novas inclusões regionais com fontes oficiais.
- Configurar provedores reais de Instagram, OCR e transcrição.
- Executar validação final em PostgreSQL/pgvector real.
- Adicionar adaptadores reais por instituição e matriz de cobertura validada.
- Publicar pacotes/imagens somente com autorização.

## 13. Comportamento não executado

- Não houve deploy.
- Não houve `git push`.
- Não houve merge.
- Nenhuma alteração foi feita no repositório da Ribeira Connect.

## 14. Conclusão

A Fase 5 entrega a base regional do Vale do Ribeira com escopo explícito, taxonomia, deduplicação, coleta social autorizada, multimodal, API, feeds, calendário, SDKs e MCP. Os itens que dependem de provedores reais, códigos oficiais ou banco de produção permanecem documentados como pendentes.