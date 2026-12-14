"""Interface gráfica em CustomTkinter do Backup Robot.

Janela escura no padrão do PC_cleaner: seleção de origem/destino,
botões Backup agora e Verificar, resumo e log na tela.
Callbacks puros separados da janela para poder testar sem display.

Autor: Gabriel Santos
"""

from __future__ import annotations

import threading
from pathlib import Path

from .config import Config, carregar_config
from .engine import executar_backup, verificar_ultimo
from .report import gerar_relatorios, resumo_texto


# --- Callbacks puros (testáveis sem abrir janela) -------------------------

def montar_config(origens_texto: str, destino: str, quantidade: str,
                  dias: str, zip_ligado: bool) -> Config:
    """Monta a Config a partir dos campos da tela, validando os números."""
    origens = [linha.strip() for linha in origens_texto.splitlines()
               if linha.strip()]
    if not origens:
        raise ValueError("Informe ao menos uma pasta de origem.")
    if not destino.strip():
        raise ValueError("Informe a pasta de destino.")
    try:
        qtd = int(quantidade)
        limite_dias = int(dias)
    except ValueError:
        raise ValueError("Retenção precisa ser número inteiro.") from None
    config = Config(origens=origens, destino=destino.strip(),
                    retencao_quantidade=qtd, retencao_dias=limite_dias,
                    compressao_zip=bool(zip_ligado))
    config.validar()
    return config


def rodar_backup(config: Config) -> str:
    """Executa o backup e devolve o resumo com os relatórios gerados."""
    resultado = executar_backup(config)
    caminho_json, caminho_csv = gerar_relatorios(
        resultado, Path(config.destino) / "relatorios")
    return (resumo_texto(resultado)
            + f"\nRelatórios: {caminho_json} | {caminho_csv}")


def rodar_verificacao(config: Config) -> str:
    """Confere o backup mais recente e devolve o resultado em texto."""
    pasta, problemas = verificar_ultimo(config)
    if not problemas:
        return f"Integridade OK: {pasta}"
    linhas = [f"Problemas em {pasta}:"]
    linhas += [f"  - {p['relativo']}: {p['problema']}" for p in problemas]
    return "\n".join(linhas)


# --- Janela ---------------------------------------------------------------

def main() -> None:
    """Abre a janela do Backup Robot."""
    import customtkinter as ctk
    from tkinter import filedialog, messagebox

    ctk.set_appearance_mode("dark")
    janela = ctk.CTk()
    janela.title("Backup Robot — Gabriel Santos")
    janela.geometry("720x640")

    ctk.CTkLabel(janela, text="Backup Robot",
                 font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(16, 2))
    ctk.CTkLabel(janela, text="Backup incremental com conferência por hash "
                              "SHA-256 · Gabriel Santos").pack(pady=(0, 12))

    # Origens: uma pasta por linha, com botão para adicionar.
    ctk.CTkLabel(janela, text="Pastas de origem (uma por linha):").pack(
        anchor="w", padx=20)
    campo_origens = ctk.CTkTextbox(janela, height=70)
    campo_origens.pack(fill="x", padx=20, pady=(2, 6))

    def adicionar_origem():
        pasta = filedialog.askdirectory(title="Escolher pasta de origem")
        if pasta:
            campo_origens.insert("end", pasta + "\n")

    ctk.CTkButton(janela, text="Adicionar pasta de origem",
                  command=adicionar_origem).pack(padx=20, anchor="w")

    # Destino.
    ctk.CTkLabel(janela, text="Pasta de destino:").pack(
        anchor="w", padx=20, pady=(10, 0))
    linha_destino = ctk.CTkFrame(janela, fg_color="transparent")
    linha_destino.pack(fill="x", padx=20, pady=(2, 6))
    campo_destino = ctk.CTkEntry(linha_destino)
    campo_destino.pack(side="left", fill="x", expand=True)

    def escolher_destino():
        pasta = filedialog.askdirectory(title="Escolher pasta de destino")
        if pasta:
            campo_destino.delete(0, "end")
            campo_destino.insert(0, pasta)

    ctk.CTkButton(linha_destino, text="Escolher",
                  command=escolher_destino).pack(side="left", padx=(8, 0))

    # Retenção e compressão.
    linha_opcoes = ctk.CTkFrame(janela, fg_color="transparent")
    linha_opcoes.pack(fill="x", padx=20, pady=6)
    ctk.CTkLabel(linha_opcoes, text="Manter backups:").pack(side="left")
    campo_qtd = ctk.CTkEntry(linha_opcoes, width=60)
    campo_qtd.insert(0, "5")
    campo_qtd.pack(side="left", padx=(6, 14))
    ctk.CTkLabel(linha_opcoes, text="Dias máximos:").pack(side="left")
    campo_dias = ctk.CTkEntry(linha_opcoes, width=60)
    campo_dias.insert(0, "30")
    campo_dias.pack(side="left", padx=(6, 14))
    check_zip = ctk.CTkCheckBox(linha_opcoes, text="Comprimir em ZIP")
    check_zip.pack(side="left")

    # Log/resumo.
    area_log = ctk.CTkTextbox(janela, height=180)
    area_log.pack(fill="both", expand=True, padx=20, pady=10)

    def registrar(texto: str) -> None:
        area_log.insert("end", texto + "\n\n")
        area_log.see("end")

    def config_da_tela() -> Config:
        return montar_config(campo_origens.get("1.0", "end"),
                             campo_destino.get(), campo_qtd.get(),
                             campo_dias.get(), bool(check_zip.get()))

    def em_thread(funcao) -> None:
        # Backup roda fora da thread da tela para não congelar a janela.
        def alvo():
            try:
                texto = funcao()
            except Exception as erro:
                texto = f"Erro: {erro}"
            janela.after(0, registrar, texto)
        threading.Thread(target=alvo, daemon=True).start()

    def ao_clicar_backup():
        try:
            config = config_da_tela()
        except ValueError as erro:
            messagebox.showerror("Backup Robot", str(erro))
            return
        registrar("Rodando backup...")
        em_thread(lambda: rodar_backup(config))

    def ao_clicar_verificar():
        try:
            config = config_da_tela()
        except ValueError as erro:
            messagebox.showerror("Backup Robot", str(erro))
            return
        registrar("Verificando integridade...")
        em_thread(lambda: rodar_verificacao(config))

    linha_botoes = ctk.CTkFrame(janela, fg_color="transparent")
    linha_botoes.pack(pady=(0, 16))
    ctk.CTkButton(linha_botoes, text="Backup agora",
                  command=ao_clicar_backup).pack(side="left", padx=6)
    ctk.CTkButton(linha_botoes, text="Verificar",
                  command=ao_clicar_verificar).pack(side="left", padx=6)

    # Pré-preenche a partir do config.json, se existir.
    try:
        config = carregar_config("config.json")
        if config.origens:
            campo_origens.insert("end", "\n".join(config.origens) + "\n")
        if config.destino:
            campo_destino.insert(0, config.destino)
    except Exception:
        pass

    janela.mainloop()


if __name__ == "__main__":
    main()
