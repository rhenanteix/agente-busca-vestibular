# Rota Education API

Infraestrutura aberta de dados educacionais, API, IA e ferramentas para desenvolvedores. O projeto é a base de dados da Rota Universitária da Ribeira Connect, não uma plataforma educacional concorrente.

Escopo exclusivo: Vale do Ribeira. A qualidade dos dados é determinística e inclui proveniência, evidências, frescor, snapshots e API de transparência.

## Demonstração

- [Official landing page](https://rhenanteix.github.io/agente-busca-vestibular/)
- [Legacy agenda panel](https://rhenanteix.github.io/agente-busca-vestibular/agenda/index.html)
- [Data Transparency Center](https://rhenanteix.github.io/agente-busca-vestibular/transparency/index.html)
- [Swagger](https://rhenanteix.github.io/agente-busca-vestibular/api.html)
- [OpenAPI](https://rhenanteix.github.io/agente-busca-vestibular/openapi.json)

A demonstração usa snapshots estáticos reais. O GitHub Pages não hospeda o backend FastAPI.

## Início rápido

```bash
docker compose up -d
curl http://127.0.0.1:8000/api/v1/instituicoes?estado=SP
```

## Endpoints principais

- `/api/v1/instituicoes`, `/cursos`, `/processos-seletivos`, `/editais`, `/bolsas`, `/eventos`.
- `/api/v1/oportunidades`, `/programas`, `/noticias`, `/municipios`, `/indicadores`.
- `/api/v1/datasets`, `/api/v1/datasets/{id}`, `/api/v1/changes`.
- `/api/v1/metadata/coverage`, `/freshness`, `/sources`, `/version`.
- `/api/v1/transparency/summary`, `/quality`, `/coverage`, `/freshness`, `/sources`, `/history`, `/updates`, `/methodology`.
- `/api/v1/eventos/{id}/evidencias`, `/eventos/{id}/historico`.
- `/api/v1/ai/chat`, `/api/v1/ai/health`.

## SDKs e ferramentas

- Python: `sdk/python`.
- TypeScript: `sdk/typescript`.
- CLI: `python -m cli.rota api health`.
- MCP: `python -m mcp.server`.

## Desenvolvimento

```bash
python -m pip install -e ".[dev]"
pytest
ruff check crawler api workers cli mcp tests
```

Consulte `docs/` para adaptadores, datasets, MCP, self-hosting, privacidade e integração com a Ribeira Connect.