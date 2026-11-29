# Inteligência educacional regional

A Fase 5 concentra a inteligência educacional no Vale do Ribeira sem criar uma plataforma concorrente. O repositório continua sendo a infraestrutura de dados, API e ferramentas; a Rota Universitária da Ribeira Connect permanece como consumidora principal.

## Escopo

A região é definida em `config/regions/vale-do-ribeira.json`, com 23 municípios do cadastro regional existente. Os códigos IBGE permanecem vazios até validação oficial.

Estados de escopo:

- `regional`: conteúdo de um município da região.
- `regional_online`: conteúdo online com público regional.
- `regional_institution`: conteúdo vinculado a uma instituição regional.
- `external_relevant`: conteúdo externo explicitamente relevante para a região.
- `out_of_scope`: conteúdo fora da região.
- `unknown`: escopo não determinado.

## Componentes

- `crawler/regional/`: região, municípios, instituições e classificação de escopo.
- `crawler/intelligence/`: taxonomia, deduplicação híbrida e agente regional.
- `crawler/collectors/social/instagram.py`: provedores mock, manual, Meta Business Discovery e conta autorizada. O provedor padrão é sintético; produção exige aplicativo Meta aprovado, token e permissões institucionais.
- `crawler/multimodal/`: OCR, visão e transcrição opcional. O OCR padrão é sintético; Tesseract fica disponível para configuração.
- `api/routers/regional.py`: endpoints regionais, feeds RSS, calendário ICS, perfis e publicações sociais.
- `mcp/server.py`: ferramentas regionais de leitura.

## Endpoints

Consulte `docs/api.md` para a lista completa. Os principais grupos são:

- Eventos: `/api/v1/eventos/proximos`, `/eventos/gratuitos`, `/eventos/comunidade`.
- Oportunidades: `/api/v1/oportunidades/abertas`, `/oportunidades/recentes`.
- Processos seletivos: `/api/v1/processos-seletivos/abertos`.
- Municípios e instituições: `/api/v1/municipios/{municipio}/eventos`, `/api/v1/instituicoes/{id}/eventos`.
- Calendário e feeds: `/api/v1/calendarios/regional.ics`, `/api/v1/feeds/eventos.xml`.
- Inteligência: `/api/v1/intelligence/overview`, `/coverage`, `/opportunities`, `/educational-trends`.
- Social: `/api/v1/social/profiles`, `/api/v1/social/posts`.

## Deduplicação

`crawler/intelligence/deduplication.py` compara `external_id`, URL, hash de conteúdo e título + data. A decisão é determinística e retorna o motivo e o identificador canônico.

## Privacidade e fontes

- Perfis e publicações sociais só devem ser coletados de contas autorizadas.
- O provedor padrão não acessa a rede.
- Dados pessoais são mascarados por `crawler/privacy.py`.
- Nenhuma instituição, curso ou URL fictícia é inserida na base.
- A cobertura real depende de adaptadores oficiais e validação das fontes.

## Limitações

- Códigos IBGE não validados oficialmente.
- Provedores reais de Instagram, OCR e transcrição não configurados.
- Validação final em PostgreSQL/pgvector real não executada.
- A expansão para outras regiões depende de novos arquivos de configuração e adaptadores.