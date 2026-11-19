"""
CONTROLES DA TELA - cada linha mostra a TAG do Ladder, o endereco e onde ela atua.

Passar o mouse sobre qualquer linha destaca a tag no painel "Ladder ao vivo".

Quem pode escrever o que:
  * Entradas %IX (botoes/chave): os botoes desta tela fazem o papel do dedo no painel (forcar_entrada).
  * Comandos %QX1.0-1.2 e setpoints %QW3-4: escritos pela tela, como uma IHM faria.
  * Saidas e memorias: so o Ladder escreve; a tela apenas le.
"""
import tkinter as tk
from tkinter import ttk

from src.interface.estilo import COR, Lampada
from src.interface.painel_rastreio import onde_atua
from src.tags import rotulo

COR_LAMPADA = {"BOMBA": COR["agua"], "ALARME": COR["alarme"], "LED_ALARME": COR["alarme"],
               "DEMANDA": COR["agua2"], "NIVEL_BAIXO": COR["amarelo"], "NIVEL_ALTO": COR["amarelo"],
               "LED_MANUAL": COR["amarelo"]}


class LinhaTag(ttk.Frame):
    """[lampada] NOME_DA_TAG            [controle]
                 %IX0.1 · lido em L1, L8                """
    def __init__(self, master, tag, ao_passar, com_lampada=True):
        super().__init__(master, style="P.TFrame")
        self.tag = tag
        self.lamp = Lampada(self, COR_LAMPADA.get(tag, COR["ok"])) if com_lampada else None
        if self.lamp:
            self.lamp.grid(row=0, column=0, rowspan=2, padx=(0, 4))
        ttk.Label(self, text=tag, style="P.TLabel", font=("Consolas", 9, "bold")).grid(row=0, column=1, sticky="w")
        ttk.Label(self, text=f"{rotulo(tag)} · {onde_atua(tag)}", style="End.TLabel",
                  font=("Segoe UI", 7)).grid(row=1, column=1, sticky="w")
        self.columnconfigure(1, weight=1)
        self.ao_passar = ao_passar
        for w in (self, *self.winfo_children()):
            self._ligar_hover(w)

    def _ligar_hover(self, w):
        w.bind("<Enter>", lambda e: self.ao_passar(self.tag), add="+")
        w.bind("<Leave>", lambda e: self.ao_passar(None), add="+")

    def controle(self, widget):
        widget.grid(row=0, column=2, rowspan=2, sticky="e", padx=(6, 0))
        self._ligar_hover(widget)
        return widget

    def set(self, valor):
        if self.lamp:
            self.lamp.set(valor)


class PainelControles(ttk.Frame):
    def __init__(self, master, ao_entrada, ao_comando, ao_setpoints, ao_falha, ao_passar):
        super().__init__(master, style="P.TFrame", padding=10)
        self.linhas = {}
        p = ao_passar

        # ---------------------------------------------------- entradas fisicas %IX
        self._titulo("Painel de botoes (entradas %IX)")
        for tag in ("BT_LIGA", "BT_DESLIGA", "CH_MANUAL", "BT_BOMBA_MAN"):
            ln = self._linha(tag, p)
            if tag == "CH_MANUAL":
                var = tk.BooleanVar(value=False)
                ln.controle(ttk.Checkbutton(ln, text="MANUAL", variable=var,
                                            command=lambda v=var: ao_entrada("CH_MANUAL", v.get())))
            else:
                # pulsador: vale enquanto o mouse estiver apertado (BT_DESLIGA e NF: apertar = 0)
                normal = (tag == "BT_DESLIGA")      # valor em repouso: NF = 1, NA = 0
                b = ln.controle(ttk.Button(ln, text="segure (abre)" if normal else "segure", width=12))
                b.bind("<ButtonPress-1>", lambda e, t=tag, n=normal: ao_entrada(t, not n))
                b.bind("<ButtonRelease-1>", lambda e, t=tag, n=normal: ao_entrada(t, n))

        # ---------------------------------------------------- comandos remotos %QX1.0-1.2
        self._titulo("Comandos da IHM (pulso → %QX1.x)")
        for tag, txt in (("CMD_LIGA_REM", "Ligar"), ("CMD_DESL_REM", "Desligar"), ("CMD_RECONHECE", "Reconhecer")):
            ln = self._linha(tag, p, com_lampada=False)
            ln.controle(ttk.Button(ln, text=txt, width=12, command=lambda t=tag: ao_comando(t)))

        # ---------------------------------------------------- setpoints %QW3 / %QW4
        self._titulo("Setpoints (% → valor bruto → %QW)")
        self.var_sp = {}
        for tag, pad in (("SP_MIN", "25"), ("SP_MAX", "75")):
            ln = self._linha(tag, p, com_lampada=False)
            self.var_sp[tag] = tk.StringVar(value=pad)
            ln.controle(ttk.Entry(ln, textvariable=self.var_sp[tag], width=6))
        fb = ttk.Frame(self, style="P.TFrame")
        fb.pack(fill="x")
        ttk.Button(fb, text="Enviar setpoints", command=lambda: ao_setpoints(
            self.var_sp["SP_MIN"].get(), self.var_sp["SP_MAX"].get())).pack(side="left")
        self.lbl_sp = ttk.Label(fb, text="", style="End.TLabel")
        self.lbl_sp.pack(side="left", padx=6)

        # ---------------------------------------------------- processo (so simulacao)
        self._titulo("Processo simulado (fora do CLP)")
        self.var_falha = tk.BooleanVar(value=False)
        ttk.Checkbutton(self, text="Falha: bomba gira a seco (nao entra agua)", variable=self.var_falha,
                        command=lambda: ao_falha(self.var_falha.get())).pack(anchor="w")

    def _titulo(self, txt):
        ttk.Label(self, text=txt, style="T.TLabel").pack(anchor="w", pady=(6, 0))

    def _linha(self, tag, ao_passar, com_lampada=True):
        ln = LinhaTag(self, tag, ao_passar, com_lampada)
        ln.pack(fill="x")
        self.linhas[tag] = ln
        return ln

    def atualizar(self, estado, texto_sp):
        for tag, ln in self.linhas.items():
            ln.set(estado[tag])
        self.lbl_sp.configure(text=texto_sp)


class PainelSaidas(ttk.Frame):
    """Lampadas das saidas fisicas %QX0.x e das memorias %QX1.3-1.7 (so leitura)."""
    def __init__(self, master, ao_passar):
        super().__init__(master, style="P.TFrame")
        self.linhas = {}
        for titulo, tags in (("Saidas (%QX0.x)", ("BOMBA", "LED_SISTEMA", "LED_ALARME", "LED_MANUAL")),
                             ("Memorias do Ladder (%QX1.3–1.7)",
                              ("SISTEMA_ON", "DEMANDA", "ALARME", "NIVEL_BAIXO", "NIVEL_ALTO"))):
            ttk.Label(self, text=titulo, style="T.TLabel").pack(anchor="w", pady=(6, 0))
            for tag in tags:
                ln = LinhaTag(self, tag, ao_passar)
                ln.pack(fill="x")
                self.linhas[tag] = ln

    def atualizar(self, estado):
        for tag, ln in self.linhas.items():
            ln.set(estado[tag])
