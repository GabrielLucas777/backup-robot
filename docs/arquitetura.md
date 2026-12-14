# Arquitetura do Backup Robot

Autor: Gabriel Santos

## Fluxo

1. **Gatilho** — botão na GUI, CLI manual, modo `--watch` em intervalo
   fixo ou Agendador de Tarefas do Windows (`schtasks`).
2. **Varredura** — `engine._arquivos_origem` lista os arquivos das
   origens com caminho relativo único (nome da pasta de origem na frente).
3. **Decisão incremental** — SHA-256 de cada arquivo comparado com o
   manifesto do backup mais recente: igual vira `inalterado`, diferente
   ou novo é copiado (ou entra no `backup.zip`).
4. **Manifesto** — `manifesto.json` na pasta da rodada com caminho,
   tamanho, hash, data e status de cada arquivo.
5. **Retenção** — backups além da quantidade ou mais velhos que o limite
   de dias são apagados; o mais recente nunca sai.
6. **Relatório** — JSON + CSV em `destino/relatorios/`, log estruturado
   e notificação opcional.

## Conferência de integridade

`verificar_backup` recalcula o SHA-256 dos arquivos copiados na pasta
(ou dentro do ZIP) e compara com o manifesto, reportando `corrompido`
ou `ausente`. Arquivos `inalterado` moram no backup anterior e são
conferidos na rodada deles.

## Módulos

| Módulo | Responsabilidade |
|---|---|
| `config.py` | `config.json` com padrões seguros e validação |
| `hashing.py` | SHA-256 em blocos de 1 MB |
| `engine.py` | backup, manifesto, verify, retenção |
| `report.py` | relatórios JSON/CSV, log, resumo |
| `scheduler.py` | laço do `--watch` |
| `notify.py` | webhook/Telegram via `urllib`, sem dependência |
| `cli.py` | argumentos e orquestração da rodada |
| `gui.py` | CustomTkinter; callbacks puros testáveis sem display |
