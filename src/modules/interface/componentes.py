"""Componentes visuais reutilizaveis da tela: estilos ttk e lampada de painel."""
import tkinter as tk
from tkinter import ttk

from src.shared.constants import COR


def aplicar_estilos(master):
    st = ttk.Style(master)
    st.theme_use("clam")
    st.configure("TFrame", background=COR["fundo"])
    st.configure("P.TFrame", background=COR["painel"])
    st.configure("TLabel", background=COR["fundo"], foreground=COR["tinta"], font=("Segoe UI", 10))
    st.configure("P.TLabel", background=COR["painel"])
    st.configure("T.TLabel", background=COR["painel"], font=("Segoe UI", 11, "bold"))
    st.configure("H.TLabel", font=("Segoe UI", 15, "bold"))
    st.configure("TButton", font=("Segoe UI", 10), padding=6)
    st.configure("TCheckbutton", background=COR["fundo"])


class Lampada(tk.Canvas):
    """Indicador luminoso estilo painel."""
    def __init__(self, master, texto, cor_on):
        super().__init__(master, width=210, height=26, bg=COR["painel"], highlightthickness=0)
        self.cor_on = cor_on
        self.c = self.create_oval(4, 4, 22, 22, fill=COR["off"], outline=COR["linha"])
        self.create_text(32, 13, text=texto, anchor="w", font=("Segoe UI", 10), fill=COR["tinta"])

    def set(self, on):
        self.itemconfig(self.c, fill=self.cor_on if on else COR["off"])
