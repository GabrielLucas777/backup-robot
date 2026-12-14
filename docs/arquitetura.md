# Arquitetura do Backup Robot

Autor: Gabriel Santos

O Backup Robot é um robô RPA de backup e conferência de integridade
em Python. A regra de ouro do projeto: **uma lógica só, duas cascas** —
a interface gráfica (CustomTkinter) e a linha de comando chamam
exatamente a mesma engine, config e relatório. Nada de regra duplicada
na tela.

## Fluxo do robô

```
Gatilho ──► Varredura ──► Cópia ──────► Relatório
   │           │            │             │
 clique,    SHA-256 de   só novo ou    manifesto,
 agenda,    cada arquivo alterado,     CSV + JSON,
 --watch    vs manifesto retenção      notificação
```

1. **Gatilho** — quem manda rodar: botão na interface, comando manual,
   Agendador de Tarefas do Windows ou o modo `--watch`
   (`scheduler.py`), que repete a rodada em intervalo fixo.
2. **Varredura** — `engine.py` lista os arquivos das origens com
   caminho relativo único (nome da pasta de origem na frente) e calcula
   o SHA-256 de cada um, comparando com o manifesto do backup mais
   recente: igual vira `inalterado`, diferente ou novo entra na rodada.
3. **Cópia** — só o arquivo novo ou alterado é copiado (ou entra no
   `backup.zip`, com a compressão ligada). A retenção apaga os backups
   além da quantidade ou mais velhos que o limite de dias, sem nunca
   apagar o mais recente. Nada é apagado nas pastas de origem.
4. **Relatório** — `manifesto.json` na pasta da rodada com caminho,
   tamanho, hash, data e status de cada arquivo; `report.py` grava CSV
   e JSON auditáveis e monta o resumo; `notify.py` avisa por
   webhook/Telegram se estiver ativo.

## Conferência de integridade

`verificar_backup` recalcula o SHA-256 dos arquivos copiados na pasta
(ou dentro do ZIP) e compara com o manifesto, reportando `corrompido`
ou `ausente`. Arquivos `inalterado` moram no backup anterior e são
conferidos na rodada deles.

## Módulos

| Módulo | Responsabilidade |
|---|---|
| `backup_robot/gui.py` | Janela CustomTkinter e callbacks testáveis |
| `backup_robot/cli.py` | Argumentos e rodada pela linha de comando |
| `backup_robot/config.py` | Leitura do `config.json` sobre padrões seguros |
| `backup_robot/hashing.py` | SHA-256 em blocos de 1 MB |
| `backup_robot/engine.py` | Backup incremental, manifesto, verify, retenção |
| `backup_robot/report.py` | Relatório CSV/JSON, log e resumo legível |
| `backup_robot/scheduler.py` | Modo `--watch` em intervalo fixo |
| `backup_robot/notify.py` | Notificação webhook/Telegram (opcional) |
| `app.py` | Atalho para abrir a interface (`python app.py`) |

## Interface gráfica

A janela (`gui.py`) é dividida em duas partes de propósito:

- **Callbacks puros** — não conhecem widget nenhum. Recebem o que foi
  preenchido na tela (origens, destino, retenção e compressão), montam
  a `Config` sobre a base do `config.json` e chamam a engine. São
  testados em `tests/test_backup_robot.py` sem display.
- **Janela** — importa o CustomTkinter só na hora de abrir, então o
  módulo importa mesmo sem a biblioteca instalada. O backup roda fora
  da thread da janela, para a tela não congelar enquanto o robô
  trabalha.
