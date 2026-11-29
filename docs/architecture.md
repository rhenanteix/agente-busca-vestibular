# Arquitetura

Monólito modular Python. `crawler/cli.py` orquestra o pipeline:

Configuração → seleção → download HTTP seguro → extração → normalização →
validação → identidade/deduplicação → persistência SQLite → monitoramento →
exportação JSON/CSV/ICS/HTML → notificação/webhook.

- `sources.py`: política HTTP, SSRF, robots, rate limit, retry.
- `extraction.py`: HTML/RSS/PDF.
- `database.py`/`reliability.py`: persistência, identidade, auditoria.
- `campus_*`: adaptadores institucionais e dados estruturados.
- `export.py`/`campus_export.py`: contratos legados e novos.
- `monitor.py`/`campus_monitor.py`: schema único de saúde.

SQLite é o banco da Fase 1. `agenda.db` contém histórico e não deve ser apagado.