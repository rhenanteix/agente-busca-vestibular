# Changelog

## Não lançado — Agente Escolar

- Agente escolar do Vale do Ribeira: classifica posts de Instagram em vestibular, ENEM, SISU, ProUni, FIES, edital, bolsa, curso, evento, palestra, feira, extensão, pesquisa, notícia e calendário, com extração de prazos/datas em pt-BR e revisão humana quando a confiança não é alta.
- Provedores reais de Instagram via Graph API (`AuthorizedAccountProvider` e `MetaBusinessDiscoveryProvider`), só com `INSTAGRAM_ACCESS_TOKEN` e `INSTAGRAM_BUSINESS_ACCOUNT_ID`; sem token, o modo demo sintético continua.
- Perfis validados @unespregistro, @fatecregistro e @rgtifsp cadastrados como `SocialProfile` (idempotente), visíveis em `GET /api/v1/social/profiles`.
- Rotina `scripts/agente_escolar.py` (dry-run por padrão, `--persist` grava eventos, posts sociais e revisões) e documentação em `docs/agente-escolar.md`.
- Deduplicação dentro da mesma rodada (repost/collab só entra uma vez), corrigida a partir de um teste que a expôs.

## 2.4.0 - Fase 6

- Data Quality Engine determinística com estados de verificação, ciclo de vida, publicação, frescor e fonte.
- Proveniência por informação, evidências por evento, histórico e validação de conflitos.
- Indicadores reais com denominadores, limitações e `null` quando não há dados suficientes.
- Snapshots de qualidade, migração `0005_phase6` e histórico persistido.
- API de transparência e Data Transparency Center estático.
- Correção de paginação regional antes da limitação e tratamento de `SEM_NOVIDADES` como saudável.
- CI com PostgreSQL/pgvector, migração real e workflow manual de release.
- Governança, licenciamento de dados, fontes, qualidade, citação e segurança atualizados.
- Autoria e contato verificáveis no README, `CITATION.cff`, `MAINTAINERS.md` e `SECURITY.md`.

## 2.3.0 - Fase 5

- Escopo regional do Vale do Ribeira com 23 municípios e classificação de relevância.
- Taxonomia educacional regional, deduplicação híbrida e agente de inteligência.
- Coleta autorizada de Instagram com checkpoint incremental e provedores mock/manual/Meta.
- Processamento multimodal com OCR, visão e transcrição opcional.
- Endpoints regionais de eventos, oportunidades, processos seletivos, instituições e municípios.
- Feeds RSS, calendário ICS regional, perfis e publicações sociais.
- Ferramentas regionais no MCP e métodos regionais nos SDKs Python/TypeScript.
- Migração `0004_phase5` com novos campos e tabelas sociais.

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