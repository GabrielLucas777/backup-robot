"""Modo vigia (--watch): roda o backup a cada intervalo configurado.

Autor: Gabriel Santos
"""

from __future__ import annotations

import time


def vigiar(config, executar_rodada, max_ciclos: int | None = None,
           dormir=time.sleep) -> int:
    """Executa rodadas em intervalo fixo; devolve quantas rodaram."""
    intervalo = max(1, int(config.intervalo_minutos)) * 60
    ciclos = 0
    while max_ciclos is None or ciclos < max_ciclos:
        executar_rodada()
        ciclos += 1
        if max_ciclos is not None and ciclos >= max_ciclos:
            break
        dormir(intervalo)
    return ciclos
