# Qualidade dos dados

A qualidade é determinística e separada do ciclo de vida e da publicação.

## Estados

- `verification_status`: `human_verified`, `automatically_validated`, `pending_review`, `estimated`, `conflicting`, `unverified`.
- `lifecycle_status`: `upcoming`, `ongoing`, `completed`, `cancelled`, `unknown`.
- `publication_status`: `published`, `hidden`, `cancelled`, `draft`.
- `freshness_status`: `fresh` (<= 7 dias), `aging` (<= 30 dias), `stale` (> 30 dias), `unknown`.
- `source_status`: `healthy`, `no_news`, `blocked`, `unavailable`, `error`, `partial`, `stale`, `unknown`.

## Regras

- URL ou título não promovem registro legado a verificado.
- Evidência precisa sustentar o valor publicado.
- Confiança de LLM não é probabilidade de acerto.
- Ausência de novidade não é falha.
- Sucesso do workflow não implica sucesso de todas as fontes.
- Eventos fora do Vale do Ribeira não aparecem em consultas regionais.
- Previsões não aparecem como prazos confirmados.
- Dados antigos permanecem no histórico, sem aparecer como vigentes.
- Bloqueios de `robots.txt` não são contornados.
- Mocks não são apresentados como integração real.

## Indicadores

Os indicadores e denominadores estão em `/api/v1/transparency/methodology` e `crawler/quality/service.py`. Quando não há dados suficientes, o valor é `null` e a limitação é documentada.

## Proveniência

Cada registro pode ter fonte, instituição, campus, URL original, tipo, datas, hash, versão, trecho, página, método de extração, validações, histórico e revisão. Consulte `/api/v1/eventos/{id}/evidencias` e `/api/v1/eventos/{id}/historico`.

## Snapshots

Snapshots de qualidade são persistidos em `quality_snapshots` e expostos em `/api/v1/transparency/history`. O histórico não é inventado antes da implementação.

## Contato

- Autor: Rhenan Silverio Teixeira
- GitHub: https://github.com/rhenanteix
- LinkedIn: https://www.linkedin.com/in/rhenan-silverio-b52322a8/
- E-mail: rhenancontato@gmail.com