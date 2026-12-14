"""Testes do Backup Robot com pastas temporárias reais.

Autor: Gabriel Santos
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from backup_robot.config import Config
from backup_robot.engine import (executar_backup, listar_backups,
                                 verificar_backup, verificar_ultimo)
from backup_robot.gui import montar_config, rodar_backup, rodar_verificacao


def _cenario(tmp_path):
    """Origem com dois arquivos e destino vazio."""
    origem = tmp_path / "documentos"
    origem.mkdir()
    (origem / "relatorio.txt").write_text("conteúdo um", encoding="utf-8")
    sub = origem / "fotos"
    sub.mkdir()
    (sub / "foto.bin").write_bytes(b"\x00\x01\x02" * 100)
    destino = tmp_path / "backups"
    config = Config(origens=[str(origem)], destino=str(destino),
                    retencao_quantidade=5, retencao_dias=30)
    return origem, destino, config


def test_backup_copia_e_gera_manifesto(tmp_path):
    origem, destino, config = _cenario(tmp_path)
    resultado = executar_backup(config)
    assert resultado.copiados == 2
    assert resultado.erros == 0
    pasta = Path(resultado.pasta_backup)
    assert (pasta / "documentos" / "relatorio.txt").exists()
    assert (pasta / "documentos" / "fotos" / "foto.bin").exists()
    manifesto = json.loads((pasta / "manifesto.json").read_text("utf-8"))
    assert manifesto["autor"] == "Gabriel Santos"
    assert len(manifesto["arquivos"]) == 2
    for item in manifesto["arquivos"]:
        assert len(item["hash"]) == 64  # SHA-256 em hex
        assert item["tamanho"] > 0
        assert item["data"]


def test_incremental_nao_recopia_igual(tmp_path):
    origem, destino, config = _cenario(tmp_path)
    executar_backup(config, agora=datetime(2026, 12, 14, 10, 0, 0))
    segundo = executar_backup(config, agora=datetime(2026, 12, 14, 11, 0, 0))
    assert segundo.copiados == 0
    assert segundo.inalterados == 2
    # Alterou um arquivo: só ele é recopiado.
    (origem / "relatorio.txt").write_text("conteúdo dois", encoding="utf-8")
    terceiro = executar_backup(config, agora=datetime(2026, 12, 14, 12, 0, 0))
    assert terceiro.copiados == 1
    assert terceiro.inalterados == 1


def test_verify_detecta_alteracao_e_ausencia(tmp_path):
    origem, destino, config = _cenario(tmp_path)
    resultado = executar_backup(config)
    pasta = Path(resultado.pasta_backup)
    assert verificar_backup(pasta) == []
    # Corrompe um arquivo do backup.
    alvo = pasta / "documentos" / "relatorio.txt"
    alvo.write_text("adulterado", encoding="utf-8")
    problemas = verificar_backup(pasta)
    assert {"relativo": "documentos/relatorio.txt",
            "problema": "corrompido"} in problemas
    # Apaga outro: vira ausente.
    (pasta / "documentos" / "fotos" / "foto.bin").unlink()
    problemas = verificar_backup(pasta)
    assert any(p["problema"] == "ausente" for p in problemas)


def test_retencao_apaga_velho_e_mantem_recente(tmp_path):
    origem, destino, config = _cenario(tmp_path)
    config.retencao_quantidade = 2
    config.retencao_dias = 0  # só a regra de quantidade
    base = datetime(2026, 12, 10, 10, 0, 0)
    for i in range(4):
        executar_backup(config, agora=base + timedelta(hours=i))
    backups = listar_backups(destino)
    assert len(backups) == 2
    assert backups[-1].name.endswith("20261210-130000")  # o mais recente fica


def test_retencao_nunca_apaga_o_mais_recente(tmp_path):
    origem, destino, config = _cenario(tmp_path)
    config.retencao_quantidade = 1
    config.retencao_dias = 1
    executar_backup(config, agora=datetime(2020, 1, 1, 10, 0, 0))
    # Backup velhíssimo, mas é o único/mais recente: não sai.
    assert len(listar_backups(destino)) == 1


def test_backup_zip_e_verify(tmp_path):
    origem, destino, config = _cenario(tmp_path)
    config.compressao_zip = True
    resultado = executar_backup(config)
    pasta = Path(resultado.pasta_backup)
    assert (pasta / "backup.zip").exists()
    assert verificar_backup(pasta) == []


def test_gui_callbacks(tmp_path):
    origem, destino, config = _cenario(tmp_path)
    montada = montar_config(str(origem), str(destino), "5", "30", False)
    texto = rodar_backup(montada)
    assert "Arquivos copiados: 2" in texto
    assert "Integridade OK" in rodar_verificacao(montada)
    with pytest.raises(ValueError):
        montar_config("", str(destino), "5", "30", False)
    with pytest.raises(ValueError):
        montar_config(str(origem), str(destino), "abc", "30", False)


def test_verify_sem_backup(tmp_path):
    config = Config(origens=[str(tmp_path)], destino=str(tmp_path / "nada"))
    pasta, problemas = verificar_ultimo(config)
    assert pasta is None
    assert problemas
