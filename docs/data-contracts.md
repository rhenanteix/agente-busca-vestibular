# Contratos de dados

- `docs/eventos.json`: evento completo com campos legados e novos.
- `docs/agenda_rota_universitaria.json`: contrato de integração, preserva `id`, `status`, `confianca`, `cancelado`.
- `docs/faculdades/*.json`: cursos, editais, calendários, eventos, bolsas, vestibulares.
- `docs/events.schema.json`: schema base; campos novos são aditivos.
- `situacao_publicacao`: `publicado|oculto|cancelado`.
- `situacao_temporal`: `futuro|em_andamento|encerrado|sem_data`.

Mudanças incompatíveis exigem versão nova do contrato e migração explícita.