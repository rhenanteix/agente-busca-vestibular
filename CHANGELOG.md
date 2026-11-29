# Changelog

## 2.0.0 - Fase 1

- Validação obrigatória de `fontes.json` antes da coleta e novos modos `--validate-config`, `--dry-run`, `--campus`, `--health`.
- Transporte HTTP centralizado com SSRF, redirects validados, streaming, limite de tamanho, retry e robots.
- Identidade canônica, aliases, deduplicação e proteção de revisões humanas.
- Exportação preserva status/confiabilidade, ICS com UID persistente e validação de artefatos.
- Webhooks com retry/backoff, idempotência e registro persistente.
- Monitoramento unificado e integração dos módulos de campus.
- CI separado da coleta, lint/testes/segurança e remoção de caches do versionamento.