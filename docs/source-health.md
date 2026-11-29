# Saúde das fontes

`python crawler.py --health` e `docs/fontes.json`.

Estados: OK, SEM_NOVIDADES, FONTE_OPCIONAL_AUSENTE,
BLOQUEADO_POR_ROBOTS, TIMEOUT, SSL_ERROR, HTTP_ERROR, PARSE_ERROR,
PDF_SEM_TEXTO, COLETA_PARCIAL, FONTE_DESATUALIZADA, ERRO.

Ausência de novidade não é falha. HTTP 200 não implica conteúdo válido.
Bloqueios de robots não são contornados.

A Fase 2 expõe a mesma saúde em `GET /api/v1/admin/fontes/health` e `GET /health/ready`.