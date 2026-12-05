# Fontes de dados

O escopo é exclusivamente o Vale do Ribeira. Instituições públicas são prioridade, sem exclusão de instituições privadas regionais.

## Instituições prioritárias

| Instituição | Município | URL oficial | Situação |
|---|---|---|---|
| UNESP Campus Registro | Registro | https://www.registro.unesp.br/ | cadastro regional; cobertura depende de adaptador validado |
| IFSP Campus Registro | Registro | https://www.ifsp.edu.br/ | cadastro regional; cobertura depende de adaptador validado |
| Fatec Registro | Registro | https://fatecregistro.cps.sp.gov.br/ | cadastro regional; cobertura depende de adaptador validado |
| UNIVESP | São Paulo | https://univesp.br/ | cadastro regional; polos regionais dependem de validação |
| UNIVR/Unisepe | Registro | não cadastrado | cadastro regional; URL oficial pendente |
| ETECs regionais | Vale do Ribeira | https://www.cps.sp.gov.br/ | planejado; validar por unidade |
| Centro Paula Souza | São Paulo | https://www.cps.sp.gov.br/ | planejado; validar por unidade |

## Matriz de cobertura

A matriz por categoria é calculada em `/api/v1/transparency/coverage` e no snapshot estático `docs/data/coverage.json`.

Categorias: cursos, vestibulares, editais, eventos, bolsas, pesquisa, extensão, notícias, calendários e Instagram institucional.

## Status de fontes

Estados normalizados: `healthy`, `no_news`, `blocked`, `unavailable`, `error`, `partial`, `stale`, `unknown`.

- `no_news` não é falha.
- `blocked` indica bloqueio por `robots.txt`; o projeto não contorna.
- `unavailable` inclui timeout, HTTP, SSL e ausência opcional.
- `error` inclui falha de interpretação e PDF sem texto.

## Monitoramento legado

O snapshot estático de 29/11/2026 considera 78 fontes registradas em `docs/fontes.json`, 39 bloqueadas por robots, 11 sem novidades e 22 com erro. Esses números são do artefato legado, não do PostgreSQL.

## Redes sociais

Instagram institucional só é coletado com conta autorizada, aplicativo Meta aprovado, token e permissões. O provedor padrão é sintético e não acessa a rede.

### Agente escolar — perfis validados em 2026-12-04

| Perfil | Instituição | Município | Seguidores |
|---|---|---|---|
| [@unespregistro](https://www.instagram.com/unespregistro/) | UNESP Campus Registro | Registro | 2.304 |
| [@fatecregistro](https://www.instagram.com/fatecregistro/) | Fatec Registro | 2.910 |
| [@rgtifsp](https://www.instagram.com/rgtifsp/) | IFSP Campus Registro | Registro | 3.896 |

Cadastro em `crawler/regional/social_profiles.py`, visível em `GET /api/v1/social/profiles`. Detalhes em `docs/agente-escolar.md`.

## Contato

- Autor: Rhenan Silverio Teixeira
- GitHub: https://github.com/rhenanteix
- LinkedIn: https://www.linkedin.com/in/rhenan-silverio-b52322a8/
- E-mail: rhenancontato@gmail.com