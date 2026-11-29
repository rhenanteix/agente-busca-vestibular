from .common import *
# ----------------------------------------------------------------- HTTP
_robots = {}


def pode_acessar(url, fonte=None):
    fonte = fonte or {}
    agent = fonte.get("user_agent", UA)
    p = urlparse(url)
    root = f"{p.scheme}://{p.netloc}"
    key = (root, agent, fonte.get("verify_ssl", True))
    if key not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(root + "/robots.txt", headers={"User-Agent": agent}, timeout=10, verify=fonte.get("verify_ssl", True))
            if r.status_code in (401,403):
                rp.parse(['User-agent: *', 'Disallow: /'])
            elif r.status_code == 404:
                rp.parse([])
            else:
                r.raise_for_status()
                rp.parse(r.text.splitlines())
        except Exception:
            raise  # Indisponibilidade não autoriza ignorar robots.
        _robots[key] = rp
    rp = _robots[key]
    delay = rp.crawl_delay(agent)
    if delay: time.sleep(delay)
    return rp.can_fetch(agent, url)


def baixar(url, verify=True, tentativas=3, user_agent=UA):
    ultimo = None
    for i in range(tentativas):
        try:
            r = requests.get(url, headers={"User-Agent": user_agent, "Accept-Language": "pt-BR,pt;q=0.9"},
                             timeout=25, verify=verify)
            r.raise_for_status()
            return r
        except requests.HTTPError as e:
            ultimo = e
            if e.response is not None and e.response.status_code in (400, 401, 403, 404, 410):
                break  # não adianta tentar de novo
            time.sleep(1.5 * (i + 1))
        except Exception as e:  # noqa
            ultimo = e
            time.sleep(1.5 * (i + 1))
    raise ultimo


def host(u):
    return urlparse(u).netloc.lower().removeprefix("www.")


