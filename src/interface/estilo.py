"""Cores, fontes, estilos ttk e a lampada de painel."""
import tkinter as tk
from tkinter import ttk

COR = {"fundo": "#f4f6f8", "painel": "#ffffff", "tinta": "#1f2933", "suave": "#616e7c",
       "agua": "#3b82c4", "agua2": "#7fb3e0", "ok": "#2f9e44", "alarme": "#d64545",
       "amarelo": "#e0a100", "off": "#cbd2d9", "linha": "#9aa5b1",
       "passa_fg": "#1b7a35", "passa_bg": "#dcf5e3", "bloq_fg": "#9aa5b1",
       "bobina_bg": "#d6e8fa", "destaque": "#ffe066"}

FONTE = ("Segoe UI", 10)
MONO = ("Consolas", 9)


def aplicar_estilos(master):
    st = ttk.Style(master)
    st.theme_use("clam")
    st.configure("TFrame", background=COR["fundo"])
    st.configure("P.TFrame", background=COR["painel"])
    st.configure("TLabel", background=COR["fundo"], foreground=COR["tinta"], font=FONTE)
    st.configure("P.TLabel", background=COR["painel"])
    st.configure("End.TLabel", background=COR["painel"], foreground=COR["suave"], font=("Segoe UI", 8))
    st.configure("T.TLabel", background=COR["painel"], font=("Segoe UI", 11, "bold"))
    st.configure("H.TLabel", font=("Segoe UI", 14, "bold"))
    st.configure("TButton", font=("Segoe UI", 9), padding=2)
    st.configure("TCheckbutton", background=COR["painel"])


class Lampada(tk.Canvas):
    """Indicador luminoso estilo painel."""
    def __init__(self, master, cor_on, tam=16):
        super().__init__(master, width=tam + 4, height=tam + 4, bg=COR["painel"], highlightthickness=0)
        self.cor_on = cor_on
        self.c = self.create_oval(2, 2, tam + 2, tam + 2, fill=COR["off"], outline=COR["linha"])

    def set(self, on):
        self.itemconfig(self.c, fill=self.cor_on if on else COR["off"])
