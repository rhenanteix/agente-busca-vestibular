# Referência da API

A API da Fase 2 é FastAPI e já publica documentação interativa:

| URL | Conteúdo |
|---|---|
| `/docs` | Swagger UI da API em execução. |
| `/redoc` | ReDoc da API em execução. |
| `/openapi.json` | OpenAPI 3.1 da API em execução. |
| `/health` | Health curto. |
| `/health/live` | Liveness. |
| `/health/ready` | Readiness com banco. |
| `/metrics` | Métricas Prometheus opcionais. |

No GitHub Pages, use:

- `https://rhenanteix.github.io/agente-busca-vestibular/api.html` — Swagger estático.
- `https://rhenanteix.github.io/agente-busca-vestibular/openapi.json` — spec exportada.
- `https://rhenanteix.github.io/agente-busca-vestibular/` — landing page oficial.
- `https://rhenanteix.github.io/agente-busca-vestibular/agenda/index.html` — painel legado.

Base local: `http://127.0.0.1:8000/api/v1`.

## Autenticação

- Rotas públicas: sem chave.
- Rotas administrativas: `X-API-Key: $ADMIN_API_KEY`.
- Sem `ADMIN_API_KEY` configurada, as rotas administrativas retornam `503`.
- Chave inválida retorna `401`.
- Rate limit padrão: 120 requisições por 60 segundos por IP; exceder retorna `429` com `Retry-After`.

## Convenções

### Paginação

| Parâmetro | Padrão | Limite |
|---|---|---|
| `page` | `1` | — |
| `page_size` | `20` | 200 |
| `sort` | por recurso | precisa ser permitido |
| `order` | `asc` | `asc` ou `desc` |

Resposta:

```json
{
  "data": [
    {
      "id": "e1",
      "titulo": "Inscrições abertas"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 20,
    "total": 1,
    "total_pages": 1
  }
}
```

### Erros

Formato RFC 9457:

```json
{
  "type": "about:blank",
  "title": "Registro não encontrado",
  "status": 404,
  "detail": "Registro não encontrado",
  "request_id": "..."
}
```

Cabeçalhos comuns:

- `X-Request-ID`: id de rastreamento.
- `X-Content-Type-Options: nosniff`.
- `X-Frame-Options: DENY`.
- `Referrer-Policy: no-referrer`.

## Healthchecks

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/health` | Serviço ativo. |
| GET | `/health/live` | Liveness. |
| GET | `/health/ready` | Readiness; verifica `SELECT 1` no banco. |
| GET | `/metrics` | Métricas Prometheus. |

Exemplo:

```bash
curl -s http://127.0.0.1:8000/health/ready
```

## Recursos públicos

### Instituições

| Método | Caminho |
|---|---|
| GET | `/api/v1/instituicoes` |
| GET | `/api/v1/instituicoes/{instituicao_id}` |
| GET | `/api/v1/instituicoes/{instituicao_id}/campi` |
| GET | `/api/v1/instituicoes/{instituicao_id}/cursos` |
| GET | `/api/v1/instituicoes/{instituicao_id}/vestibulares` |
| GET | `/api/v1/instituicoes/{instituicao_id}/editais` |
| GET | `/api/v1/instituicoes/{instituicao_id}/bolsas` |

Filtros de listagem: `cidade`, `estado`, `natureza`, `situacao`.

```bash
curl -s "http://127.0.0.1:8000/api/v1/instituicoes?cidade=Registro&situacao=ativa"
```

### Campi

| Método | Caminho |
|---|---|
| GET | `/api/v1/campi` |
| GET | `/api/v1/campi/{campus_id}` |

Filtros: `instituicao_id`, `cidade`, `estado`.

### Cursos

| Método | Caminho |
|---|---|
| GET | `/api/v1/cursos` |
| GET | `/api/v1/cursos/{curso_id}` |

Filtros: `instituicao_id`, `campus_id`, `modalidade`, `turno`, `grau`, `situacao`.

```bash
curl -s "http://127.0.0.1:8000/api/v1/cursos?modalidade=EAD&situacao=ativo&page_size=10"
```

### Vestibulares

| Método | Caminho |
|---|---|
| GET | `/api/v1/vestibulares` |
| GET | `/api/v1/vestibulares/{processo_id}` |

Filtros: `instituicao_id`, `ano`, `semestre`, `situacao`.

### Editais

| Método | Caminho |
|---|---|
| GET | `/api/v1/editais` |
| GET | `/api/v1/editais/{documento_id}` |

Filtros: `instituicao_id`, `tipo`, `situacao`.

### Bolsas

| Método | Caminho |
|---|---|
| GET | `/api/v1/bolsas` |
| GET | `/api/v1/bolsas/{bolsa_id}` |

Filtros: `instituicao_id`, `categoria`, `situacao`.

### Eventos

| Método | Caminho |
|---|---|
| GET | `/api/v1/eventos` |
| GET | `/api/v1/eventos/{evento_id}` |

Filtros: `instituicao_id`, `categoria`, `tipo`, `status`, `confianca`, `inicio`, `fim`, `atualizado_desde`.

```bash
curl -s "http://127.0.0.1:8000/api/v1/eventos?status=automatico&inicio=2027-01-01"
```

### Calendários

| Método | Caminho |
|---|---|
| GET | `/api/v1/calendarios` |
| GET | `/api/v1/calendarios/{calendario_id}` |

Filtros: `instituicao_id`, `ano`, `semestre`.

### Prazos

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/prazos` | Lista eventos/prazos. |
| GET | `/api/v1/prazos/proximos` | Próximos N dias; `dias` padrão 15, máximo 365. |
| GET | `/api/v1/prazos/inscricoes-abertas` | Processos com inscrições abertas hoje. |

Filtros de `/prazos`: `instituicao_id`, `categoria`, `status`.

```bash
curl -s "http://127.0.0.1:8000/api/v1/prazos/proximos?dias=30"
```

### Busca

| Método | Caminho |
|---|---|
| GET | `/api/v1/busca` |

Parâmetros:

- `q`: obrigatório, 2 a 120 caracteres.
- `limit`: padrão 50, máximo 200.

Resposta:

```json
{
  "q": "pedagogia",
  "eventos": [],
  "cursos": [],
  "documentos": [],
  "bolsas": []
}
```

### Agenda e exports

| Método | Caminho | Content-Type |
|---|---|---|
| GET | `/api/v1/agenda` | `application/json` |
| GET | `/api/v1/agenda/export/json` | `application/json` |
| GET | `/api/v1/agenda/export/csv` | `text/csv; charset=utf-8` |
| GET | `/api/v1/agenda/export/ics` | `text/calendar; charset=utf-8` |

```bash
curl -s http://127.0.0.1:8000/api/v1/agenda/export/json
curl -s http://127.0.0.1:8000/api/v1/agenda/export/csv -o agenda.csv
curl -s http://127.0.0.1:8000/api/v1/agenda/export/ics -o agenda.ics
```

## Inteligência regional

A Fase 5 adiciona endpoints de leitura para o Vale do Ribeira. O escopo é definido em `config/regions/vale-do-ribeira.json` e classificado como `regional`, `regional_online`, `regional_institution`, `external_relevant`, `out_of_scope` ou `unknown`.

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/eventos/proximos` | Eventos regionais dos próximos dias. |
| GET | `/api/v1/eventos/gratuitos` | Eventos regionais gratuitos. |
| GET | `/api/v1/eventos/comunidade` | Eventos de educação comunitária. |
| GET | `/api/v1/oportunidades/abertas` | Oportunidades regionais com inscrições abertas. |
| GET | `/api/v1/oportunidades/recentes` | Oportunidades regionais recentes. |
| GET | `/api/v1/processos-seletivos/abertos` | Processos seletivos regionais abertos. |
| GET | `/api/v1/instituicoes/{id}/eventos` | Eventos por instituição regional. |
| GET | `/api/v1/instituicoes/{id}/oportunidades` | Oportunidades por instituição regional. |
| GET | `/api/v1/municipios/{municipio}/eventos` | Eventos por município. |
| GET | `/api/v1/municipios/{municipio}/oportunidades` | Oportunidades por município. |
| GET | `/api/v1/calendario/regional` | Calendário regional paginado. |
| GET | `/api/v1/calendarios/regional.ics` | Calendário regional em ICS. |
| GET | `/api/v1/feeds/eventos.xml` | Feed RSS de eventos regionais. |
| GET | `/api/v1/feeds/vestibulares.xml` | Feed RSS de vestibulares regionais. |
| GET | `/api/v1/feeds/bolsas.xml` | Feed RSS de bolsas regionais. |
| GET | `/api/v1/social/profiles` | Perfis sociais autorizados. |
| GET | `/api/v1/social/posts` | Publicações sociais coletadas. |
| GET | `/api/v1/intelligence/overview` | Resumo de inteligência regional. |
| GET | `/api/v1/intelligence/coverage` | Cobertura de fontes e municípios. |
| GET | `/api/v1/intelligence/opportunities` | Distribuição de oportunidades por tipo. |
| GET | `/api/v1/intelligence/educational-trends` | Distribuição de eventos por categoria. |

```bash
curl -s "http://127.0.0.1:8000/api/v1/eventos/gratuitos?municipio=Registro"
curl -s "http://127.0.0.1:8000/api/v1/intelligence/overview"
curl -s "http://127.0.0.1:8000/api/v1/calendarios/regional.ics" -o regional.ics
```

## Rotas administrativas

Todas exigem `X-API-Key`.

### Fontes

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/admin/fontes` | Lista fontes. |
| GET | `/api/v1/admin/fontes/health` | Saúde resumida. |
| GET | `/api/v1/admin/fontes/{fonte_id}` | Detalha fonte. |

Filtros de listagem: `status`.

```bash
curl -s -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/fontes?status=OK"
```

### Execuções

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/admin/execucoes` | Lista execuções. |
| GET | `/api/v1/admin/execucoes/{execucao_id}` | Detalha execução. |

### Jobs

| Método | Caminho | Descrição |
|---|---|---|
| POST | `/api/v1/admin/crawl` | Cria job de coleta. |
| GET | `/api/v1/admin/jobs/{job_id}` | Consulta job. |

`POST /crawl` aceita `fonte` opcional. Retorna `202` com o job.

```bash
curl -s -X POST -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/crawl?fonte=UNESP"
```

### Revisões

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/admin/revisoes` | Lista revisões; `status` opcional. |
| POST | `/api/v1/admin/eventos/{event_id}/confirmar` | Confirma; exige `observacao`. |
| POST | `/api/v1/admin/eventos/{event_id}/cancelar` | Cancela; exige `observacao`. |
| POST | `/api/v1/admin/eventos/{event_id}/publicar` | Publica; exige `observacao`. |
| POST | `/api/v1/admin/eventos/{event_id}/ocultar` | Oculta. |

```bash
curl -s -X POST -H "X-API-Key: $ADMIN_API_KEY" \
  "http://127.0.0.1:8000/api/v1/admin/eventos/e1/confirmar?observacao=edital%20oficial"
```

Ações gravam `historico` com antes/depois, ação, autor e timestamp. Confirmar, cancelar e publicar exigem evidência oficial.

## Campos principais de resposta

Os objetos podem incluir campos adicionais. Os campos mínimos úteis são:

### Evento

| Campo | Tipo | Descrição |
|---|---|---|
| `id` | string | Identificador persistente. |
| `instituicao_id` | string/null | Instituição. |
| `fonte_id` | string/null | Fonte de origem. |
| `categoria` | string/null | Categoria do evento. |
| `tipo` | string/null | Tipo legado. |
| `titulo` | string | Título. |
| `descricao` | string/null | Descrição. |
| `inicio` | string/null | Data ISO `YYYY-MM-DD`. |
| `fim` | string/null | Data ISO `YYYY-MM-DD`. |
| `status` | string | `automatico`, `conferido`, `alterado`, `cancelado`. |
| `confianca` | string | `automatico`, `previsao`, `conferido`, `cancelado`. |
| `situacao_publicacao` | string | `publicado`, `oculto`, `cancelado`. |
| `atualizado_em` | string/null | Timestamp ISO. |

### Curso

`id`, `instituicao_id`, `campus_id`, `nome`, `grau`, `modalidade`, `turno`, `duracao`, `situacao`.

### Processo seletivo

`id`, `instituicao_id`, `campus_id`, `nome`, `edicao`, `ano`, `semestre`, `inscricoes_inicio`, `inscricoes_fim`, `situacao`, `link_oficial`.

### Documento/edital

`id`, `instituicao_id`, `processo_seletivo_id`, `titulo`, `tipo`, `url`, `data_publicacao`, `versao`, `situacao`.

### Bolsa

`id`, `instituicao_id`, `nome`, `categoria`, `descricao`, `valor`, `inscricoes_inicio`, `inscricoes_fim`, `situacao`.

### Calendário

`id`, `instituicao_id`, `ano`, `semestre`, `descricao`, `url_pdf`, `data_inicio`, `data_fim`.

### Fonte

`id`, `nome`, `url`, `status`, `falhas_consecutivas`, `ultima_execucao`, `ultima_execucao_sucesso`, `atualizado_em`.

### Job

`id`, `tipo`, `fonte`, `prioridade`, `status`, `tentativas`, `resultado`, `erro`, `criado_em`, `finalizado_em`.

## Swagger e OpenAPI

O FastAPI gera a documentação automaticamente:

```bash
curl -s http://127.0.0.1:8000/openapi.json -o docs/openapi.json
```

A spec inclui:

- Schemas Pydantic de entrada/saída.
- Parâmetros de query e path.
- Respostas de erro.
- Segurança por `X-API-Key` nas rotas administrativas.

Para produção, restrinja `/docs`, `/redoc` e `/openapi.json` no reverse proxy se a documentação não for pública.

## Códigos de status

| Código | Significado |
|---|---|
| 200 | OK. |
| 202 | Job aceito. |
| 400 | Parâmetro ou regra de negócio inválida. |
| 401 | API key ausente/inválida. |
| 404 | Registro não encontrado. |
| 422 | Validação de parâmetros. |
| 429 | Rate limit excedido. |
| 503 | Dependência não configurada, como `ADMIN_API_KEY`. |