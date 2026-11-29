"""Interface HTML local para revisão, com CSRF e escape de saída."""
from __future__ import annotations

import argparse
import html as ihtml
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .database import conectar, record
from .review import ACOES, review

DEFAULT_DB = "agenda.db"
DEFAULT_PORT = 8080

NOME_TIPO = {
    "isencao": "Isenção", "inscricao": "Inscrição", "prova": "Prova",
    "resultado": "Resultado", "matricula": "Matrícula", "edital": "Edital",
    "academico": "Calendário acadêmico", "evento": "Evento",
}
STATUS_LABEL = {
    "conferido": "Conferido", "previsao": "Previsão", "automatico": "Automático",
    "desatualizado": "Desatualizado", "alterado": "Alterado", "cancelado": "Cancelado",
}


def _esc(t):
    return ihtml.escape(str(t if t is not None else ""), quote=True)


class ReviewUI:
    def __init__(self, db_path):
        self.db_path = db_path
        self._csrf = secrets.token_urlsafe(32)

    def conectar(self):
        return conectar(self.db_path)

    def lista_pendentes(self):
        con = self.conectar()
        try:
            cur = con.execute(
                "SELECT id,escopo,instituicao,tipo,titulo,inicio,fim,status,confianca,"
                "observacao,revisado_em,url,fonte_url FROM eventos "
                "WHERE ativo=1 AND status IN ('automatico','previsao','alterado') ORDER BY inicio"
            )
            cols = [d[0] for d in cur.description]
            return [dict(zip(cols, r, strict=False)) for r in cur]
        finally:
            con.close()

    def historico(self, event_id):
        con = self.conectar()
        try:
            rows = con.execute(
                "SELECT id,acao,antes,depois,criado_em,autor FROM historico "
                "WHERE evento_id=? ORDER BY id", (event_id,)
            ).fetchall()
        finally:
            con.close()
        out = []
        for r in rows:
            out.append({
                "id": r[0], "acao": r[1],
                "antes": json.loads(r[2]) if r[2] else None,
                "depois": json.loads(r[3]) if r[3] else None,
                "criado_em": r[4], "autor": r[5],
            })
        return out

    def evento(self, event_id):
        con = self.conectar()
        try:
            return record(con, event_id)
        finally:
            con.close()

    def revisar(self, event_id, action, observation, autor="revisor web"):
        con = self.conectar()
        try:
            return review(con, event_id, action, observation, autor=autor)
        finally:
            con.close()


HTML_CABECALHO = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Revisão - Agenda Vale do Ribeira</title>
<style>body{font:15px/1.45 system-ui,sans-serif;background:#f5f6f7;color:#1b1b1b;margin:0}
header{max-width:1100px;margin:0 auto;padding:16px;background:#fff;border-bottom:1px solid #dcdcdc}
main{max-width:1100px;margin:0 auto;padding:16px}table{width:100%;border-collapse:collapse;background:#fff}
th,td{text-align:left;padding:8px;border-bottom:1px solid #dcdcdc;vertical-align:top}
th{font-size:12px;color:#6b6b6b;text-transform:uppercase}
.b{display:inline-block;padding:1px 7px;border-radius:10px;font-size:12px;border:1px solid #dcdcdc;white-space:nowrap;margin-right:4px}
.st-conferido{border-color:#0b6e4f;color:#0b6e4f}.st-previsao{border-color:#8a5a00;color:#8a5a00}
.st-automatico{border-color:#6b6b6b;color:#6b6b6b}.st-alterado{border-color:#6a1b9a;color:#6a1b9a;font-weight:600}
.st-cancelado{border-color:#9e9e9e;color:#9e9e9e;text-decoration:line-through}
form{display:inline;margin:0}label{font-size:13px;color:#6b6b6b}
input,select{padding:6px;border:1px solid #dcdcdc;border-radius:6px;font:inherit}
.btn{padding:6px 12px;border:1px solid #0b6e4f;border-radius:6px;background:#0b6e4f;color:#fff;cursor:pointer;font:inherit;text-decoration:none}
.btn-sec{background:#6b6b6b;border-color:#6b6b6b}.btn-enc{background:#b42318;border-color:#b42318}
.mut{color:#6b6b6b;font-size:13px}a{color:#0b6e4f;text-decoration:none}.err{color:#b42318;font-size:13px}
</style></head><body><header><h1>Revisão de Eventos</h1>
<p class="mut">Agenda Vale do Ribeira &middot; interface local opcional</p></header><main>"""

HTML_RODAPE = "</main></body></html>"


class Handler(BaseHTTPRequestHandler):
    ui = None

    def _send(self, code, body, content_type="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path == "/":
            self._lista()
        elif parsed.path == "/historico":
            self._historico(params.get("id", [""])[0])
        elif parsed.path == "/revisar":
            self._formulario(params.get("id", [""])[0], params.get("acao", [""])[0], "")
        else:
            self._send(404, "Não encontrado")

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/revisar":
            self._send(404, "Não encontrado")
            return
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length).decode("utf-8", "replace")
        params = parse_qs(body)
        if params.get("csrf", [""])[0] != self.ui._csrf:
            self._send(403, "Token CSRF inválido")
            return
        event_id = params.get("id", [""])[0]
        action = params.get("acao", [""])[0]
        observacao = params.get("observacao", [""])[0]
        autor = params.get("autor", ["revisor web"])[0]
        if not event_id or action not in ACOES:
            self._send(400, "Parâmetros inválidos")
            return
        if action in ("confirmar", "cancelar", "publicar") and not observacao.strip():
            self._formulario(event_id, action, "Informe a evidência oficial em observacao.")
            return
        try:
            self.ui.revisar(event_id, action, observacao, autor=autor)
            self._send(
                200,
                HTML_CABECALHO
                + f"<p>Revisão '{_esc(action)}' aplicada ao evento {_esc(event_id)}.</p>"
                + "<a class='btn' href='/'>Voltar à lista</a>"
                + HTML_RODAPE,
            )
        except Exception as exc:
            self._formulario(event_id, action, f"Erro: {_esc(str(exc))}")

    def _lista(self):
        msg = ""
        try:
            eventos = self.ui.lista_pendentes()
        except Exception as exc:
            eventos = []
            msg = f"<p class='err'>Erro ao ler o banco: {_esc(str(exc))}</p>"
        out = [
            HTML_CABECALHO, msg,
            "<p class='mut'><a href='/'>Atualizar</a></p>",
            "<table><thead><tr><th>Data</th><th>Instituição</th><th>Tipo</th>"
            "<th>Título</th><th>Status</th><th>Confiança</th><th>Ações</th></tr></thead><tbody>",
        ]
        for e in eventos:
            cls = "st-" + (e["status"] or "automatico")
            out.append("<tr>")
            out.append(f"<td>{_esc(e['inicio'])} {('&rarr; ' + _esc(e['fim'])) if e['fim'] != e['inicio'] else ''}</td>")
            out.append(f"<td>{_esc(e['instituicao'])}</td>")
            out.append(f"<td>{_esc(NOME_TIPO.get(e['tipo'], e['tipo']))}</td>")
            out.append(f"<td>{_esc(e['titulo'][:120])}</td>")
            out.append(f"<td><span class='b {_esc(cls)}'>{_esc(STATUS_LABEL.get(e['status'], e['status']))}</span></td>")
            out.append(f"<td>{_esc(STATUS_LABEL.get(e['confianca'], e['confianca']))}</td>")
            out.append(
                "<td>"
                f"<a class='btn btn-sec' href='/revisar?id={_esc(e['id'])}&acao=confirmar'>Confirmar</a> "
                f"<a class='btn btn-sec' href='/revisar?id={_esc(e['id'])}&acao=alterar'>Alterar</a> "
                f"<a class='btn btn-enc' href='/revisar?id={_esc(e['id'])}&acao=cancelar'>Cancelar</a> "
                f"<a class='btn btn-sec' href='/revisar?id={_esc(e['id'])}&acao=ocultar'>Ocultar</a> "
                f"<a class='btn btn-sec' href='/historico?id={_esc(e['id'])}'>Histórico</a>"
                "</td></tr>"
            )
        out.append("</tbody></table>")
        if not eventos:
            out.append("<p class='mut'>Nenhum evento pendente de revisão.</p>")
        out.append(HTML_RODAPE)
        self._send(200, "".join(out))

    def _historico(self, event_id):
        if not event_id:
            self._send(400, "Informe o id do evento")
            return
        ev = self.ui.evento(event_id)
        if not ev:
            self._send(404, "Evento não encontrado")
            return
        hist = self.ui.historico(event_id)
        out = [
            HTML_CABECALHO,
            f"<h2>Histórico &mdash; {_esc(ev['titulo'][:100])}</h2>",
            f"<p class='mut'>ID: {_esc(ev['id'])} &middot; {_esc(ev['inicio'])} &rarr; "
            f"{_esc(ev['fim'])} &middot; {_esc(STATUS_LABEL.get(ev['status'], ev['status']))}</p>",
            "<a class='btn btn-sec' href='/'>Voltar</a>",
            "<table><thead><tr><th>Ação</th><th>Autor</th><th>Quando</th><th>Antes</th><th>Depois</th></tr></thead><tbody>",
        ]
        for h in hist:
            out.append("<tr>")
            out.append(
                f"<td>{_esc(h['acao'])}</td><td>{_esc(h['autor'])}</td><td>{_esc(h['criado_em'])}</td>"
            )
            out.append(
                f"<td><pre style='font-size:11px;margin:0'>{_esc(json.dumps(h['antes'], ensure_ascii=False) if h['antes'] else '-')}</pre></td>"
            )
            out.append(
                f"<td><pre style='font-size:11px;margin:0'>{_esc(json.dumps(h['depois'], ensure_ascii=False) if h['depois'] else '-')}</pre></td>"
            )
            out.append("</tr>")
        out.append("</tbody></table>")
        if not hist:
            out.append("<p class='mut'>Sem histórico registrado.</p>")
        out.append(HTML_RODAPE)
        self._send(200, "".join(out))

    def _formulario(self, event_id, action, erro):
        ev = self.ui.evento(event_id) if event_id else None
        if not ev:
            self._send(404, "Evento não encontrado")
            return
        out = [
            HTML_CABECALHO,
            f"<h2>{_esc(action.title())} &mdash; {_esc(ev['titulo'][:100])}</h2>",
            f"<p class='mut'>ID: {_esc(ev['id'])} &middot; {_esc(ev['inicio'])} &rarr; {_esc(ev['fim'])}</p>",
        ]
        if erro:
            out.append(f"<p class='err'>{erro}</p>")
        out.append("<form method='post' action='/revisar'>")
        out.append(f"<input type='hidden' name='csrf' value='{_esc(self.ui._csrf)}'>")
        out.append(f"<input type='hidden' name='id' value='{_esc(event_id)}'>")
        out.append(f"<input type='hidden' name='acao' value='{_esc(action)}'>")
        if action == "alterar":
            out.append("<label>Início (YYYY-MM-DD): <input name='inicio' value='" + _esc(ev["inicio"]) + "'></label> ")
            out.append("<label>Fim (YYYY-MM-DD): <input name='fim' value='" + _esc(ev["fim"]) + "'></label> ")
        if action in ("confirmar", "cancelar", "publicar"):
            out.append("<label>Evidência oficial / observação: </label>")
            out.append("<input name='observacao' style='width:300px'>")
        out.append("<label>Autor: <input name='autor' value='revisor web'></label> ")
        out.append("<button class='btn' type='submit'>Aplicar</button> ")
        out.append("<a class='btn btn-sec' href='/'>Cancelar</a>")
        out.append("</form>" + HTML_RODAPE)
        self._send(200, "".join(out))


def main():
    ap = argparse.ArgumentParser(description="Interface HTML local para revisão da agenda")
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = ap.parse_args()
    Handler.ui = ReviewUI(args.db)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Interface de revisão em http://127.0.0.1:{args.port} (banco: {args.db})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()