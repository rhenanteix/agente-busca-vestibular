# Agenda Universitária - Vale do Ribeira

Coleta datas de **vestibulares, inscrições, isenção de taxa, matrículas, editais e eventos acadêmicos**
das instituições do Vale do Ribeira (IFSP Registro, Unesp Registro, UNIVR/Unisepe, prefeituras e notícias dos 23 municípios)
e dos programas **nacionais** (ENEM, Encceja, Sisu, ProUni, Fies). Vestibulares de fora da região (Fuvest, Unicamp, Etec...)
ficam desativados em `fontes.json` (`"ativo": false`).

## Arquitetura

O crawler está organizado em módulos sob `crawler/`:

- `crawler.py` — ponto de entrada compatível (`python crawler.py [opções]`).
- `crawler/cli.py` — fluxo principal: lê `fontes.json`, expande fontes, processa cada fonte, salva no banco, exporta e notifica.
- `crawler/config.py` — expansão de fontes (modelo_url, Google News por município/gerais) e validação de `fontes.json`.
- `crawler/database.py` — conexão SQLite (`agenda.db`), salvamento de eventos/documentos, detecção de alteração de data, histórico.
- `crawler/dates.py` — extração de datas de texto (formatos textuais, numéricos, intervalos, meses abreviados, cruzam ano).
- `crawler/extraction.py` — extração de blocos HTML/PDF/RSS, classificação de tipos, follow de links, processamento de fonte.
- `crawler/export.py` — geração de `eventos.json/csv`, `agenda_rota_universitaria.json/csv`, `eventos.ics`, `documentos.csv`, painel e webhook.
- `crawler/monitor.py` — persistência de execuções (início/fim/duração/status), estado por fonte, `fontes.json`/`fontes.txt`.
- `crawler/reliability.py` — status de confiabilidade, validação de eventos, identidade, auditoria (`historico`), migração SQLite.
- `crawler/review.py` — revisão manual via CLI (confirmar, alterar, cancelar, ocultar, publicar, listar, histórico).
- `crawler/review_ui.py` — interface HTML local opcional para revisão (`python -m crawler.review_ui`).
- `crawler/sources.py` — HTTP (User-Agent, timeout, retries), robots.txt, limite de PDF/HTML/links.
- `crawler/webhook.py` — payload estruturado versionado v1 + compatibilidade com formato antigo (lista).
- `crawler/common.py` — constantes compartilhadas (UA, DELAY, limites, MESES, normalização de texto).

### Diagrama textual do fluxo de coleta

```
fontes.json  ──►  config.expandir()  ──►  lista de fontes (ativas)
     │                                         │
     │                                         ▼
     │                         cli.main() itera cada fonte
     │                                         │
     │                                         ▼
     │                    monitor.due() (respeita intervalo_coleta_horas)
     │                                         │
     │                                         ▼
     │                    sources.pode_acessar() (robots.txt)
     │                                         │
     │                                         ▼
     │                    sources.baixar() (HTTP, UA, timeout, retries)
     │                                         │
     │                                         ▼
     │                    extraction.processar_fonte() (HTML/PDF/RSS → blocos → datas)
     │                                         │
     │                                         ▼
     │                    database.salvar() (insert/alterado, valida reliability)
     │                                         │
     │                                         ▼
     │                    monitor.source() (registra resultado por fonte)
     │                                         │
     │                                         ▼
     │                    export.exportar() (JSON, CSV, ICS, agenda, painel)
     │                                         │
     │                                         ▼
     │                    monitor.finish() (fim da execução, gera fontes.json/txt)
     │                                         │
     │                                         ▼
     │                    notify.notificar() (novos.txt, Telegram opcional)
     │                                         │
     │                                         ▼
     │                    export → webhook (payload v1 ou lista antiga)
```

## Comandos de execução

```bash
cd agente-busca-vestibular
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Validar URLs das fontes (modo check, não grava no banco)
python crawler.py --check

# Coleta rápida (sem notícias do Google News)
python crawler.py --sem-noticias

# Coleta completa (inclui Google News, ~10 min)
python crawler.py

# Coletar apenas uma fonte (ex.: IFSP)
python crawler.py --only IFSP

# Revisar eventos pendentes (CLI)
python -m crawler.review listar --db agenda.db
python -m crawler.review historico <id> --db agenda.db
python -m crawler.review confirmar <id> --observacao "edital oficial" --db agenda.db
python -m crawler.review alterar <id> --inicio 2027-06-01 --fim 2027-06-08 --observacao "mudança por edital" --db agenda.db
python -m crawler.review cancelar <id> --observacao "edital revogado" --db agenda.db
python -m crawler.review ocultar <id> --observacao "não publicar" --db agenda.db

# Interface HTML local opcional para revisão
python -m crawler.review_ui --db agenda.db --port 8080
# Abrir http://127.0.0.1:8080
```

Depois da primeira vez, basta `source venv/bin/activate` e `python crawler.py`. Abra `docs/index.html` para ver o painel.

**Atenção:** não use `--reset` em dados reais. Ele apaga `agenda.db` (eventos, documentos e histórico). Nunca apague `agenda.db` manualmente.

## Comandos de teste

```bash
# Executar todos os testes (stdlib unittest, sem dependências extras)
python -m unittest discover -s tests

# Executar um arquivo de teste específico
python -m unittest tests.test_dates
python -m unittest tests.test_reliability
python -m unittest tests.test_database
python -m unittest tests.test_export
python -m unittest tests.test_monitor
python -m unittest tests.test_sources
python -m unittest tests.test_config
python -m unittest tests.test_review
python -m unittest tests.test_webhook
```

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `WEBHOOK_URL` | — | URL para envio do webhook (opcional). Não altere no código. |
| `WEBHOOK_TOKEN` | — | Token de autenticação do webhook (opcional, enviado como `Bearer`). Não altere no código. |
| `WEBHOOK_STRUCTURED` | `0` | Se `1`, envia payload estruturado versionado v1; se `0`, envia lista antiga (compatibilidade). |
| `DELAY` | `1.0` | Delay (segundos) entre requisições a fontes. |
| `CONTATO` | `uso educacional` | Contato informado no User-Agent do bot. |

## Status de confiabilidade

| Status | Significado |
|--------|-------------|
| `conferido` | Data verificada em fonte oficial (revisão humana confirmou). |
| `previsao` | Estimativa baseada em texto, sem edital ainda. |
| `automatico` | Lido automaticamente do site; confira no edital antes de publicar. |
| `desatualizado` | Data ultrapassada / não mais válida. |
| `cancelado` | Evento cancelado (revisão humana ou coleta). Não é reativado automaticamente. |
| `alterado` | Data mudou em relação à versão anterior (antes/depois no histórico). |

## Formato dos exports

`eventos.json` e `eventos.csv` contêm todos os campos, antigos e novos, sem perder dados:

`id, escopo, instituicao, tipo, titulo, inicio, fim, url, verificado, obs, cidade, status, confianca, fonte_url, fonte_titulo, trecho, primeira_verificacao, ultima_verificacao, data_alterada_em, observacao, revisado_em, ativo, cancelado, atualizado_em, primeira_vez, ultima_vez, ano`

`agenda_rota_universitaria.json/csv` (para `ribeiraconnect.com.br/rota-universitaria/agenda`):

`id, titulo, descricao, categoria, data_inicio, data_fim, instituicao, cidade, abrangencia, link, status, atualizado_em, confianca, fonte_url, fonte_titulo, trecho, primeira_verificacao, ultima_verificacao, data_alterada_em, observacao, revisado_em, ativo, cancelado`

Campos antigos nunca desaparecem. O `id` é gerado uma vez no banco e preservado entre exportações repetidas (não é regenerado). Esquema detalhado em `docs/events.schema.json`.

## Como adicionar uma fonte

Edite `fontes.json` na seção `"fontes"`. Exemplo:

```json
{
  "nome": "Nova Instituição",
  "escopo": "regional",
  "categoria": "educacao",
  "cidade": "Registro",
  "url": "https://exemplo.com/",
  "max_follow": 12,
  "ativo": true
}
```

Regras de validação (aplicadas por `config.validar_config`):
- `nome`, `escopo` (nacional|regional|estadual) e `categoria` (educacao|faculdade|local) são obrigatórios.
- `url` deve ser http(s) válida; `exigir_https: true` força HTTPS.
- URLs não podem se duplicar.
- `modelo_url` requer `{ano}`, `{sem}`, `{cod}` e `codigos`.
- `follow_pattern` e `exigir` devem ser regex válidos.
- `delay`, `intervalo_coleta_horas`, `max_follow` devem ser numéricos >= 0.
- `confianca_padrao` só pode ser `automatico` ou `previsao` (coleta automática não confirma).
- `ignorar_robots` exige `justificativa_robots`.
- `fonte_id` é gerado automaticamente se não informado (não deve duplicar).

Fontes desativadas (`"ativo": false`) são ignoradas na coleta.

## Como testar uma fonte

```bash
# Modo check (valida URLs e robots, não grava)
python crawler.py --check

# Somente uma fonte
python crawler.py --only "Nome da Fonte"

# Verificar saúde das fontes após a execução
cat docs/fontes.json   # status, falhas_consecutivas, ultimo_sucesso, ultima_falha, erro
cat docs/fontes.txt    # resumo por linha
```

## Como revisar um evento

Use `python -m crawler.review` ou a interface local `python -m crawler.review_ui`.

Regras:
- Exija evidência oficial (`--observacao`) ao confirmar ou cancelar.
- A revisão nunca altera o `id` do evento.
- Toda ação grava no `historico` (antes, depois, ação, autor, timestamp).
- Datas devem ser ISO `YYYY-MM-DD` e fim ≥ início.
- Fonte deve ser HTTPS.

## Como interpretar a saúde das fontes

Após cada execução, `docs/fontes.json` lista cada fonte com:
- `status`: OK, SEM NOVIDADES, TIMEOUT, SSL, BLOQUEADO POR ROBOTS, HTML NÃO RECONHECIDO, PDF SEM TEXTO, ERRO.
- `falhas_consecutivas`: número de falhas seguidas.
- `ultimo_sucesso`, `ultima_falha`, `ultima_falha`: timestamps.
- `erro`: resumo do erro (sem segredos).
- `falha_maxima`: limite após o qual o GitHub Actions emite `::warning::`.

Uma fonte com `falhas_consecutivas >= falha_maxima` gera aviso no workflow, mas não falha a execução (fontes opcionais ausentes não quebram o pipeline).

## Como fazer backup

```bash
cp agenda.db agenda.db.bak.$(date +%Y%m%d)
cp -r docs docs.bak.$(date +%Y%m%d)
```

O banco `agenda.db` contém todos os eventos, documentos e histórico. Os arquivos em `docs/` são gerados a cada execução (podem ser recriados rodando o crawler).

## Como restaurar

```bash
cp agenda.db.bak.<data> agenda.db
python crawler.py   # regenera docs/ a partir do banco restaurado
```

Não use `--reset` para restaurar; ele apaga o banco.

## Limites conhecidos

- O crawler não foi testado em todos os sites reais; rode `--check` e ajuste URLs que derem erro em `fontes.json`.
- Datas lidas de texto podem errar contexto: confirme `automatico` no edital oficial.
- Sites só com imagem/JavaScript pesado não são lidos (não há execução de JavaScript).
- Notícias do Google News dependem do feed RSS disponível.
- O intervalo entre coleta de uma mesma fonte é controlado por `intervalo_coleta_horas` em `fontes.json`.

## Automatizar no GitHub Actions

`.github/workflows/crawler.yml` roda todo dia às 06h:
1. `testes` — executa a suíte de testes (`python -m unittest discover -s tests`).
2. `check` — valida as fontes (`python crawler.py --check`).
3. `atualizar-e-publicar` — coleta, valida JSON/CSV, gera artefatos, publica GitHub Pages, avisa apenas em falha repetida de fonte.

Secrets opcionais: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `WEBHOOK_URL`, `WEBHOOK_TOKEN`. O Telegram só é enviado quando há novidades; não falha por fonte opcional ausente.

## Como interpretar o resultado do `--check`

`python crawler.py --check` imprime `[OK]` / `[ERR]` / `[--]` para cada fonte sem gravar no banco:
- `[OK]`: fonte acessível e processada.
- `[ERR]`: falha ao acessar/processar (ver URL em `fontes.json`).
- `[--]`: fonte opcional ausente (normal).

Ajuste as URLs que derem `[ERR]` em `fontes.json` e rode novamente.

## Saídas em `docs/`

- `index.html` — painel com filtros (status, confiança, instituição, cidade), destaques, modo escuro.
- `eventos.json` / `eventos.csv` — todos os eventos com campos de confiabilidade.
- `agenda_rota_universitaria.json` / `.csv` — formato para a agenda externa.
- `eventos.ics` — calendário para importar.
- `documentos.json` / `documentos.csv` — editais/PDFs/notícias.
- `prazos_proximos.txt` — prazos fechando em breve.
- `novos.txt` — resumo de novidades da última execução.
- `fontes.json` / `fontes.txt` — saúde das fontes (monitoramento).
