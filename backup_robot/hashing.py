"""Hash SHA-256 de arquivos, em blocos para não estourar a memória.

Autor: Gabriel Santos
"""

from __future__ import annotations

import hashlib
from pathlib import Path

TAMANHO_BLOCO = 1024 * 1024  # 1 MB por leitura


def sha256_arquivo(caminho: Path) -> str:
    """Calcula o SHA-256 de um arquivo lendo em blocos."""
    digest = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(TAMANHO_BLOCO), b""):
            digest.update(bloco)
    return digest.hexdigest()
