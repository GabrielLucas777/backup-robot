<div align="center">

# 💾 Backup Robot

### Robô RPA de backup e conferência de integridade

Copia só o que mudou, confere se o backup não corrompeu e apaga
os antigos sozinho — pela interface gráfica ou pela linha de comando.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-GUI-1f6aa5?style=for-the-badge)
![Testes](https://img.shields.io/badge/testes-pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Autor](https://img.shields.io/badge/autor-Gabriel%20Santos-6366F1?style=for-the-badge)

**por Gabriel Santos**

</div>

---

Backup que ninguém confere é só uma cópia torcendo para estar inteira.
Este robô copia, registra o hash de cada arquivo e prova depois que
o backup continua íntegro.

## ✨ O que ele faz

- 🖥️ **Interface gráfica em CustomTkinter** — escolhe as pastas, ajusta a
  retenção e faz backup ou conferência com dois cliques.
- 🤖 **Robô autônomo** — modo `--watch` ou agendamento no Windows rodam
  o backup sozinho, sem supervisão.
- 🔁 **Incremental por hash SHA-256** — arquivo igual não é recopiado;
  só entra na rodada o que é novo ou mudou.
- ✅ **Conferência de integridade** — o `--verify` recalcula o hash de
  tudo no destino e aponta arquivo corrompido ou ausente.
- 📊 **Relatório auditável** — manifesto, CSV e JSON com cada arquivo,
  tamanho, hash e o que aconteceu com ele.
- 🔔 **Notificação opcional** — webhook ou Telegram ao terminar a rodada.

## 🖥️ Interface gráfica

```bash
pip install -r requirements.txt
python app.py
# ou
python -m backup_robot.gui
```

A janela abre em tema escuro, com tudo numa tela só:

| Área da tela | Para que serve |
|---|---|
| **Pastas de origem** | Uma por linha, com botão para adicionar |
| **Pasta de destino** | Onde os backups e relatórios moram |
| **Manter backups / Dias máximos** | Regra de retenção dos backups antigos |
| **Comprimir em ZIP** | Liga/desliga a compressão da rodada |
| **Backup agora** | Roda o backup incremental |
| **Verificar** | Confere a integridade do backup mais recente |
| **Log** | Andamento e resumo de cada rodada |

A interface é só a casca: ela reaproveita a mesma engine, config e
relatório da CLI. O backup roda fora da thread da janela, então a tela
não congela enquanto o robô trabalha.

## 🔄 Como o robô funciona

**Gatilho → Varredura → Cópia incremental → Relatório**

1. **Gatilho** — clique na interface, execução manual, agendamento no
   Windows ou modo `--watch`, que roda em intervalo fixo configurado.
2. **Varredura** — lista os arquivos das pastas de origem e calcula o
   SHA-256 de cada um, comparando com o manifesto do backup anterior.
3. **Cópia incremental** — copia só arquivo novo ou alterado (ou guarda
   a rodada num `backup.zip`, se a compressão estiver ligada) e grava
   o `manifesto.json` com caminho, tamanho, hash e data de cada arquivo.
4. **Retenção e relatório** — apaga os backups além da quantidade ou
   mais velhos que o limite de dias, sem nunca apagar o mais recente,
   e gera relatório CSV e JSON, log estruturado e notificação opcional.

E quando você quiser conferir: o `--verify` recalcula o hash de tudo
que está no destino e aponta arquivo **corrompido** ou **ausente**.

Detalhes de cada módulo em [docs/arquitetura.md](docs/arquitetura.md).

## 📦 Instalação

Requer Python 3.10+. A CLI e o robô usam só a biblioteca padrão;
o CustomTkinter é necessário apenas para a interface gráfica.

```bash
git clone https://github.com/GabrielLucas777/backup-robot.git
cd backup-robot
pip install -r requirements.txt
copy config.example.json config.json
```

Edite o `config.json` com suas pastas de origem e destino.

## ▶️ Uso pela linha de comando

```bash
# Backup agora usando o config.json
python -m backup_robot --config config.json

# Confere a integridade do backup mais recente
python -m backup_robot --config config.json --verify

# Robô em intervalo fixo: backup sozinho a cada ciclo
python -m backup_robot --config config.json --watch
```

## ⚙️ Configuração (`config.json`)

| Campo | O que faz |
|---|---|
| `origens` | Lista de pastas (ou arquivos) para copiar |
| `destino` | Pasta onde ficam os backups e relatórios |
| `retencao_quantidade` | Quantos backups manter |
| `retencao_dias` | Idade máxima de um backup (0 desliga a regra) |
| `compressao_zip` | `true` guarda a rodada num `backup.zip` |
| `intervalo_minutos` | Intervalo do modo `--watch` |
| `notificacao` | Webhook ou Telegram ao terminar (desligado por padrão) |

Na interface gráfica, origens, destino, retenção e compressão vêm da
tela; o restante continua vindo do `config.json`.

## 🗓️ Agendamento no Windows

Para o robô fazer backup todo dia às 22h sem supervisão:

```bat
schtasks /create /tn "Backup Robot" /tr "python -m backup_robot --config C:\caminho\config.json" /sc daily /st 22:00
```

## 🛡️ Segurança

- **Incremental por hash SHA-256**: arquivo igual não é recopiado e
  qualquer alteração é detectada na conferência.
- A retenção **nunca apaga o backup mais recente**, mesmo que ele seja
  o único ou passe do limite de dias.
- Nada é apagado nas pastas de origem; o robô só lê de lá.
- Notificação desligada por padrão; nenhum dado sai da máquina sem você
  configurar um canal.
- Toda execução gera manifesto e relatório auditável em CSV e JSON.

## 🧪 Testes

```bash
pip install -r requirements.txt
python -m pytest tests/ -q
```

Os testes cobrem a engine (backup copia e gera manifesto, incremental
não recopia arquivo igual, `--verify` detecta arquivo corrompido e
ausente, retenção apaga o velho e mantém o recente, backup em ZIP) e
os callbacks da interface, sem precisar de display.

## 🗂️ Estrutura

```
app.py                  ponto de entrada da interface gráfica
backup_robot/
  gui.py        interface CustomTkinter (janela + callbacks testáveis)
  config.py     leitura do config.json
  hashing.py    SHA-256 em blocos
  engine.py     backup incremental, manifesto, verify, retenção
  report.py     relatório CSV/JSON, log e resumo
  scheduler.py  modo --watch
  notify.py     notificação webhook/Telegram
  cli.py        linha de comando
tests/          testes automatizados
docs/           documentação de arquitetura
```

---

<div align="center">

Feito por **Gabriel Santos** · Desenvolvedor Python | Automação & RPA

</div>
