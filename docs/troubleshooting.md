# Troubleshooting

- `Configuração inválida`: execute `python crawler.py --validate-config`.
- `BLOQUEADO_POR_ROBOTS`: não contornar; procurar fonte oficial alternativa.
- `Download excede limite`: reduzir `max_follow` ou usar fonte menor.
- `Webhook HTTP bloqueado`: usar HTTPS ou `ALLOW_HTTP_WEBHOOK=1` apenas local.
- Banco: restaurar backup `agenda.db.bak.*`; nunca usar `--reset` em produção.
- Export inválido: `python -m crawler.export`.
- API não sobe: verificar `DATABASE_URL`, `ADMIN_API_KEY` e `alembic upgrade head`.
- `503 ADMIN_API_KEY não configurada`: definir a chave administrativa.
- `429`: reduzir `RATE_LIMIT_REQUESTS` ou aguardar a janela.
- Migração: rodar `python -m crawler.migrate_sqlite --source agenda.db --dry-run` antes de `--verify`.
- Docker: `docker compose logs api worker` e `docker compose ps`.