# Agente Escolar — Vale do Ribeira

Agente especializado que lê os Instagrams oficiais das faculdades do
Vale do Ribeira, classifica cada publicação (vestibular, ENEM, SISU,
ProUni, FIES, edital, bolsa, curso, evento, palestra, feira, extensão,
pesquisa, notícia, calendário) e transforma o que é relevante em
evento/prazo da agenda — com revisão humana quando a confiança não é
alta.

## Perfis monitorados

Perfis validados em 2026-12-04, todos públicos, do tipo business, em
Registro/SP. A lista vive em `crawler/regional/social_profiles.py` e
nenhum perfil novo entra sem validação do `@`.

| Perfil | Instituição | Seguidores (2026-12-04) |
|---|---|---|
| [@unespregistro](https://www.instagram.com/unespregistro/) | UNESP Campus Registro | 2.304 |
| [@fatecregistro](https://www.instagram.com/fatecregistro/) | Fatec Registro | 2.910 |
| [@rgtifsp](https://www.instagram.com/rgtifsp/) | IFSP Campus Registro | 3.896 |

A expansão para os outros 20 municípios do Vale do Ribeira é feita
perfil a perfil, validando o `@` antes de cadastrar.

## Como funciona

1. **Coleta** — `crawler/collectors/social/instagram.py` lê a mídia
   dos perfis via Instagram Graph API (Business Discovery), com
   checkpoint incremental: só posts novos desde a última rodada.
   Sem token, o provedor real fica indisponível e o coletor usa o
   provedor sintético (`mock`), que não acessa a rede.
2. **Classificação** — `crawler/intelligence/agente_escolar.py`
   classifica a legenda com regras determinísticas (sem IA externa),
   extrai prazos e datas em português (ex.: "inscrições até 14 de
   janeiro de 2027", "inscrições até 04/12"), vagas, link oficial e
   gratuidade. Reusa a taxonomia, a deduplicação híbrida e o escopo
   regional que já existem no projeto.
3. **Deduplicação** — por `external_id` do post, permalink e
   título/data, inclusive dentro da mesma rodada (repost/collab só
   entra uma vez).
4. **Publicação** — o resultado vira um `Evento` comum, visível nos
   endpoints que já existem: `GET /api/v1/eventos`,
   `GET /api/v1/eventos/proximos`, `GET /api/v1/social/profiles`,
   `GET /api/v1/social/posts`, `GET /api/v1/feeds/eventos.xml` e
   `GET /api/v1/calendarios/regional.ics`. Nada de API paralela.
5. **Revisão humana** — confiança alta vira `publicado` direto.
   Qualquer outra confiança (data sem ano, tipo sem data, legenda
   vazia) vira `situacao_publicacao="oculto"` e
   `confianca="previsao"`, com um registro na tabela `revisoes` e o
   motivo em `evidencia`. A revisão usa o fluxo que já existe
   (`crawler/services/review.py` e `POST /api/v1/admin/eventos/{id}/confirmar`).

## Confiança

| Confiança | Quando | Destino |
|---|---|---|
| alta | tipo específico + prazo com ano + link oficial | publicado |
| média | data sem ano (ano assumido pela data do post), ou sem link oficial | oculto, vai para revisão |
| baixa | legenda vazia, tipo não identificado, ou tipo com prazo sem nenhuma data | oculto, vai para revisão |

## Rodar

Dry-run (não grava no banco, usa o provedor sintético sem token):

```bash
python scripts/agente_escolar.py --dry-run
```

Persistir no banco (precisa de `DATABASE_URL` e das tabelas migradas):

```bash
export DATABASE_URL=postgresql+psycopg://rota:rota@localhost:5432/rota
python scripts/agente_escolar.py --persist
```

A saída é JSON com provedor, perfis, itens novos e, para cada item,
título, tipo, prazo, vagas, link oficial, confiança e se precisa de
revisão. Sem token na saída, nunca.

## Configuração (provedor real)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `INSTAGRAM_ACCESS_TOKEN` | Sim, para o provedor real | Token de longa duração da conta profissional autorizada. Nunca versionar. |
| `INSTAGRAM_BUSINESS_ACCOUNT_ID` | Sim, para o provedor real | ID da conta business do Instagram no app Meta. |

Pré-requisitos da Meta: aplicativo aprovado, conta profissional
autorizada e permissão `instagram_business_discovery` para ler os
perfis das instituições. Sem isso, o provedor real fica indisponível
e o projeto continua funcionando no modo demo.

## Limites honestos

- Só perfis públicos de instituições, via Graph API oficial. Nada
  de scraping que burle o Instagram, nada de perfil privado ou DM.
- Data que só existe na arte da imagem (cartaz) não é legível pela
  legenda: o item cai de confiança e vai para revisão.
- A Graph API limita consultas; por isso a coleta é incremental, com
  no máximo 10 posts por perfil por rodada por padrão (`--limit`).
- Posts em colaboração com outros perfis aparecem na coleta e são
  deduplicados pelo `external_id`, mas a autoria continua sendo a do
  perfil monitorado.

## Operação automática (Pipa)

Fora do repositório, a Pipa roda a mesma coleta de segunda a sexta,
às 08:00 (America/Sao_Paulo), usando a conta profissional conectada
(@hubtalentvaledoribeira) para ler os 3 perfis, e entrega o resumo no
chat. Quando o token Meta estiver configurado, o provedor real deste
repositório assume a coleta sozinho.

## Testes

```bash
pytest tests/test_agente_escolar.py -q
```

Os casos usam legendas reais validadas em 2026-12-04: Vestibular
Unesp-Enem 2027 (726 vagas, até 14/01/2027), processo seletivo do
IFSP (até 04/12) e o 10º Encontro de Extensão da UNESP (04/11).
