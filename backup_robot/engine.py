"""Motor do robô: backup incremental, manifesto, verificação e retenção.

Cada rodada cria uma pasta de backup com carimbo de data/hora dentro do
destino, contendo os arquivos copiados e um manifesto.json com caminho,
tamanho, hash SHA-256 e data de cada arquivo.

Incremental: compara o hash da origem com o manifesto do backup mais
recente; arquivo igual não é recopiado, entra no manifesto como
"inalterado" apontando para a cópia já existente.

Autor: Gabriel Santos
"""

from __future__ import annotations

import json
import shutil
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from .hashing import sha256_arquivo

NOME_MANIFESTO = "manifesto.json"
PREFIXO_BACKUP = "backup-"


@dataclass
class ItemBackup:
    """Um arquivo dentro de uma rodada de backup."""

    origem: str
    relativo: str
    tamanho: int
    hash: str
    data: str
    status: str  # copiado | inalterado | erro
    detalhe: str = ""


@dataclass
class ResultadoRodada:
    """Resumo de uma rodada de backup."""

    pasta_backup: str
    itens: list = field(default_factory=list)
    removidos_retencao: list = field(default_factory=list)

    @property
    def copiados(self) -> int:
        return sum(1 for i in self.itens if i.status == "copiado")

    @property
    def inalterados(self) -> int:
        return sum(1 for i in self.itens if i.status == "inalterado")

    @property
    def erros(self) -> int:
        return sum(1 for i in self.itens if i.status == "erro")

    @property
    def bytes_copiados(self) -> int:
        return sum(i.tamanho for i in self.itens if i.status == "copiado")


def listar_backups(destino: Path) -> list[Path]:
    """Pastas de backup existentes, da mais antiga para a mais recente."""
    if not destino.exists():
        return []
    pastas = [p for p in destino.iterdir()
              if p.is_dir() and p.name.startswith(PREFIXO_BACKUP)]
    return sorted(pastas, key=lambda p: p.name)


def ler_manifesto(pasta_backup: Path) -> dict:
    """Lê o manifesto de uma pasta de backup (vazio se não existir)."""
    arquivo = pasta_backup / NOME_MANIFESTO
    if not arquivo.exists():
        return {}
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _hashes_anteriores(destino: Path) -> dict:
    """Mapa caminho-relativo -> hash do backup mais recente."""
    backups = listar_backups(destino)
    if not backups:
        return {}
    manifesto = ler_manifesto(backups[-1])
    return {item["relativo"]: item["hash"]
            for item in manifesto.get("arquivos", [])}


def _arquivos_origem(origens: list) -> list[tuple[Path, str]]:
    """Todos os arquivos das origens com caminho relativo único.

    O relativo começa com o nome da pasta de origem para não colidir
    arquivos de pastas diferentes com o mesmo nome.
    """
    encontrados = []
    for origem in origens:
        raiz = Path(origem)
        if raiz.is_file():
            encontrados.append((raiz, raiz.name))
            continue
        for arquivo in sorted(raiz.rglob("*")):
            if arquivo.is_file():
                relativo = f"{raiz.name}/{arquivo.relative_to(raiz).as_posix()}"
                encontrados.append((arquivo, relativo))
    return encontrados


def executar_backup(config, agora: datetime | None = None) -> ResultadoRodada:
    """Roda uma rodada de backup incremental e devolve o resumo."""
    config.validar()
    destino = Path(config.destino)
    destino.mkdir(parents=True, exist_ok=True)
    # Hashes do backup anterior ANTES de criar a pasta nova, senão o
    # "mais recente" seria a pasta vazia desta rodada.
    anteriores = _hashes_anteriores(destino)
    agora = agora or datetime.now()
    pasta = destino / f"{PREFIXO_BACKUP}{agora.strftime('%Y%m%d-%H%M%S')}"
    # Rodadas no mesmo segundo ganham sufixo para não se sobrescrever.
    contador = 1
    while pasta.exists():
        contador += 1
        pasta = destino / f"{PREFIXO_BACKUP}{agora.strftime('%Y%m%d-%H%M%S')}-{contador}"
    pasta.mkdir(parents=True)

    resultado = ResultadoRodada(pasta_backup=str(pasta))
    zip_saida = None
    if config.compressao_zip:
        zip_saida = zipfile.ZipFile(pasta / "backup.zip", "w",
                                    zipfile.ZIP_DEFLATED)

    try:
        for arquivo, relativo in _arquivos_origem(config.origens):
            try:
                hash_atual = sha256_arquivo(arquivo)
                tamanho = arquivo.stat().st_size
                data = datetime.fromtimestamp(
                    arquivo.stat().st_mtime).isoformat(timespec="seconds")
                if anteriores.get(relativo) == hash_atual:
                    # Incremental: igual ao último backup, não recopia.
                    status = "inalterado"
                else:
                    if zip_saida is not None:
                        zip_saida.write(arquivo, relativo)
                    else:
                        alvo = pasta / relativo
                        alvo.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(arquivo, alvo)
                    status = "copiado"
                resultado.itens.append(ItemBackup(
                    origem=str(arquivo), relativo=relativo, tamanho=tamanho,
                    hash=hash_atual, data=data, status=status))
            except OSError as erro:
                resultado.itens.append(ItemBackup(
                    origem=str(arquivo), relativo=relativo, tamanho=0,
                    hash="", data="", status="erro", detalhe=str(erro)))
    finally:
        if zip_saida is not None:
            zip_saida.close()

    # Manifesto: a fonte da verdade para a conferência de integridade.
    manifesto = {
        "autor": "Gabriel Santos",
        "criado_em": agora.isoformat(timespec="seconds"),
        "compressao_zip": bool(config.compressao_zip),
        "arquivos": [vars(item) for item in resultado.itens],
    }
    (pasta / NOME_MANIFESTO).write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")

    resultado.removidos_retencao = aplicar_retencao(
        destino, config.retencao_quantidade, config.retencao_dias, agora)
    return resultado


def verificar_backup(pasta_backup: Path) -> list[dict]:
    """Confere integridade: recalcula o hash e compara com o manifesto.

    Devolve a lista de problemas (arquivo ausente ou corrompido).
    Arquivos "inalterado" moram no backup anterior e são conferidos lá;
    aqui só entram os copiados nesta pasta.
    """
    manifesto = ler_manifesto(pasta_backup)
    problemas = []
    zip_caminho = pasta_backup / "backup.zip"
    for item in manifesto.get("arquivos", []):
        if item["status"] != "copiado":
            continue
        if manifesto.get("compressao_zip"):
            if not zip_caminho.exists():
                problemas.append({"relativo": item["relativo"],
                                  "problema": "ausente"})
                continue
            with zipfile.ZipFile(zip_caminho) as pacote:
                try:
                    conteudo = pacote.read(item["relativo"])
                except KeyError:
                    problemas.append({"relativo": item["relativo"],
                                      "problema": "ausente"})
                    continue
            import hashlib
            hash_atual = hashlib.sha256(conteudo).hexdigest()
        else:
            alvo = pasta_backup / item["relativo"]
            if not alvo.exists():
                problemas.append({"relativo": item["relativo"],
                                  "problema": "ausente"})
                continue
            hash_atual = sha256_arquivo(alvo)
        if hash_atual != item["hash"]:
            problemas.append({"relativo": item["relativo"],
                              "problema": "corrompido"})
    return problemas


def verificar_ultimo(config) -> tuple[Path | None, list[dict]]:
    """Verifica o backup mais recente do destino configurado."""
    backups = listar_backups(Path(config.destino))
    if not backups:
        return None, [{"relativo": "", "problema": "nenhum backup encontrado"}]
    ultimo = backups[-1]
    return ultimo, verificar_backup(ultimo)


def aplicar_retencao(destino: Path, quantidade: int, dias: int,
                     agora: datetime | None = None) -> list[str]:
    """Apaga backups antigos pela regra, nunca o mais recente.

    Um backup sai se estiver além da quantidade mantida OU mais velho
    que o limite de dias — exceto o mais recente, que sempre fica.
    """
    agora = agora or datetime.now()
    backups = listar_backups(destino)
    if len(backups) <= 1:
        return []
    removidos = []
    limite_data = agora - timedelta(days=dias) if dias > 0 else None
    for indice, pasta in enumerate(backups[:-1]):  # o último nunca sai
        posicao_do_fim = len(backups) - indice
        alem_da_quantidade = posicao_do_fim > quantidade
        velho_demais = False
        if limite_data is not None:
            manifesto = ler_manifesto(pasta)
            criado = manifesto.get("criado_em", "")
            try:
                velho_demais = datetime.fromisoformat(criado) < limite_data
            except ValueError:
                velho_demais = False
        if alem_da_quantidade or velho_demais:
            shutil.rmtree(pasta, ignore_errors=True)
            removidos.append(str(pasta))
    return removidos
