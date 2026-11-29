from .common import *
# ----------------------------------------------------------------- fontes
def gnews(nome, escopo, categoria, consulta, filtro=None):
    q = quote_plus(consulta + " when:90d")
    return {"nome": nome, "escopo": escopo, "categoria": categoria, "tipo": "rss", "filtro": filtro,
            "ignorar_robots": False,
            "url": f"https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"}


def expandir(cfg):
    fontes = []
    ano = dt.date.today().year
    for f in cfg["fontes"]:
        if not f.get("ativo", True):
            continue
        if f.get("modelo_url"):  # ex.: editais com nome previsível (E0003_20271.pdf)
            for y in (ano, ano + 1):
                for sem in (1, 2):
                    for cod in f.get("codigos", [""]):
                        g = {k: v for k, v in f.items() if k not in ("modelo_url", "codigos")}
                        g["url"] = f["modelo_url"].format(ano=y, sem=sem, cod=cod)
                        g["opcional"] = True
                        fontes.append(g)
        else:
            fontes.append(f)
    for mod in cfg.get("gnews_por_municipio", []):
        if not mod.get("ativo", True): continue
        for m in cfg.get("municipios", []):
            fontes.append(gnews("Notícias (Google News)", mod["escopo"], mod["categoria"],
                                mod["consulta"].replace("{m}", m), filtro=m))
    for g in cfg.get("gnews_gerais", []):
        if not g.get("ativo", True): continue
        fontes.append(gnews("Notícias (Google News)", g["escopo"], g["categoria"], g["consulta"], g.get("filtro")))
    return fontes




def validar_config(cfg):
    """Mantém o formato legado; valida também fontes desativadas."""
    from string import Formatter
    seen, ids = set(), set()
    if not isinstance(cfg.get('fontes'), list):
        raise ValueError('fontes deve ser uma lista')
    for f in cfg['fontes']:
        if not f.get('nome') or f.get('escopo') not in ('regional', 'nacional', 'estadual'):
            raise ValueError('Nome ou escopo inválido')
        if f.get('categoria') not in ('educacao', 'faculdade', 'local'):
            raise ValueError('Categoria inválida: ' + f['nome'])
        template = f.get('modelo_url')
        url = f.get('url') or template
        if not url or urlparse(url).scheme not in ('http', 'https') or not urlparse(url).hostname:
            raise ValueError('URL inválida: ' + f['nome'])
        if f.get('exigir_https') and urlparse(url).scheme != 'https':
            raise ValueError('HTTPS exigido: ' + f['nome'])
        if url in seen:
            raise ValueError('URL duplicada: ' + url)
        seen.add(url)
        if template:
            fields = {key for _,key,_,_ in Formatter().parse(template) if key}
            if fields != {'ano','sem','cod'} or not f.get('codigos'):
                raise ValueError('modelo_url requer {ano}, {sem}, {cod} e codigos')
        for key in ('follow_pattern','exigir'):
            if f.get(key):
                try:
                    re.compile(f[key])
                except re.error:
                    raise ValueError('Regex inválido: ' + key + ' em ' + f['nome'])
        for key in ('delay','intervalo_coleta_horas','max_follow','prioridade','falha_maxima'):
            if key in f and (isinstance(f[key],bool) or not isinstance(f[key],(float,int)) or f[key]<0):
                raise ValueError('Valor inválido: '+key)
        if f.get('confianca_padrao','automatico') not in ('automatico','previsao'):
            raise ValueError('Coleta automática não pode confirmar uma fonte')
        if (f.get('ignora_robots') or f.get('ignorar_robots')) and not f.get('justificativa_robots'):
            raise ValueError('Ignorar robots exige justificativa_robots')
        f.setdefault('fonte_id', hashlib.sha256(url.encode()).hexdigest()[:16])
        if f['fonte_id'] in ids:
            raise ValueError('fonte_id duplicado')
        ids.add(f['fonte_id'])
    for group in ('gnews_por_municipio','gnews_gerais'):
        for f in cfg.get(group,[]):
            if not f.get('consulta') or f.get('escopo') not in ('regional','nacional','estadual') or f.get('categoria') not in ('educacao','faculdade','local'):
                raise ValueError('Consulta Google News inválida')
    return cfg
