# Contratos de dados

- `docs/eventos.json`: evento completo com campos legados e novos.
- `docs/agenda_rota_universitaria.json`: contrato de integração, preserva `id`, `status`, `confianca`, `cancelado`.
- `docs/faculdades/*.json`: cursos, editais, calendários, eventos, bolsas, vestibulares.
- `docs/events.schema.json`: schema base; campos novos são aditivos.
- `situacao_publicacao`: `publicado|oculto|cancelado`.
- `situacao_temporal`: `futuro|em_andamento|encerrado|sem_data`.

Mudanças incompatíveis exigem versão nova do contrato e migração explícita.

## API Fase 2

- `GET /api/v1/{instituicoes,campi,cursos,vestibulares,editais,bolsas,eventos,calendarios,prazos}`: paginação, filtros e ordenação.
- `GET /api/v1/agenda` e `/api/v1/agenda/export/{json,csv,ics}`: contrato legado preservado.
- Referência completa: `docs/api.md` e `/docs`.
- `GET /health`, `/health/live`, `/health/ready`, `/metrics`.
- Rotas `/api/v1/admin/*` exigem `X-API-Key` administrativa.
- Erros usam RFC 9457 (`application/problem+json`) com `request_id`.