# Implementação - Crawler Instituições de Registro/SP

## Visão Geral
Este documento registra a descoberta técnica dos quatro sites prioritários para implementação de crawler dedicado às instituições de ensino superior de Registro/SP, permitindo que o aluno descubra em um único painel: cursos/modalidades, vestibulares, inscrições/prazos, isenções, matrículas, editais, provas/resultados, palestras, oficinas, semanas acadêmicas, eventos, bolsas, calendários acadêmicos, notícias relevantes e informações institucionais.

---

## 1. UNESP Campus Registro
**URL Base:** https://www.registro.unesp.br/
**Robots.txt:** Permitido (`Allow: /`) com bloqueio apenas para `/prad_sp/fale-conosco/` e `/Home/`
**Sitemap:** Redireciona para `https://www.registro.unesp.br/#!/sitemap.xml` (hash-based)

### Descoberta Técnica
- **Tecnologia:** Site legado UNESP usando **XAJAX** (AJAX com hash fragments `#!/`)
- **Arquitetura:** Single-page application com carregamento dinâmico via XAJAX
- **Endpoints XAJAX identificados:**
  - `xajax_exibeTopo()` - carrega topo
  - `xajax_exibeMeio()` - carrega conteúdo principal
  - `xajax_exibeMenu()` - carrega menu
  - `xajax_exibeCorpo()` - carrega corpo da página
  - `xajax_exibePaginaUrl()` - carrega página por URL
  - `xajax_carregaArquivo()` - carrega arquivos
- **JavaScript:** jQuery 1.x, Foundation, Slick Carousel, XAJAX 0.5 Beta 2
- **Conteúdo estático no HTML inicial:** Apenas estrutura base (header, footer, scripts) - **conteúdo real vem via XAJAX**

### Caminhos Oficiais Encontrados (via hash fragments)
- `#!/` - Home
- `#!/cursos` - Cursos oferecidos
- `#!/vestibular` - Vestibular/Processo seletivo
- `#!/noticias` - Notícias
- `#!/editais` - Editais
- `#!/calendario` - Calendário acadêmico
- `#!/eventos` - Eventos

### RSS/Atom/API
- **Não encontrado** sitemap XML tradicional
- **Não encontrado** RSS/Atom feed
- **Não encontrado** API REST pública
- **WP JSON API:** Não (site não é WordPress)

### Estrutura HTML Relevante
```html
<!-- Conteúdo carregado dinamicamente via XAJAX -->
<div id="pu-site-content">
  <!-- xajax_exibeCorpo() injeta aqui -->
</div>
```

### Riscos e Bloqueios
| Risco | Severidade | Mitigação |
|-------|------------|-----------|
| Site usa XAJAX (AJAX legacy) | **ALTO** | Requer simulação de chamadas XAJAX POST para endpoints `xajax_exibeCorpo`, `xajax_exibePaginaUrl` |
| Hash-based routing (`#!/`) | **ALTO** | Crawler não executa JS - precisa chamar endpoints XAJAX diretamente |
| Sem sitemap/RSS tradicional | MÉDIO | Mapear hash fragments conhecidos e chamar XAJAX |
| Possível CAPTCHA/reCAPTCHA | BAIXO | Verificar em chamadas XAJAX; User-Agent educacional |
| Conteúdo em iframes/lightbox | BAIXO | `xajax_paginaLightBox()` para modais |

### Necessidade de Navegador (Headless)
**SIM - OBRIGATÓRIO** para coleta completa. O site **não entrega HTML útil** via GET simples. O conteúdo real só existe após execução do XAJAX. Alternativa: engenharia reversa dos endpoints XAJAX (POST para `/biblioteca/xajax/xajax_js/xajax_core.js` ou endpoint do servidor).

### Estimativa de Conteúdo Disponível
- **Cursos:** ~5-8 cursos de graduação (Ciências Agrárias, Engenharias, etc.)
- **Vestibular:** Datas, editais, inscrições via VUNESP
- **Calendário:** Acadêmico anual
- **Notícias/Eventos:** Atualizações regulares
- **Editais:** Processos seletivos, concursos, auxílios

### Decisões Técnicas
1. **Fase 1:** Tentar engenharia reversa dos endpoints XAJAX (POST requests)
2. **Fase 2:** Se falhar, usar Playwright/Selenium headless apenas para UNESP
3. **Fonte alternativa:** VUNESP (já em `fontes.json`) para vestibular Unesp
4. **Cache:** Armazenar HTML renderizado para evitar re-execução

### Limites
- Respeitar `robots.txt` (apenas `/prad_sp/fale-conosco/` e `/Home/` bloqueados)
- Delay mínimo 2s entre requisições XAJAX
- Timeout 30s para chamadas AJAX

### Próximos Passos
1. Testar POST para endpoint XAJAX com parâmetros `xajax=exibeCorpo&xajaxargs[]=#!/cursos`
2. Mapear todos os hash fragments necessários
3. Implementar `campus_sources.py` com classe `UnespRegistroSource` herdando de base customizada
4. Criar fixture HTML de exemplo para testes

### Exemplo Sanitizado (estrutura esperada)
```json
{
  "instituicao": "UNESP Campus Registro",
  "cursos": [
    {"nome": "Engenharia Agronômica", "modalidade": "Presencial", "turno": "Integral", "grau": "Bacharelado"},
    {"nome": "Zootecnia", "modalidade": "Presencial", "turno": "Integral", "grau": "Bacharelado"}
  ],
  "vestibular": {"proxima_edicao": "2027/1", "inscricoes": "Agosto/Setembro 2026", "prova": "Novembro 2026"},
  "calendario_academico": "PDF em /calendario",
  "editais": ["Edital 123/2026 - Vestibular", "Edital 456/2026 - Transferência"]
}
```

---

## 2. Fatec Registro
**URL Base:** https://fatecregistro.cps.sp.gov.br/
**Robots.txt:** Permitido (`Allow: /`) - Sitemap aponta para `https://www.cps.sp.gov.br/wp-content/video/?sitemap.xml` (sitemap do portal CPS, não específico da Fatec)
**CMS:** WordPress 6.x + Tema CPS customizado + WP Rocket (cache/minify)

### Descoberta Técnica
- **Tecnologia:** WordPress com tema `tema-cps` e plugins (Getwid, Popup Builder, Simple Lightbox)
- **API REST WP:** **DISPONÍVEL** em `/wp-json/wp/v2/`
- **Conteúdo:** HTML estático completo entregue no GET (renderizado server-side)
- **Cache:** WP Rocket ativo (minify CSS/JS, lazy-load images)

### Caminhos Oficiais Encontrados
| Página | URL | Tipo | API WP |
|--------|-----|------|--------|
| Home | `/` | Page (id=25) | `/wp-json/wp/v2/pages/25` |
| Cursos | `/cursos/` | Page (id=4446) | `/wp-json/wp/v2/pages?search=cursos` |
| Vestibular | `/vestibular/` | Page (id=3465) | `/wp-json/wp/v2/pages/3465` |
| Eventos | `/eventos/` | Archive de posts | `/wp-json/wp/v2/posts?categories=6` |
| Notícias | `/` (posts na home) | Posts | `/wp-json/wp/v2/posts` |
| Calendário | `/calendario-academico/` | Page | `/wp-json/wp/v2/pages?search=calendario` |
| Editais/Processos | Links para `vestibularfatec.com.br` e `cps.sp.gov.br` | Externo | N/A |
| Cursos específicos | `/gestao-empresarial/`, `/desenvolvimento-de-software-multiplataforma/`, `/ead/` | Pages | API individual |

### RSS/Atom/API
- **WP REST API v2:** ✅ Totalmente funcional
  - Pages: `/wp-json/wp/v2/pages`
  - Posts: `/wp-json/wp/v2/posts`
  - Categories: `/wp-json/wp/v2/categories`
  - Media: `/wp-json/wp/v2/media`
- **RSS Feed:** Não encontrado diretamente (pode estar em `/feed/`)
- **Sitemap:** Via plugin (XML Sitemap & Google News) - aponta para portal CPS

### Estrutura HTML Relevante (WordPress Blocks)
```html
<!-- Cursos usam blocos: wp-block-columns, wp-block-image, wp-block-paragraph -->
<div class="wp-block-columns">
  <div class="wp-block-column">
    <h2 class="wp-block-heading">Gestão Empresarial</h2>
    <p class="wp-block-paragraph">Duração: 3 anos (6 semestres)</p>
    <p class="wp-block-paragraph">Vagas: 35 por vestibular</p>
  </div>
</div>

<!-- Eventos na home usam container #container-eventos-cps -->
<div id="container-eventos-cps">
  <a class="item-evento" href="/eventos/periodo-para-aplicacao-de-exame-de-rendimento-de-linguas-estrangeiras/">
    <span class="data-evento"><p class="dia-evento">16</p><p class="mes-evento">nov</p></span>
    <p class="titulo-evento"><span class="titulo-evento-nome">Período para aplicação...</span></p>
  </a>
</div>
```

### Riscos e Bloqueios
| Risco | Severidade | Mitigação |
|-------|------------|-----------|
| WP Rocket minifica/concatena CSS/JS | BAIXO | Usar API REST WP (JSON) - não precisa parsear HTML |
| Links de vestibular apontam para `vestibularfatec.com.br` (domínio externo) | MÉDIO | Coletar link original; não seguir domínio externo como fonte principal |
| Cache agressivo (WP Rocket) | BAIXO | API REST não cacheia da mesma forma; usar `Cache-Control: no-cache` |
| Muitos posts/eventos na home | BAIXO | Paginação via API REST (`?page=2&per_page=50`) |

### Necessidade de Navegador
**NÃO** - WordPress entrega HTML completo server-side. **API REST JSON é preferível** e mais limpa.

### Estimativa de Conteúdo Disponível
- **Cursos:** 3 cursos superiores (Gestão Empresarial, DSM, Gestão Empresarial EaD) + cursos técnicos (AMS)
- **Vestibular:** Página com links para vestibularfatec.com.br (provas, gabaritos, editais)
- **Eventos:** ~10-20 eventos/mês na agenda (ex: visitas técnicas, palestras, ParaElas, Google Capacita+)
- **Notícias:** Posts frequentes (categoria "noticias", "destaque", "eventos", "manchete")
- **Calendário:** Página dedicada `/calendario-academico/`
- **Bolsas/FIES/ProUni:** Páginas específicas (ex: `/bolsas-e-financiamento/fies/`)

### Decisões Técnicas
1. **Usar WP REST API v2** como fonte primária (JSON estruturado)
2. **Endpoints prioritários:**
   - `GET /wp-json/wp/v2/pages?search=vestibular` → Página vestibular
   - `GET /wp-json/wp/v2/pages?search=cursos` → Página cursos
   - `GET /wp-json/wp/v2/posts?categories=6,10,5,7&per_page=50` → Eventos/Notícias (cats: destaque=4, eventos=6, fatec=10, manchete=5, noticias=7)
   - `GET /wp-json/wp/v2/pages?search=calendario` → Calendário acadêmico
   - `GET /wp-json/wp/v2/pages?search=fies` → FIES/bolsas
3. **Extrair datas do conteúdo renderizado** (`content.rendered`) via regex existente
4. **Não seguir links externos** (vestibularfatec.com.br, cps.sp.gov.br) como fonte principal - apenas registrar URL

### Limites
- Respeitar `robots.txt` (Allow: /)
- Rate limit: 1 req/s (WP REST API padrão)
- Timeout 25s
- User-Agent educacional

### Próximos Passos
1. Implementar `FatecRegistroSource` em `campus_sources.py` usando `requests` + WP REST API
2. Mapear category IDs para filtrar posts relevantes
3. Criar parser para `content.rendered` (HTML dos blocos Gutenberg)
4. Testes com fixture JSON da API

### Exemplo Sanitizado (API Response)
```json
{
  "instituicao": "Fatec Registro",
  "cursos": [
    {"id": 3677, "titulo": "Gestão Empresarial", "link": "https://fatecregistro.cps.sp.gov.br/gestao-empresarial/", "duracao": "3 anos (6 semestres)", "vagas": "35 por vestibular", "modalidade": "Presencial"},
    {"id": 2847, "titulo": "Desenvolvimento de Software Multiplataforma", "link": "https://fatecregistro.cps.sp.gov.br/desenvolvimento-de-software-multiplataforma/", "duracao": "3 anos (6 semestres)", "vagas": "35 por vestibular", "modalidade": "Presencial"},
    {"id": 3522, "titulo": "Gestão Empresarial EaD", "link": "https://fatecregistro.cps.sp.gov.br/ead/", "duracao": "3 anos (6 semestres)", "vagas": "40 por vestibular", "modalidade": "EaD"}
  ],
  "vestibular": {"page_id": 3465, "link": "https://fatecregistro.cps.sp.gov.br/vestibular/", "portal_oficial": "https://www.vestibularfatec.com.br/"},
  "eventos_recentes": [
    {"id": 8904, "titulo": "ParaElas 2026", "data": "2026-11-06", "link": "https://fatecregistro.cps.sp.gov.br/para-elas-edicao-2026/", "categorias": ["eventos", "destaque"]},
    {"id": 8816, "titulo": "Visita técnica Scala Data Centers", "data": "2026-11-05", "link": "https://fatecregistro.cps.sp.gov.br/alunos-da-fatec-registro-realizam-visita-tecnica-a-scala-data-centers/", "categorias": ["eventos", "manchete"]}
  ]
}
```

---

## 3. UNIVR (Centro Universitário do Vale do Ribeira)
**URL Base:** https://portal.unisepe.com.br/univr/?vestibular=true&filial=0003
**Robots.txt:** Bloqueia `/wp-admin/` (exceto `admin-ajax.php`), Sitemap em `https://portal.unisepe.com.br/sitemap.xml`
**CMS:** WordPress 6.x + Tema `unisepe` customizado

### Descoberta Técnica
- **Tecnologia:** WordPress multissite (subdiretório `/univr/`) com tema customizado
- **API REST WP:** **DISPONÍVEL** em `/univr/wp-json/wp/v2/`
- **Conteúdo:** HTML estático completo (server-side rendered)
- **Subdomínios permitidos:** `portal.unisepe.com.br`, `unisepe.com.br` (configurado em `fontes.json` como `dominios_extras`)

### Caminhos Oficiais Encontrados
| Página | URL | Tipo | API WP |
|--------|-----|------|--------|
| Home (vestibular) | `/univr/?vestibular=true&filial=0003` | Page com query vars | `/univr/wp-json/wp/v2/pages?search=vestibular` |
| Calendários | `/univr/calendario/` | Page (id=1147) | `/univr/wp-json/wp/v2/pages/1147` |
| Eventos (CPEX) | `http://portal.unisepe.com.br/unisepe/fvr/cpex/` | **Domínio externo/subdiretório diferente** | N/A |
| Editais/Manuais | `/univr/manuais-editais-regulamentos-e-portarias/` | Page (id=788) | `/univr/wp-json/wp/v2/pages/788` |
| Mensalidades | Link externo para `/univr/manuais-editais-regulamentos-e-portarias/editais/` | Page filha | API |
| Revistas Eletrônicas | `/univr/revistas-eletronicas/` | Page (id=4697) | API |
| Ouvidoria | `/univr/ouvidoria/` | Page (id=1559) | API |
| Notícias CPA | `/univr/cpa/noticias/` | Page (id=768) | `/univr/wp-json/wp/v2/pages/768` |
| FIES/Bolsas | `/univr/bolsas-e-financiamento/fies/` | Page (id=664) | `/univr/wp-json/wp/v2/pages/664` |
| Estágios | `/univr/iesep/estagio/` | Page (id=5084) | `/univr/wp-json/wp/v2/pages/5084` |

### RSS/Atom/API
- **WP REST API v2:** ✅ Funcional em `/univr/wp-json/wp/v2/`
- **Sitemap:** Index com posts por ano (`sitemap-posttype-post.2026.xml`, `sitemap-posttype-page.xml`)
- **RSS Feed:** Não verificado diretamente (provavelmente `/univr/feed/`)

### Estrutura HTML Relevante
```html
<!-- Calendário: lista de links para PDFs -->
<ul>
  <li><a href="/univr/wp-content/uploads/sites/10004/2026/11/2026-2-CALENDARIO_ACADEMICO_UNIVR-2026-1.pdf" target="_blank">2026</a></li>
</ul>

<!-- Editais: lista de links PDF com títulos -->
<ul>
  <li><a href="/univr/wp-content/uploads/sites/10004/2022/09/EDITAL-Nº-79-18-DE-JULHO-DE-2022.pdf" target="_blank">EDITAL Nº 79</a></li>
</ul>

<!-- FIES: conteúdo rico com editais, cronogramas, tutoriais -->
<div class="entry-content">
  <h4>Editais:</h4>
  <ul>
    <li><a href=".../EDITAL-Nº-79-18-DE-JULHO-DE-2022.pdf">EDITAL Nº 79</a></li>
  </ul>
</div>
```

### Riscos e Bloqueios
| Risco | Severidade | Mitigação |
|-------|------------|-----------|
| Multisite WP - paths sob `/univr/` | BAIXO | Usar base URL `/univr/wp-json/wp/v2/` |
| Link "Eventos" aponta para `portal.unisepe.com.br/unisepe/fvr/cpex/` (path diferente) | MÉDIO | Registrar como link externo; não seguir como fonte principal UNIVR |
| Query var `?vestibular=true&filial=0003` na home | BAIXO | API REST não usa query vars; buscar page por título/slug |
| PDFs de editais/calendários em `/wp-content/uploads/` | BAIXO | Baixar e extrair texto via `pypdf` (já suportado no crawler) |
| Google Tag Manager / Facebook Pixel | BAIXO | Não afeta coleta via API REST |

### Necessidade de Navegador
**NÃO** - WordPress + API REST funcional.

### Estimativa de Conteúdo Disponível
- **Cursos:** Graduação (Pedagogia com habilitações) - info na home/description
- **Vestibular:** Página dedicada com parâmetros de filial
- **Calendários:** PDFs anuais (2026-1, 2026-2, etc.)
- **Editais/Manuais:** Página com dezenas de PDFs organizados
- **FIES/Bolsas:** Página completa com editais, cronogramas, cartilhas, tutoriais
- **Estágios:** Página com modalidades, requisitos, documentos, contatos
- **Notícias/CPA:** Cronogramas de reuniões, calendários de coleta AVIN
- **Revistas Eletrônicas:** Página dedicada

### Decisões Técnicas
1. **Usar WP REST API v2** em `/univr/wp-json/wp/v2/`
2. **Endpoints prioritários:**
   - `GET /univr/wp-json/wp/v2/pages/1147` → Calendários (PDFs)
   - `GET /univr/wp-json/wp/v2/pages/788` → Editais/Manuais (PDFs)
   - `GET /univr/wp-json/wp/v2/pages/664` → FIES/Bolsas (PDFs + conteúdo)
   - `GET /univr/wp-json/wp/v2/pages/5084` → Estágios
   - `GET /univr/wp-json/wp/v2/pages?search=vestibular` → Vestibular
   - `GET /univr/wp-json/wp/v2/posts?per_page=50` → Notícias (se houver posts)
3. **Processar PDFs** via `pypdf` (já implementado em `extraction.py`)
4. **Ignorar link externo CPEX** (`unisepe/fvr/cpex/`) - registrar apenas como link

### Limites
- Respeitar `robots.txt` (Disallow: `/wp-admin/`)
- Rate limit: 1 req/s
- Timeout 25s
- `dominios_extras`: `["portal.unisepe.com.br", "unisepe.com.br"]` (já em `fontes.json`)

### Próximos Passos
1. Implementar `UnivrSource` em `campus_sources.py` usando WP REST API
2. Mapear page IDs conhecidos (1147, 788, 664, 5084, etc.)
3. Criar parser para extrair links de PDFs do `content.rendered`
4. Testar download e extração de PDFs de editais/calendários

### Exemplo Sanitizado (API Response)
```json
{
  "instituicao": "UNIVR",
  "cursos": [
    {"nome": "Pedagogia", "habilitacoes": ["Administração Escolar", "Magistério das Matérias Pedagógicas", "Supervisão Escolar", "Orientação Educacional"], "modalidade": "Presencial"}
  ],
  "vestibular": {"page": "home com ?vestibular=true&filial=0003", "link": "https://portal.unisepe.com.br/univr/?vestibular=true&filial=0003"},
  "calendarios": [
    {"ano": "2026", "semestre": "2", "pdf": "https://portal.unisepe.com.br/univr/wp-content/uploads/sites/10004/2026/11/2026-2-CALENDARIO_ACADEMICO_UNIVR-2026-1.pdf"}
  ],
  "editais": [
    {"numero": "79", "data": "2022-07-18", "pdf": "https://portal.unisepe.com.br/univr/wp-content/uploads/sites/10004/2022/09/EDITAL-Nº-79-18-DE-JULHO-DE-2022.pdf"}
  ],
  "fies": {
    "pagina": "https://portal.unisepe.com.br/univr/bolsas-e-financiamento/fies/",
    "editais": ["EDITAL Nº 79/2022", "EDITAL Nº 56/2022"],
    "cronograma_aditamento": "PDF disponível",
    "cartilha_estudante": "PDF disponível"
  },
  "estagios": {
    "pagina": "https://portal.unisepe.com.br/univr/iesep/estagio/",
    "modalidades": ["Curricular Obrigatório", "Extracurricular Não Remunerado"],
    "contato": "policlinica@iesep.com.br / (13) 3828-2840"
  }
}
```

---

## 4. IFSP Campus Registro
**URL Base:** https://rgt.ifsp.edu.br/portal/
**Robots.txt:** **404 Not Found** (não existe)
**CMS:** Joomla 3.x/4.x + Template `padraogoverno01` (governo federal)

### Descoberta Técnica
- **Tecnologia:** Joomla CMS com template padrão do governo federal (`padraogoverno01`)
- **RSS/Atom:** ✅ **DISPONÍVEL** em `/ultimas-noticias?format=feed&type=rss`
- **Conteúdo:** HTML estático server-side (Joomla renderiza PHP)
- **Busca:** Componente `com_search` nativo
- **Menu de serviços:** Ícones para Alunos, Cursos, Calendário Acadêmico, Biblioteca, etc.

### Caminhos Oficiais Encontrados
| Página | URL | Tipo |
|--------|-----|------|
| Home | `/portal/` | Frontpage |
| Cursos | `/portal/grp-cursos` | Item de menu (alias `grp-cursos`) |
| Calendário Acadêmico | `/portal/calendario-academico` | Item de menu (id=301) |
| Processos Seletivos | `/portal/processos-seletivos` | Item de menu (id=821) |
| Últimas Notícias | `/portal/ultimas-noticias` | Category blog (RSS disponível) |
| Editais/Portarias | `/portal/dados-abertos/397-portarias` | PhocaDownload |
| Assistência Estudantil | `/portal/assistência-estudantil` | Item de menu |
| Documentos Institucionais | `/portal/documentos-insitucionais` | Item de menu |
| Horários | `/portal/horários` | Item de menu |
| Biblioteca | `/portal/biblioteca` | Item de menu |

### RSS/Atom/API
- **RSS 2.0:** ✅ Funcional em `/portal/ultimas-noticias?format=feed&type=rss`
  - Itens com: title, link, guid, description (HTML), author, category, pubDate
  - Categorias: "Destacado", "Comunicados", "Últimas Notícias", "Portarias", "Publicações", "Avisos"
- **API REST:** Não nativa no Joomla (precisaria extensão)
- **Sitemap:** Não encontrado

### Estrutura HTML Relevante (Joomla)
```html
<!-- RSS Item exemplo -->
<item>
  <title>Licenciatura em Pedagogia | Publicação de bancas de defesa de TCC</title>
  <link>https://rgt.ifsp.edu.br/portal/o-que-e-rss/9-avisos/2914-licenciatura-em-pedagogia-publicacao-de-bancas-de-defesa-de-trabalho-de-conclusao-de-curso-tcc</link>
  <description><![CDATA[<div class="feed-description"><p><img src="..."/><p><a href=".../Comunicado de defesa_novembro-2026.pdf">Comunicado de defesa_novembro-2026</a></p></div>]]></description>
  <category>Destacado</category>
  <category>Comunicados</category>
  <category>Últimas Notícias</category>
  <pubDate>Mon, 16 Nov 2026 08:46:30 -0300</pubDate>
</item>

<!-- Menu de serviços (ícones) -->
<nav class="menu-servicos">
  <ul>
    <li class="item-133"><a href="/portal/grp-cursos"><img src="/portal/images/icones/ico-cursos.svg" alt="Cursos"/></a></li>
    <li class="item-301"><a href="/portal/calendario-academico"><img src="/portal/images/icones/ico-calendario.svg" alt="Calendário Acadêmico"/></a></li>
    <li class="item-821"><a href="/portal/processos-seletivos"><img src="/portal/images/icones/ico-processo-seletivo.svg" alt="Processos Seletivos"/></a></li>
  </ul>
</nav>
```

### Riscos e Bloqueios
| Risco | Severidade | Mitigação |
|-------|------------|-----------|
| Robots.txt 404 | BAIXO | Ausência de robots.txt = permitido por padrão (respeitar crawl-delay implícito) |
| Joomla com template governo federal | BAIXO | HTML estático, parsing via BeautifulSoup funcionará |
| RSS inclui HTML na description | BAIXO | Parser existente `extraction.py:itens_rss` já lida com HTML |
| Links para PDFs em `/portal/arquivos/` | BAIXO | Baixar e extrair via `pypdf` |
| Múltiplas categorias no RSS | BAIXO | Filtrar por categorias relevantes ("Comunicados", "Avisos", "Portarias", "Publicações") |

### Necessidade de Navegador
**NÃO** - HTML estático + RSS funcional.

### Estimativa de Conteúdo Disponível
- **Cursos:** Página `/grp-cursos` lista cursos de graduação (Pedagogia, Física, Engenharia de Produção, etc.) e técnicos
- **Calendário Acadêmico:** Página dedicada (provavelmente com PDFs ou tabela HTML)
- **Processos Seletivos:** Página com editais de ingresso (vestibular IFSP, transferência, etc.)
- **Notícias/Comunicados:** RSS ativo com ~10 itens recentes (bancas TCC, pagamentos auxílios, comunicados acadêmicos)
- **Editais/Portarias:** Seção "Dados Abertos" > "Portarias" (PhocaDownload)
- **Assistência Estudantil:** Bolsas, auxílios, restaurante universitário
- **Eventos:** Provavelmente nas notícias (categoria "Eventos" se existir)

### Decisões Técnicas
1. **Fonte primária:** RSS `/portal/ultimas-noticias?format=feed&type=rss` para notícias/comunicados/editais
2. **Fonte secundária:** HTML parsing das páginas-chave:
   - `GET /portal/grp-cursos` → Cursos
   - `GET /portal/calendario-academico` → Calendário
   - `GET /portal/processos-seletivos` → Vestibular/Processos
   - `GET /portal/dados-abertos/397-portarias` → Editais/Portarias
3. **Usar `extraction.py:itens_rss`** existente (já processa RSS com HTML na description)
4. **Seguir links do RSS** para PDFs (bancas TCC, comunicados, portarias)
5. **Filtrar categorias RSS:** "Comunicados", "Avisos", "Portarias", "Publicações", "Destacado"

### Limites
- Delay 2s entre requisições (Joomla pode não ter rate limit explícito)
- Timeout 25s
- Respeitar ausência de robots.txt (comportamento padrão: permitido)
- User-Agent educacional

### Próximos Passos
1. Implementar `IfspRegistroSource` em `campus_sources.py` combinando RSS + HTML parsing
2. Testar parsing das páginas HTML (Joomla estrutura diferente de WP)
3. Verificar se `/portal/calendario-academico` tem PDFs ou tabela HTML
4. Criar fixture RSS para testes

### Exemplo Sanitizado (RSS + HTML)
```json
{
  "instituicao": "IFSP Campus Registro",
  "cursos": [
    {"nome": "Licenciatura em Pedagogia", "modalidade": "Presencial", "grau": "Licenciatura"},
    {"nome": "Bacharelado em Engenharia de Produção", "modalidade": "Presencial", "grau": "Bacharelado"},
    {"nome": "Licenciatura em Física", "modalidade": "Presencial", "grau": "Licenciatura"},
    {"nome": "Técnico em Informática", "modalidade": "Presencial", "grau": "Técnico"}
  ],
  "vestibular": {"pagina": "https://rgt.ifsp.edu.br/portal/processos-seletivos", "editais": ["Edital Vestibular 2027/1", "Edital Transferência Externa"]},
  "calendario_academico": "https://rgt.ifsp.edu.br/portal/calendario-academico (PDF ou tabela)",
  "rss_noticias": "https://rgt.ifsp.edu.br/portal/ultimas-noticias?format=feed&type=rss",
  "comunicados_recentes": [
    {"titulo": "Licenciatura em Pedagogia | Publicação de bancas de defesa de TCC", "data": "2026-11-16", "link": ".../2914-...", "pdf": ".../Comunicado de defesa_novembro-2026.pdf", "categorias": ["Comunicados", "Avisos"]},
    {"titulo": "PAGAMENTO AUXÍLIO ALIMENTAÇÃO NOVEMBRO", "data": "2026-11-13", "link": ".../2912-...", "pdf": ".../Pagamento auxílio alimentação novembro de 2026.pdf", "categorias": ["Comunicados"]},
    {"titulo": "Engenharia de Produção | Publicação de bancas de defesa de TCC", "data": "2026-11-12", "link": ".../2911-...", "pdf": ".../Engenharia de Produção - Publicação de bancas...pdf", "categorias": ["Comunicados", "Avisos"]}
  ],
  "editais_portarias": "https://rgt.ifsp.edu.br/portal/dados-abertos/397-portarias (PhocaDownload)"
}
```

---

## Resumo Comparativo

| Aspecto | UNESP Registro | Fatec Registro | UNIVR | IFSP Registro |
|---------|----------------|----------------|-------|---------------|
| **Tecnologia** | XAJAX (AJAX legacy) | WordPress + WP Rocket | WordPress Multisite | Joomla (gov.br template) |
| **API/Feed** | Nenhuma | WP REST API v2 ✅ | WP REST API v2 ✅ | RSS 2.0 ✅ |
| **HTML Estático** | Não (hash fragments) | Sim | Sim | Sim |
| **Navegador Headless** | **SIM (obrigatório)** | Não | Não | Não |
| **Robots.txt** | Allow: / (exceto 2 paths) | Allow: / | Disallow: /wp-admin/ | 404 (permitido) |
| **Sitemap** | Hash-based (não padrão) | Via plugin (portal CPS) | Sitemap index XML | Não encontrado |
| **Cursos** | Via XAJAX `#!/cursos` | Pages WP (API) | Description meta + pages | HTML `/grp-cursos` |
| **Vestibular** | Via XAJAX `#!/vestibular` | Page WP + link externo | Page WP com query vars | Page `/processos-seletivos` |
| **Calendário** | Via XAJAX | Page `/calendario-academico` | Page `/calendario` (PDFs) | Page `/calendario-academico` |
| **Editais** | Via XAJAX | Links externos (vestibularfatec) | Pages WP (PDFs upload) | RSS + PhocaDownload |
| **Eventos/Notícias** | Via XAJAX | Posts WP (API + categorias) | Posts/Pages WP | RSS (categorias) |
| **Bolsas/FIES** | Não identificado | Pages WP | Page `/bolsas-e-financiamento/fies/` | Assistência Estudantil |
| **Estágios** | Não identificado | Não identificado | Page `/iesep/estagio/` | Não identificado |

---

## Arquitetura de Implementação Proposta

### Novos Módulos (em `crawler/`)
```
crawler/
  campus_models.py      # Dataclasses/Pydantic para cursos, eventos, editais, calendários
  campus_sources.py     # Classes de fonte por instituição (herdam de base customizada)
  campus_extraction.py  # Parsers específicos (XAJAX, WP REST, Joomla RSS/HTML)
  campus_database.py    # Extensão do schema SQLite para dados de campus
  campus_export.py      # Exportadores JSON/CSV/ICS específicos para painel campus
  campus_review.py      # Revisão manual de dados de campus
  campus_monitor.py     # Monitoramento de saúde das fontes campus
```

### Integração com Fluxo Existente
1. **`fontes.json`** → Adicionar 4 fontes com `categoria: "faculdade"` e `escopo: "regional"`
2. **`crawler/config.py`** → Expandir fontes normalmente (já suporta `dominios_extras`)
3. **`crawler/sources.py`** → Estender `baixar()` / `processar_fonte()` para novas classes
4. **`crawler/extraction.py`** → Adicionar parsers XAJAX, WP REST, Joomla RSS
5. **`crawler/database.py`** → Novas tabelas ou colunas para dados estruturados (cursos, editais PDF)
6. **`crawler/export.py`** → Gerar `docs/faculdades/campus.json`, `campus.csv`, `campus.ics`
7. **`painel_template.html`** → Nova aba "Faculdades Registro" ou painel separado `docs/faculdades/index.html`

### Schema SQLite Sugerido (extensão)
```sql
-- Cursos por instituição
CREATE TABLE IF NOT EXISTS campus_cursos (
    id TEXT PRIMARY KEY,
    instituicao TEXT,
    nome TEXT,
    modalidade TEXT,
    turno TEXT,
    grau TEXT,
    duracao TEXT,
    vagas TEXT,
    url_fonte TEXT,
    atualizado_em TEXT
);

-- Editais/Documentos PDF com metadados
CREATE TABLE IF NOT EXISTS campus_editais (
    id TEXT PRIMARY KEY,
    instituicao TEXT,
    titulo TEXT,
    numero TEXT,
    data_publicacao TEXT,
    tipo TEXT,  -- vestibular, transferencia, fies, estagio, portaria, etc.
    url_pdf TEXT,
    texto_extraido TEXT,
    atualizado_em TEXT
);

-- Calendários acadêmicos
CREATE TABLE IF NOT EXISTS campus_calendarios (
    id TEXT PRIMARY KEY,
    instituicao TEXT,
    ano INTEGER,
    semestre INTEGER,
    descricao TEXT,
    url_pdf TEXT,
    data_inicio TEXT,
    data_fim TEXT,
    atualizado_em TEXT
);
```

### Testes (em `tests/`)
```
tests/
  test_campus_models.py
  test_campus_sources.py
  test_campus_extraction.py
  test_campus_database.py
  test_campus_export.py
  test_campus_review.py
  test_campus_monitor.py
  fixtures/
    unesp_registro.html        # HTML renderizado via headless (fixture)
    fatec_registro.json        # WP REST API response
    univr_registro.json        # WP REST API response
    ifsp_registro.rss          # RSS feed XML
```

### Fixtures Necessárias
1. **UNESP:** HTML completo renderizado (via Playwright) para `#!/cursos`, `#!/vestibular`, `#!/calendario`, `#!/noticias`
2. **Fatec:** JSON da WP REST API para pages 25, 3465, 3677, 2847, 3522, 4446 + posts recentes
3. **UNIVR:** JSON da WP REST API para pages 1147, 788, 664, 5084 + sitemap
4. **IFSP:** RSS XML + HTML das páginas `/grp-cursos`, `/calendario-academico`, `/processos-seletivos`

---

## Próximos Passos Imediatos (Fase 1)

1. **Criar branch** `feat/campus-registro-content-crawler` (já existe)
2. **Implementar `campus_sources.py`** com classes base:
   - `CampusSource` (base abstrata)
   - `UnespRegistroSource` (XAJAX/headless)
   - `FatecRegistroSource` (WP REST API)
   - `UnivrSource` (WP REST API)
   - `IfspRegistroSource` (RSS + HTML)
3. **Implementar `campus_extraction.py`** com parsers:
   - `parse_unesp_xajax_response()`
   - `parse_wp_rest_page()`
   - `parse_wp_rest_posts()`
   - `parse_ifsp_rss()`
   - `parse_ifsp_html_cursos()`, `parse_ifsp_html_calendario()`, `parse_ifsp_html_processos()`
4. **Testar cada fonte individualmente** com `python crawler.py --check --only "UNESP Campus Registro"`
5. **Criar fixtures** em `tests/fixtures/` com respostas reais sanitizadas
6. **Escrever testes unitários** para cada parser
7. **Integrar no CLI** via `fontes.json` (adicionar 4 fontes)
8. **Gerar exports** em `docs/faculdades/`
9. **Criar painel** `docs/faculdades/index.html` (pode estender `painel_template.html`)

---

## Decisões de Arquitetura Importantes

### UNESP - Estratégia Híbrida
Dado que o site **requer JavaScript/XAJAX**, a abordagem será:
1. **Tentar primeiro:** Engenharia reversa do XAJAX (POST para endpoint com `xajax=exibeCorpo&xajaxargs[]=#!/cursos`)
2. **Se falhar:** Usar Playwright headless **apenas para UNESP** (instalar como dependência opcional)
3. **Fallback:** Usar dados da VUNESP (já em `fontes.json`) para vestibular + dados manuais para cursos/calendário

### Não Quebrar Fluxo Existente
- Novos módulos **não alteram** `crawler.py`, `cli.py`, `database.py`, `export.py` existentes
- Integração via **extensão** (novas tabelas, novos exports, novas fontes em `fontes.json`)
- `fontes.json` mantém compatibilidade total (novas fontes usam campos existentes + `dominios_extras`)

### Separação de Dados
- Dados de campus vão para **tabelas separadas** (`campus_cursos`, `campus_editais`, `campus_calendarios`)
- Events principais (`eventos` table) continuam para datas com prazo (inscrições, provas, matrículas)
- Export `docs/faculdades/` é **independente** de `docs/` principal

---

## Riscos Gerais e Mitigações

| Risco | Probabilidade | Impacto | Mitigação |
|-------|---------------|---------|-----------|
| UNESP XAJAX muda/para de funcionar | MÉDIA | ALTO | Fallback para VUNESP + dados manuais; monitorar `falhas_consecutivas` |
| WP REST API muda (Fatec/UNIVR) | BAIXA | MÉDIO | Versionar API (`/wp-json/wp/v2/` estável); testes de regressão |
| IFSP Joomla atualiza template | BAIXA | BAIXO | RSS é padrão; HTML parsing flexível com seletores genéricos |
| PDFs de editais mudam estrutura | MÉDIA | BAIXO | Extração textual genérica + regex de datas; não depender de layout |
| Rate limit / bloqueio IP | BAIXA | MÉDIO | Delay 2s, User-Agent educacional, respeitar robots, retry com backoff |
| Dados desatualizados no painel | MÉDIA | MÉDIO | Status `automatico` padrão; revisão manual para `conferido`; `ultima_verificacao` visível |

---

## Estimativa de Esforço

| Fase | Atividade | Esforço (dias) |
|------|-----------|----------------|
| 1 | Descoberta técnica (concluída) | 1 |
| 2 | `campus_sources.py` + `campus_extraction.py` | 3 |
| 3 | `campus_models.py` + `campus_database.py` | 2 |
| 4 | Testes unitários + fixtures | 2 |
| 5 | Integração `fontes.json` + CLI | 1 |
| 6 | `campus_export.py` + painel `docs/faculdades/` | 2 |
| 7 | `campus_review.py` + `campus_monitor.py` | 1 |
| 8 | Testes integração + documentação | 1 |
| **Total** | | **~13 dias** |

---

## Apêndice: URLs de Referência Rápida

### UNESP Registro
- Base: `https://www.registro.unesp.br/`
- XAJAX Core: `https://www.registro.unesp.br/biblioteca/xajax/xajax_js/xajax_core.js`
- Hash fragments: `#!/cursos`, `#!/vestibular`, `#!/noticias`, `#!/editais`, `#!/calendario`, `#!/eventos`

### Fatec Registro
- Base: `https://fatecregistro.cps.sp.gov.br/`
- WP REST API: `https://fatecregistro.cps.sp.gov.br/wp-json/wp/v2/`
- Pages conhecidas: 25 (home), 3465 (vestibular), 3677 (gestao-empresarial), 2847 (dsm), 3522 (ead), 4446 (cursos)
- Categorias posts: 4 (destaque), 6 (eventos), 10 (fatec), 5 (manchete), 7 (noticias)

### UNIVR
- Base: `https://portal.unisepe.com.br/univr/`
- WP REST API: `https://portal.unisepe.com.br/univr/wp-json/wp/v2/`
- Pages conhecidas: 1147 (calendario), 788 (editais), 664 (fies), 5084 (estagio), 768 (noticias cpa), 4697 (revistas), 1559 (ouvidoria)
- Domínios extras: `portal.unisepe.com.br`, `unisepe.com.br`

### IFSP Campus Registro
- Base: `https://rgt.ifsp.edu.br/portal/`
- RSS: `https://rgt.ifsp.edu.br/portal/ultimas-noticias?format=feed&type=rss`
- Pages: `/grp-cursos`, `/calendario-academico`, `/processos-seletivos`, `/dados-abertos/397-portarias`, `/assistência-estudantil`, `/documentos-insitucionais`