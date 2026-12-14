"""Interface de linha de comando do Backup Robot.

Uso:
    python -m backup_robot --config config.json
    python -m backup_robot --config config.json --verify
    python -m backup_robot --config config.json --watch

Autor: Gabriel Santos
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import carregar_config
from .engine import executar_backup, verificar_ultimo
from .notify import notificar
from .report import configurar_log, gerar_relatorios, resumo_texto
from .scheduler import vigiar


def _rodada(config, logger) -> str:
    """Uma rodada completa: backup, relatório, log e notificação."""
    resultado = executar_backup(config)
    pasta_relatorios = Path(config.destino) / "relatorios"
    caminho_json, caminho_csv = gerar_relatorios(resultado, pasta_relatorios)
    texto = resumo_texto(resultado)
    texto += f"\nRelatórios: {caminho_json} | {caminho_csv}"
    logger.info(texto.replace("\n", " | "))
    try:
        notificar(config.notificacao, texto)
    except Exception as erro:  # notificação nunca derruba o backup
        logger.warning("Falha ao notificar: %s", erro)
    print(texto)
    return texto


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada da CLI."""
    parser = argparse.ArgumentParser(
        description="Backup Robot: robô RPA de backup incremental com "
                    "conferência de integridade por hash SHA-256.")
    parser.add_argument("--config", default="config.json",
                        help="caminho do config.json")
    parser.add_argument("--verify", action="store_true",
                        help="confere a integridade do backup mais recente")
    parser.add_argument("--watch", action="store_true",
                        help="roda em intervalo fixo (intervalo_minutos)")
    args = parser.parse_args(argv)

    config = carregar_config(args.config)
    config.validar()
    logger = configurar_log(Path(config.destino) / "relatorios")

    if args.verify:
        pasta, problemas = verificar_ultimo(config)
        if not problemas:
            print(f"Integridade OK: {pasta}")
            logger.info("Verificação OK: %s", pasta)
            return 0
        print(f"Problemas em {pasta}:")
        for problema in problemas:
            print(f"  - {problema['relativo']}: {problema['problema']}")
        logger.warning("Verificação com problemas: %s", problemas)
        return 1

    if args.watch:
        print("Backup Robot vigiando... Ctrl+C para parar.")
        try:
            vigiar(config, lambda: _rodada(config, logger))
        except KeyboardInterrupt:
            print("Robô parado pelo usuário.")
        return 0

    _rodada(config, logger)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
