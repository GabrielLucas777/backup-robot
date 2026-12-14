# Backup Robot

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-GUI-1F6AA5?style=for-the-badge)
![pytest](https://img.shields.io/badge/pytest-testado-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Autor](https://img.shields.io/badge/Autor-Gabriel_Santos-6366F1?style=for-the-badge)

Robô RPA de **backup e conferência de integridade**: copia só o que mudou
(incremental por hash SHA-256), mantém manifesto de cada rodada, confere
se o backup não corrompeu e apaga os antigos pela regra de retenção —
sozinho, agendado, com relatório de tudo.

## Como o robô trabalha

```
gatilho (manual, --watch ou agendador do Windows)
  → varre as pastas de origem e calcula o SHA-256 de cada arquivo
  → compara com o manifesto do backup anterior
  → copia só arquivo novo ou alterado (incremental)
  → grava manifesto.json (caminho, tamanho, hash, data)
  → aplica retenção (quantidade/dias, nunca apaga o mais recente)
  → gera relatório JSON + CSV e log estruturado
  → notifica por webhook/Telegram, se configurado
```

E quando você quiser conferir: `--verify` recalcula o hash de tudo que
está no destino e aponta arquivo **corrompido** ou **ausente**.

## Interface

Janela escura em CustomTkinter, no mesmo padrão do PC_cleaner:

| Elemento | Para quê |
|---|---|
| Pastas de origem | uma por linha, com botão para adicionar |
| Pasta de destino | onde os backups moram |
| Manter backups / Dias máximos | regra de retenção |
| Comprimir em ZIP | liga/desliga a compressão da rodada |
| **Backup agora** | roda o backup incremental |
| **Verificar** | confere a integridade do backup mais recente |
| Log na tela | resumo de cada rodada |

## Instalação

```powershell
git clone https://github.com/GabrielLucas777/backup-robot.git
cd backup-robot
pip install -r requirements.txt
copy config.example.json config.json
```

Edite o `config.json` com suas pastas de origem e destino.

## Uso

Interface gráfica:

```powershell
python app.py
```

Linha de comando:

```powershell
python -m backup_robot --config config.json            # backup agora
python -m backup_robot --config config.json --verify   # confere integridade
python -m backup_robot --config config.json --watch    # roda em intervalo fixo
```

## Configuração (`config.json`)

| Campo | O que faz |
|---|---|
| `origens` | lista de pastas (ou arquivos) para copiar |
| `destino` | pasta onde ficam os backups e relatórios |
| `retencao_quantidade` | quantos backups manter |
| `retencao_dias` | idade máxima de um backup (0 desliga a regra) |
| `compressao_zip` | `true` guarda a rodada num `backup.zip` |
| `intervalo_minutos` | intervalo do modo `--watch` |
| `notificacao` | webhook/Telegram opcionais, desligados por padrão |

## Agendamento no Windows

Backup todo dia às 22h, sem abrir janela:

```powershell
schtasks /create /tn "Backup Robot" /sc daily /st 22:00 ^
  /tr "python -m backup_robot --config C:\backup-robot\config.json"
```

## Segurança

- Incremental por **hash SHA-256**: arquivo igual não é recopiado e
  qualquer alteração é detectada na conferência.
- A retenção **nunca apaga o backup mais recente**.
- Nada é apagado nas pastas de origem; o robô só lê de lá.
- Notificação desligada por padrão; nenhum dado sai da máquina sem você
  configurar um canal.

## Estrutura

```
backup_robot/
  config.py     leitura do config.json
  hashing.py    SHA-256 em blocos
  engine.py     backup incremental, manifesto, verify, retenção
  report.py     relatório JSON/CSV e log estruturado
  scheduler.py  modo --watch
  notify.py     webhook/Telegram opcionais
  cli.py        linha de comando
  gui.py        interface CustomTkinter
tests/          testes pytest com pastas temporárias reais
app.py          abre a interface
```

## Testes

```powershell
python -m pytest tests/ -q
```

8 testes: backup copia e gera manifesto, incremental não recopia igual,
`--verify` detecta arquivo corrompido e ausente, retenção apaga o velho
e mantém o recente (inclusive quando ele é o único), backup em ZIP e os
callbacks da interface.

## Autor

**Gabriel Santos** — desenvolvedor Python focado em automação e RPA.
