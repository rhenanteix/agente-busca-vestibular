# RELATÓRIO FASE 1

## 1. Resumo executivo

Implementação da Fase 1 do Roadmap Rota AI 2.0 no repositório local. O pipeline
passa a validar configuração antes de qualquer efeito, usar transporte HTTP
centralizado com limites e proteção SSRF, preservar identidade/status na
exportação, registrar revisões e integrar os módulos de campus.

## 2. Diagnóstico inicial

- Baseline: 129 testes `unittest` passavam.
- 78 fontes monitoradas no histórico: 39 bloqueadas por robots, 18 erro geral,
  5 HTML não reconhecido, 4 timeout, 10 sem novidades, 2 OK.
- Schema `agenda.db`: 192 eventos, 1.522 documentos, 68 registros de histórico.
- Caches `.pyc` versionados; `campus_*` não integrados ao CLI.

## 3. Bugs corrigidos

- `validar_config` não era chamada no fluxo principal.
- `--check` abria banco e podia gerar efeitos.
- Export recalculava status e gerava UID de ICS por título/data.
- Webhook sem backoff/Retry-After/idempotência/falhas persistentes.
- Painel usava `innerHTML` e JSON embutido sem serialização segura.
- HTTP sem limite efetivo, validação de redirects ou SSRF.
- `campus_monitor` usava schema incompatível e `finish(..., None)`.
- Revisão podia ser sobrescrita por coleta divergente.

## 4. Arquivos criados

`pyproject.toml`, `.env.example`, `SECURITY.md`, `CHANGELOG.md`, `ROADMAP.md`,
`docs/architecture.md`, `docs/data-contracts.md`, `docs/source-health.md`,
`docs/testing.md`, `docs/troubleshooting.md`, `.github/workflows/ci.yml`,
`tests/test_http_security.py`, `tests/test_security_exports.py`,
`tests/test_webhook_retry.py`, `tests/test_campus_integration.py`.

## 5. Arquivos modificados

`crawler/*` (cli, config, sources, extraction, dates, database, reliability,
export, webhook, monitor, review, review_ui, campus_*), `fontes.json`,
`painel_template.html`, `.gitignore`, `.github/workflows/crawler.yml`,
testes existentes ajustados aos novos status/timeout.

## 6. Alterações arquiteturais

- Pipeline único: configuração → seleção → download → extração → validação →
  identidade → persistência → monitoramento → exportação → notificação.
- Transporte HTTP centralizado; adaptadores campus usam a mesma política.
- Identidade canônica + aliases; revisão humana protegida por pendência.
- Monitoramento unificado no schema `execucoes/fontes_estado/fontes_execucoes`.

## 7. Alterações no banco

Migração aditiva em `eventos` (`publicado`, `situacao_temporal`, `evidencia`,
`id_oficial`, `edicao`, `fase`, `curso`, `campus`) e novas tabelas
`revisoes_pendentes`, `eventos_aliases`, `webhook_entregas`, `campus_*`.
Nenhum ID histórico foi alterado; backup local criado.

## 8. Compatibilidade

Campos legados de JSON/CSV/webhook preservados. `agenda_rota_universitaria`
mantém contrato e passa a preservar `status`. ICS usa ID persistente.

## 9. Testes executados

- `python3 -m unittest discover -s tests`: **140 testes, OK**.
- `python3 crawler.py --validate-config`: OK.
- `python3 crawler.py --check --only "IFSP Campus"`: 63 datas/10 links.
- `python3 crawler.py --check --only "Fatec"`: 1 data/4 links.
- `python3 -m crawler.export`: artefatos validados.

## 10. Cobertura

Não medida com pytest-cov neste ambiente; suíte determinística ampliada de
129 para 140 testes, incluindo segurança HTTP, XSS/CSV, retry e integração campus.

## 11. Vulnerabilidades mitigadas

SSRF/IP interno, redirects não validados, download ilimitado, XSS no painel,
CSV formula injection, webhook sem retry/idempotência, CSRF na revisão local.

## 12. Saúde das fontes

Diagnóstico histórico preservado em `docs/fontes.json`; bloqueios de robots
permanecessem respeitados. Novas execuções usam status granular. Não houve
contorno de bloqueios nem dados fictícios.

## 13. Limitações e pendências

- Diagnóstico individual completo das fontes críticas e recuperação de URLs
  alternativas dependem de execução de rede prolongada.
- Cobertura pytest-cov e pip-audit não executados localmente.
- UNESP XAJAX segue dependente de engenharia reversa/ambiente autorizado.

## 14. Instalação

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## 15. Execução

```bash
python crawler.py --validate-config
python crawler.py --check
python crawler.py --dry-run
python crawler.py --campus
python crawler.py --health
python -m unittest discover -s tests
```

## 16. Rollback

```bash
cp agenda.db.bak.<timestamp> agenda.db
git checkout -- crawler fontes.json painel_template.html
```

## 17. Checklist de aceite

- [x] Configuração validada antes da execução.
- [x] `--check` não modifica banco.
- [x] `--dry-run` sem efeitos persistentes.
- [x] Testes automatizados passando.
- [x] Campus integrado.
- [x] Monitoramento com schema consistente.
- [x] Robots respeitado.
- [x] Downloads com limite.
- [x] XSS/SSRF mitigados.
- [x] Identidade persistente.
- [x] Revisão protegida.
- [x] Status preservado.
- [x] ICS com ID estável.
- [x] Webhook retry/idempotência.
- [x] Schemas validados.
- [x] CI em PR.
- [x] Histórico preservado.
- [x] Caches removidos do versionamento.
- [ ] Diagnóstico completo das fontes críticas.
- [x] Integração Rota Universitária preservada.

## 18. Recomendações Fase 2

PostgreSQL/FastAPI, observabilidade, recuperação assistida de fontes e
migração controlada do banco versionado.