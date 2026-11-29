# Relatório da Fase 3

## Escopo entregue

- Processamento de PDF, HTML, RSS e texto com limites de tamanho/páginas.
- Extração determinística de campos com evidências e versionamento.
- Chunking, embeddings, persistência e busca híbrida textual/vetorial.
- RAG com citações, abstinência e fallback determinístico.
- Agentes especializados e orquestrador com limites explícitos.
- Ferramentas tipadas de consulta e comparação.
- Segurança para conteúdo externo, orçamento, uso, observabilidade e memória.
- Avaliação determinística em `evaluation/` e CLI `python -m crawler.ai.evaluate`.
- Migração `0002_phase3` com tabelas de extração, chunks, embeddings, runs e uso.
- API pública `/api/v1/ai/health`, `/api/v1/ai/chat`, `/api/v1/ai/compare` e `/api/v1/ai/usage`.
- API administrativa `/api/v1/admin/ai/index` para indexar documento ou pendentes.
- Indexação automática após jobs de coleta no worker, controlada por `AI_INDEX_ON_CRAWL`.

## Integrações

- O worker executa a coleta, migra o resultado e então indexa documentos pendentes.
- O endpoint administrativo permite reprocessar um documento específico ou uma fila limitada.
- O orquestrador bloqueia respostas quando o orçamento diário/mensal é excedido.
- Chamadas de RAG e indexação registram uso e métricas Prometheus quando disponível.

## Validação executada

- Testes: suíte completa com `pytest`.
- Lint: `ruff check crawler api workers tests evaluation`.
- Avaliação: `python -m crawler.ai.evaluate --suite all`.
- Migração: `alembic upgrade head` em SQLite.

## Limitações

- A validação vetorial real em PostgreSQL/pgvector depende de um banco de teste com a extensão `vector`.
- A indexação automática faz requisições HTTP aos documentos oficiais; em produção, respeite limites de acesso e cache.
- Prompts e modelos são configuráveis por variáveis de ambiente; não há prompt versionado em arquivo nesta fase.