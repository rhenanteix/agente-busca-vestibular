# Saúde das fontes

`python crawler.py --health` e `docs/fontes.json`.

Estados: OK, SEM_NOVIDADES, FONTE_OPCIONAL_AUSENTE,
BLOQUEADO_POR_ROBOTS, TIMEOUT, SSL_ERROR, HTTP_ERROR, PARSE_ERROR,
PDF_SEM_TEXTO, COLETA_PARCIAL, FONTE_DESATUALIZADA, ERRO.

Ausência de novidade não é falha. HTTP 200 não implica conteúdo válido.
Bloqueios de robots não são contornados.

A Fase 2 expõe a mesma saúde em `GET /api/v1/admin/fontes/health` e `GET /health/ready`.

## Matriz de cobertura

| Fonte | Instituição | Cursos | Processos | Editais | Bolsas | Eventos | Notícias |
|---|---|---|---|---|---|---|---|
| UNESP Registro | planejado | planejado | planejado | planejado | planejado | planejado | planejado |
| IFSP Registro | planejado | planejado | planejado | planejado | planejado | planejado | planejado |
| Fatec Registro | planejado | planejado | planejado | planejado | planejado | planejado | planejado |
| UNIVESP | planejado | planejado | planejado | planejado | planejado | planejado | planejado |
| ETECs | planejado | planejado | planejado | planejado | planejado | planejado | planejado |
| MEC/INEP/SISU/ProUni/FIES/Encceja | planejado | planejado | planejado | planejado | planejado | planejado | planejado |

A matriz é atualizada somente após validação da fonte e da licença de redistribuição. Não há cobertura inventada.