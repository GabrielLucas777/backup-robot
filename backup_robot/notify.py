"""Notificação opcional por webhook ou Telegram (desligada por padrão).

Autor: Gabriel Santos
"""

from __future__ import annotations

import json
import urllib.request


def _post(url: str, dados: dict) -> None:
    """POST JSON simples, sem dependência externa."""
    pedido = urllib.request.Request(
        url, data=json.dumps(dados).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(pedido, timeout=15):
        pass


def notificar(config_notificacao: dict, mensagem: str) -> None:
    """Envia a mensagem se algum canal estiver configurado; senão, nada."""
    if not config_notificacao:
        return
    webhook = config_notificacao.get("webhook_url", "")
    if webhook:
        _post(webhook, {"text": mensagem})
    token = config_notificacao.get("telegram_token", "")
    chat_id = config_notificacao.get("telegram_chat_id", "")
    if token and chat_id:
        _post(f"https://api.telegram.org/bot{token}/sendMessage",
              {"chat_id": chat_id, "text": mensagem})
