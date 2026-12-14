"""Relatório de cada rodada em JSON e CSV, mais log estruturado.

Autor: Gabriel Santos
"""

from __future__ import annotations

import csv
import json
import logging
from datetime import datetime
from pathlib import Path


def bytes_legivel(valor: int) -> str:
    """Formata bytes de forma legível (B, KB, MB, GB)."""
    tamanho = float(valor)
    for unidade in ("B", "KB", "MB", "GB", "TB"):
        if tamanho < 1024 or unidade == "TB":
            return f"{tamanho:.1f} {unidade}" if unidade != "B" else f"{int(tamanho)} B"
        tamanho /= 1024
    return f"{tamanho:.1f} TB"


def configurar_log(pasta: Path) -> logging.Logger:
    """Log estruturado em arquivo e no terminal."""
    pasta.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("backup_robot")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    formato = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    arquivo = logging.FileHandler(pasta / "backup-robot.log", encoding="utf-8")
    arquivo.setFormatter(formato)
    terminal = logging.StreamHandler()
    terminal.setFormatter(formato)
    logger.addHandler(arquivo)
    logger.addHandler(terminal)
    return logger


def gerar_relatorios(resultado, pasta_relatorios: Path) -> tuple[Path, Path]:
    """Grava relatório JSON e CSV da rodada; devolve os dois caminhos."""
    pasta_relatorios.mkdir(parents=True, exist_ok=True)
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    caminho_json = pasta_relatorios / f"relatorio-{carimbo}.json"
    caminho_csv = pasta_relatorios / f"relatorio-{carimbo}.csv"

    dados = {
        "autor": "Gabriel Santos",
        "pasta_backup": resultado.pasta_backup,
        "copiados": resultado.copiados,
        "inalterados": resultado.inalterados,
        "erros": resultado.erros,
        "bytes_copiados": resultado.bytes_copiados,
        "removidos_retencao": resultado.removidos_retencao,
        "arquivos": [vars(item) for item in resultado.itens],
    }
    caminho_json.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    with open(caminho_csv, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["relativo", "tamanho", "hash", "data", "status"])
        for item in resultado.itens:
            escritor.writerow([item.relativo, item.tamanho, item.hash,
                               item.data, item.status])
    return caminho_json, caminho_csv


def resumo_texto(resultado) -> str:
    """Resumo curto da rodada para terminal, GUI e notificação."""
    linhas = [
        "Backup Robot — rodada concluída",
        f"Pasta do backup: {resultado.pasta_backup}",
        f"Arquivos copiados: {resultado.copiados}",
        f"Arquivos inalterados (incremental): {resultado.inalterados}",
        f"Erros: {resultado.erros}",
        f"Copiado nesta rodada: {bytes_legivel(resultado.bytes_copiados)}",
    ]
    if resultado.removidos_retencao:
        linhas.append(
            f"Backups antigos removidos: {len(resultado.removidos_retencao)}")
    return "\n".join(linhas)
