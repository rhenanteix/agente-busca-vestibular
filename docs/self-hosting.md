# Self-hosting

```bash
cp .env.example .env
docker compose up -d
```

Serviços: PostgreSQL, migração, API e worker. A indexação de IA é opcional e controlada por `AI_ENABLED`, `RAG_ENABLED` e `AI_INDEX_ON_CRAWL`.

Para produção, defina `ADMIN_API_KEY`, `INTEGRATION_API_KEY`, senha do PostgreSQL e `CORS_ALLOWED_ORIGINS`. Não publique imagens ou pacotes automaticamente.