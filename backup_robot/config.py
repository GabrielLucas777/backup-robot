"""Leitura da configuração externa (config.json).

Autor: Gabriel Santos
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

# Padrões seguros: sem compressão forçada e notificação desligada.
PADROES = {
    "origens": [],
    "destino": "",
    "retencao_quantidade": 5,
    "retencao_dias": 30,
    "compressao_zip": False,
    "intervalo_minutos": 60,
    "notificacao": {"webhook_url": "", "telegram_token": "", "telegram_chat_id": ""},
}


@dataclass
class Config:
    """Configuração do robô, vinda do config.json."""

    origens: list = field(default_factory=list)
    destino: str = ""
    retencao_quantidade: int = 5
    retencao_dias: int = 30
    compressao_zip: bool = False
    intervalo_minutos: int = 60
    notificacao: dict = field(default_factory=dict)

    def validar(self) -> None:
        """Confere o mínimo para o robô não rodar no escuro."""
        if not self.origens:
            raise ValueError("config: informe ao menos uma pasta em 'origens'.")
        if not self.destino:
            raise ValueError("config: informe a pasta 'destino'.")
        if self.retencao_quantidade < 1:
            raise ValueError("config: 'retencao_quantidade' deve ser >= 1.")


def carregar_config(caminho: str | Path = "config.json") -> Config:
    """Carrega o config.json mesclando com os padrões."""
    dados = dict(PADROES)
    arquivo = Path(caminho)
    if arquivo.exists():
        dados.update(json.loads(arquivo.read_text(encoding="utf-8")))
    config = Config(
        origens=list(dados["origens"]),
        destino=str(dados["destino"]),
        retencao_quantidade=int(dados["retencao_quantidade"]),
        retencao_dias=int(dados["retencao_dias"]),
        compressao_zip=bool(dados["compressao_zip"]),
        intervalo_minutos=int(dados["intervalo_minutos"]),
        notificacao=dict(dados.get("notificacao") or {}),
    )
    return config
