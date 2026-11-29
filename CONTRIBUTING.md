# Contribuindo com o Agenda Vale do Ribeira

Obrigada por contribuir. Este documento reúne os padrões de commits, estilo de Python, estrutura de testes, como adicionar fixturas, como revisar uma fonte, como validar a migração, como executar e revisar um webhook, como fazer revisão de merge e como testar um PR.

## Padrões de commits

Use mensagens curtas e descritivas no imperativo, em português:

- `feat:` nova funcionalidade
- `fix:` correção de bug
- `docs:` alteração de documentação
- `test:` adição/ajuste de testes
- `refactor:` refatoração sem mudança de comportamento
- `chore:` tarefas de manutenção

Exemplos:

```
feat: adiciona filtro de status e confiança no painel
fix: corrige intervalo de datas que cruzam o ano em dates.py
test: adiciona testes de exportação JSON/CSV/ICS
docs: atualiza README com arquitetura e comandos
```

Não commitize dados reais, secrets ou `agenda.db` com dados de produção sem necessidade.

## Estilo de Python

- Python 3.12+ (compatível com 3.10+ onde possível).
- Sem dependências desnecessárias: os testes usam apenas a stdlib (`unittest`).
- Siga o estilo dos arquivos existentes: imports no topo, docstrings em funções públicas, nomes em português/inglês consistentes com o módulo.
- Não adicione comentários óbvios; o código deve ser autodescritivo.
- Formate com 4 espaços, limite razoável de linha (~100 cols).
- Trate exceções de rede sem vazar secrets (tokens/URLs com credenciais nunca aparecem em logs ou mensagens de erro).

## Estrutura de testes

```
tests/
  test_dates.py          # extração de datas
  test_reliability.py    # status, validação, identidade, auditoria, migração
  test_database.py       # conexão, salvamento, alteração de data, histórico
  test_export.py         # JSON, CSV, ICS, campos antigos, IDs estáveis
  test_monitor.py        # execuções, estado por fonte, fontes.json/txt
  test_sources.py        # HTTP, robots.txt, User-Agent, timeout
  test_config.py         # validação e expansão de fontes.json
  test_review.py         # revisão CLI (confirmar, alterar, cancelar, ocultar)
  test_webhook.py        # payload v1, retry, compatibilidade formato antigo
  fixtures/              # dados de teste (HTML, PDF, JSON simulados)
```

- Use `unittest` da stdlib (não adicione pytest).
- Nenhum teste usa um banco real (`agenda.db`); use `:memory:` ou copiões temporários.
- Cada fase de desenvolvimento deve ser acompanhada por testes que cubram a funcionalidade.
- Corrija testes e bugs que falhem; não ignore falhas.

## Como adicionar fixtures

Coloque arquivos de amostra em `tests/fixtures/`:
- `fixtures/exemplo.html` — HTML de uma fonte para testar extração.
- `fixtures/exemplo.pdf` — PDF com/sem texto para testar `blocos_pdf`.
- `fixtures/exemplo.xml` — RSS/Google News para testar `itens_rss`.

Não coloque dados reais ou secrets nas fixtures.

## Como revisar uma fonte

1. Adicione/edite a fonte em `fontes.json` seguindo as regras de `config.validar_config`.
2. Rode `python crawler.py --check` e confirme que a fonte retorna `[OK]`.
3. Verifique `docs/fontes.json` para o status da fonte (`OK`, `SEM NOVIDADES`, `TIMEOUT`, `SSL`, `BLOQUEADO POR ROBOTS`, `HTML NÃO RECONHECIDO`, `PDF SEM TEXTO`, `ERRO`).
4. Se houver falha, ajuste `url`, `follow_pattern`, `exigir`, `max_follow` ou `intervalo_coleta_horas`.
5. Fontes opcionais (`opcional: true`) que não existem não devem quebrar a execução.

## Como validar a migração

A migração roda automaticamente em `conectar()` via `reliability.migrate()`:

1. Faça uma cópia de segurança: `cp agenda.db agenda.db.bak`.
2. Rode `python crawler.py --check` (ou qualquer comando que conecte ao banco).
3. Confirme que a tabela `historico` existe e que as colunas de confiabilidade foram adicionadas (`status`, `confianca`, `fonte_url`, `fonte_titulo`, `primeira_verificacao`, `ultima_verificacao`, `data_alterada_em`, `observacao`, `ativo`, `identidade`, `revisado_em`, `trecho`, `ano`).
4. Confirme que eventos e documentos existentes foram preservados (contagem igual à de antes).
5. Nunca use `--reset` em dados reais.

## Como executar e revisar um webhook

O webhook é acionado automaticamente ao final da exportação (`crawler/export.py`), lendo `WEBHOOK_URL` e `WEBHOOK_TOKEN` do ambiente. Nunca altere essas variáveis no código.

Formato antigo (padrão, `WEBHOOK_STRUCTURED=0`): POST direto com a lista JSON de eventos (compatível com integrações existentes).

Formato estruturado (`WEBHOOK_STRUCTURED=1`): payload versionado v1:

```json
{
  "version": 1,
  "evento": "snapshot",
  "gerado_em": "2027-04-10T10:00:00+00:00",
  "items": [ ... ]
}
```

Operações suportadas: `snapshot`, `created`, `updated`, `cancelled`, `removed`. Para alterações, use `payload_alterado(antes, depois, autor)` com `antes` e `depois`.

Para testar localmente sem expor secrets:

```bash
WEBHOOK_URL=http://127.0.0.1:9000/hook WEBHOOK_TOKEN=teste python crawler.py
```

Use um servidor de teste local (ex.: `httpbin` ou um script simples) para inspecionar o payload. Confirme:
- O header `Authorization: Bearer <token>` está presente.
- O token não aparece no corpo nem nos logs.
- Há timeout (padrão 20s) e retry limitado (3 tentativas totais).
- Em falha, o crawler continua sem interromper a execução.

## Como fazer revisão de merge

Antes de aprovar um PR, verifique:

1. Testes passam: `python -m unittest discover -s tests`.
2. Nenhum teste novo ignora falhas ou usa banco real.
3. `fontes.json` continua válido: `python -c "from crawler.config import validar_config; import json; validar_config(json.load(open('fontes.json')))"`.
4. Migração preserva dados: rode em cópia do `agenda.db` e confira contagem de eventos/documentos.
5. O comando `python crawler.py --help` ainda funciona (compatibilidade da CLI).
6. Nenhum segredo foi adicionado ao código ou a arquivos rastreados.
7. README.md e CONTRIBUTING.md foram atualizados quando o comportamento mudou.

## Como testar um PR

1. Faça checkout do branch do PR.
2. Crie o ambiente: `python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt`.
3. Rode os testes: `python -m unittest discover -s tests`.
4. Valide a migração em cópia do banco.
5. Rode `python crawler.py --check` e confira que não há regressão nas fontes.
6. Se o PR alterar o painel, gere `docs/agenda/index.html` e abra localmente para verificar filtros, destaques e modo escuro.
7. Se o PR alterar exports, confirme que campos antigos não desapareceram e que IDs são estáveis entre exportações repetidas.

## Segurança

- Não comite tokens, senhas ou chaves de API.
- URLs com credenciais embutidas não são suportadas e não aparecem em logs.
- O crawler não executa JavaScript e não interpreta HTML externo como código.
- `robots.txt` é respeitado: indisponibilidade não autoriza bypass; 401/403 bloqueiam; `ignorar_robots` exige `justificativa_robots`.

## Qualidade e transparência

- Mudanças em `crawler/quality/` exigem testes determinísticos.
- Novos estados devem ser documentados em `DATA_QUALITY.md`.
- Evidência não pode ser inferida apenas por URL ou título.
- Snapshots não devem ser gerados artificialmente para simular histórico.
- Mocks devem ser identificados como sintéticos.
- Consulte `DATA_LICENSE.md` e `DATA_SOURCES.md` antes de adicionar fontes ou redistribuir dados.
