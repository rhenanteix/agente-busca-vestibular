# Troubleshooting

- `Configuração inválida`: execute `python crawler.py --validate-config`.
- `BLOQUEADO_POR_ROBOTS`: não contornar; procurar fonte oficial alternativa.
- `Download excede limite`: reduzir `max_follow` ou usar fonte menor.
- `Webhook HTTP bloqueado`: usar HTTPS ou `ALLOW_HTTP_WEBHOOK=1` apenas local.
- Banco: restaurar backup `agenda.db.bak.*`; nunca usar `--reset` em produção.
- Export inválido: `python -m crawler.export`.