import datetime as dt
import os

import requests

from .common import SAIDA


def notificar(novos, pp, docs_novos):
    SAIDA.mkdir(exist_ok=True)
    partes = []
    if pp:
        partes.append("⏰ Prazos fechando em breve:\n" + "\n".join(
            f"• até {dt.date.fromisoformat(f):%d/%m} [{i}] {t}: {ti[:70]}" for i, t, ti, _, f, _ in pp))
    if novos:
        partes.append(f"🆕 {len(novos)} evento(s) novo(s):\n" + "\n".join(
            f"• {e['inicio']}" + (f" → {e['fim']}" if e['fim'] != e['inicio'] else "") +
            f" [{e['instituicao']}] {e['tipo']}: {e['titulo'][:80]}" for e in novos[:20]))
    eds = [d for d in docs_novos if d["tipo"] == "edital"]
    if eds:
        partes.append(f"📄 {len(eds)} edital(is)/PDF novo(s):\n" + "\n".join(
            f"• [{d['instituicao']}] {d['titulo'][:70]} {d['url']}" for d in eds[:10]))
    texto = "\n\n".join(partes)
    (SAIDA / "novos.txt").write_text(texto or "Sem novidades.", encoding="utf-8")
    tok, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if texto and tok and chat:
        try:
            requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                          data={"chat_id": chat, "text": texto[:4000], "disable_web_page_preview": True}, timeout=15)
        except Exception as e:  # noqa
            print("Telegram falhou:", e)


