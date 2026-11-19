"""
TELA DO SIMULADOR - Controle de Nivel de Agua.

    [painel de botoes] --%IX--> [ CLP simulado: Ladder 14 linhas ] --%QX0.0--> BOMBA --> reservatorio
                                        ^   |                                                 |
           comandos %QX1.x, SP %QW      |   |  leitura de todas as tags        NIVEL_RAW %IW0 |
                                        |   v                                                 |
                              [ esta tela (IHM) ] <-------------------------------------------+

A tela NUNCA liga a bomba: ela so aperta botoes, envia comandos/setpoints e mostra o estado.
Quem decide e o Ladder (src/clp/ladder.py, igual ao CLP_Nivel_Agua/plc.xml).
"""
import threading
import time
import tkinter as tk
from collections import deque
from datetime import datetime
from tkinter import messagebox, ttk

from src.clp import ladder
from src.clp.simulado import ClpSimulado
from src.config import ESCALA_SENSOR, JANELA_GRAFICO, PERIODO_TELA
from src.extras.calibracao import pct, raw_de_pct
from src.interface.desenho import desenhar_grafico, desenhar_tanque
from src.interface.estilo import COR, aplicar_estilos
from src.interface.painel_controles import PainelControles, PainelSaidas
from src.interface.painel_rastreio import PainelRastreio, onde_atua
from src.tags import TAG, TAGS


class Supervisorio(tk.Tk):
    def __init__(self, registrar=False):
        super().__init__()
        self.registrar = registrar
        self.title("Simulador - CLP Controle de Nivel de Agua")
        self.configure(bg=COR["fundo"])
        self.minsize(1280, 720)
        try:
            self.state("zoomed")        # abre maximizada (Windows)
        except tk.TclError:
            pass
        self.cfg = ESCALA_SENSOR
        self.clp, self.estado, self.anterior, self.registro = None, None, None, None
        self.rodando = False
        self.hist = deque()
        self._montar()
        self.after(200, self.iniciar_clp)

    # ================================================================== tela
    def _montar(self):
        aplicar_estilos(self)
        topo = ttk.Frame(self, padding=(12, 8))
        topo.pack(fill="x")
        ttk.Label(topo, text="Controle de Nivel de Agua — Simulador do CLP", style="H.TLabel").pack(side="left")
        self.lbl_con = ttk.Label(topo, text="Parado", foreground=COR["alarme"])
        self.lbl_con.pack(side="right")

        corpo = ttk.Frame(self, padding=(12, 0, 12, 10))
        corpo.pack(fill="both", expand=True)
        corpo.columnconfigure(1, weight=1)
        corpo.rowconfigure(0, weight=1)

        # ---- esquerda: processo + saidas
        esq = ttk.Frame(corpo, style="P.TFrame", padding=10)
        esq.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        ttk.Label(esq, text="Reservatorio", style="T.TLabel").pack(anchor="w")
        self.cv_tanque = tk.Canvas(esq, width=220, height=225, bg=COR["painel"], highlightthickness=0)
        self.cv_tanque.pack()
        self.lbl_nivel = ttk.Label(esq, text="-- %", style="P.TLabel", font=("Segoe UI", 15, "bold"))
        self.lbl_nivel.pack()
        self.lbl_raw = ttk.Label(esq, text="NIVEL_RAW (%IW0) = --", style="End.TLabel")
        self.lbl_raw.pack()
        self.saidas = PainelSaidas(esq, self.destacar)
        self.saidas.pack(fill="x")

        # ---- centro: Ladder ao vivo + eventos/grafico
        centro = ttk.Frame(corpo)
        centro.grid(row=0, column=1, sticky="nsew")
        centro.rowconfigure(0, weight=1)
        centro.columnconfigure(0, weight=1)
        self.rastreio = PainelRastreio(centro)
        self.rastreio.grid(row=0, column=0, sticky="nsew")
        baixo = ttk.Frame(centro, style="P.TFrame", padding=(10, 6))
        baixo.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        baixo.columnconfigure(0, weight=3)
        baixo.columnconfigure(1, weight=2)
        ttk.Label(baixo, text="Eventos (o que mudou e qual linha escreveu)", style="T.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(baixo, text=f"Nivel x tempo ({JANELA_GRAFICO} s, faixa azul = BOMBA)", style="T.TLabel").grid(row=0, column=1, sticky="w")
        self.txt_ev = tk.Text(baixo, height=7, font=("Consolas", 8), bg="#fbfcfd", relief="flat", wrap="none")
        self.txt_ev.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.cv_graf = tk.Canvas(baixo, height=140, bg=COR["painel"], highlightthickness=0)
        self.cv_graf.grid(row=1, column=1, sticky="nsew")

        # ---- direita: controles
        self.controles = PainelControles(corpo, self.entrada, self.comando,
                                         self.enviar_setpoints, self.falha_processo, self.destacar)
        self.controles.grid(row=0, column=2, sticky="ns", padx=(8, 0))

        rod = ttk.Frame(self, padding=(12, 0, 12, 6))
        rod.pack(fill="x")
        self.lbl_rodape = ttk.Label(rod, foreground=COR["suave"], font=("Segoe UI", 8))
        self.lbl_rodape.pack(side="left")
        desenhar_tanque(self.cv_tanque, self.cfg, None)
        self.protocol("WM_DELETE_WINDOW", self.sair)

    # ================================================================== CLP simulado
    def iniciar_clp(self):
        self.clp = ClpSimulado(self.cfg["adc_vazio"], self.cfg["adc_cheio"])
        self.clp.conectar()
        if self.registrar:
            from src.extras.registro_csv import RegistroCSV
            self.registro = RegistroCSV()
        self.lbl_rodape.configure(text=f"Registro CSV: {self.registro.nome}" if self.registro else
                                  "Registro CSV desligado (use --registrar)")
        self.rodando = True
        origem = "CLP simulado: Ladder executado em src/clp/simulado.py a cada 50 ms"
        self.lbl_con.configure(text=f"● {origem}", foreground=COR["ok"])
        self.evento(origem)
        threading.Thread(target=self._laco_leitura, daemon=True).start()

    def _laco_leitura(self):
        while self.rodando:
            t0 = time.time()
            self.after(0, self._novo_estado, self.clp.ler())
            time.sleep(max(0.05, PERIODO_TELA - (time.time() - t0)))

    # ================================================================== atualizacao
    def _novo_estado(self, est):
        if not self.rodando:
            return
        self.estado = est
        p = pct(self.cfg, est["NIVEL_RAW"])
        self.hist.append((est.instante, p, est["BOMBA"]))
        while self.hist and est.instante - self.hist[0][0] > JANELA_GRAFICO:
            self.hist.popleft()
        self.lbl_nivel.configure(text=f"{p:5.1f} %")
        self.lbl_raw.configure(text=f"NIVEL_RAW (%IW0) = {est['NIVEL_RAW']}")
        self.rastreio.atualizar(est)
        self.saidas.atualizar(est)
        self.controles.atualizar(est, f"no CLP: SP_MIN={est['SP_MIN']} ({pct(self.cfg, est['SP_MIN']):.0f}%) · "
                                      f"SP_MAX={est['SP_MAX']} ({pct(self.cfg, est['SP_MAX']):.0f}%)")
        self._detectar_mudancas(est)
        if self.registro:
            self.registro.gravar(est, p)
        desenhar_tanque(self.cv_tanque, self.cfg, est)
        desenhar_grafico(self.cv_graf, self.cfg, self.hist, est)

    def _detectar_mudancas(self, est):
        """Registra toda tag BOOL que mudou e QUAL linha do Ladder a escreveu,
        na ordem das linhas (= ordem em que o CLP executou dentro do ciclo)."""
        ant = self.anterior
        self.anterior = est
        if ant is None:
            return
        mudou = [t for t in TAGS if t.tipo == "BOOL" and est[t.nome] != ant[t.nome]
                 and t.area != "di"]          # cliques nos botoes ja sao registrados em entrada()
        primeira_linha = lambda t: min([n for n, _ in ladder.linhas_que_escrevem(t.nome)] or [0])
        for t in sorted(mudou, key=primeira_linha):
            novo = int(est[t.nome])
            if t.papel == "comando":
                origem = "pulso da tela" if novo else f"zerado em {ladder.descrever_escrita(t.nome)}"
            else:
                origem = f"escrito em {ladder.descrever_escrita(t.nome)}"
            self.evento(f"{t.nome:<13} {1 - novo}→{novo}   ({t.endereco}, {origem})")

    def evento(self, txt):
        self.txt_ev.insert("end", f"{datetime.now():%H:%M:%S}  {txt}\n")
        self.txt_ev.see("end")

    def destacar(self, tag):
        self.rastreio.destacar(tag)

    # ================================================================== acoes do usuario
    def entrada(self, tag, valor):
        """Botao/chave do painel -> entrada %IX lida pelo CLP no proximo ciclo."""
        if not self.rodando:
            return
        self.clp.forcar_entrada(tag, valor)
        self.evento(f"VOCE  {tag} = {int(valor)}  ({TAG[tag].endereco}) → {onde_atua(tag)}")

    def comando(self, tag):
        """Pulso em um bit %QX1.x. O proprio Ladder zera o bit (linhas 12-14)."""
        if not self.rodando:
            return
        self.clp.escrever(tag, True)
        self.evento(f"VOCE  {tag} := 1  ({TAG[tag].endereco}) → {onde_atua(tag)}")

    def enviar_setpoints(self, txt_min, txt_max):
        if not self.rodando:
            return
        try:
            pmin, pmax = float(txt_min.replace(",", ".")), float(txt_max.replace(",", "."))
            if not (0 <= pmin < pmax <= 100):
                raise ValueError("Use 0 <= SP_MIN < SP_MAX <= 100 (%)")
            if pmax - pmin < 10:
                raise ValueError("Deixe pelo menos 10 % de diferenca (histerese)")
        except ValueError as e:
            messagebox.showerror("Setpoints", str(e))
            return
        for tag, p in (("SP_MIN", pmin), ("SP_MAX", pmax)):
            raw = raw_de_pct(self.cfg, p)
            self.clp.escrever(tag, raw)
            self.evento(f"VOCE  {tag} := {raw} ({p:.0f}%)  ({TAG[tag].endereco}) → {onde_atua(tag)}")

    def falha_processo(self, ligada):
        if self.rodando:
            self.clp.processo.falha_seco = ligada
            self.evento(f"PROCESSO  falha 'bomba a seco' {'LIGADA' if ligada else 'desligada'} (nao e tag do CLP)")

    def sair(self):
        self.rodando = False
        if self.clp:
            self.clp.fechar()
        if self.registro:
            self.registro.fechar()
        self.destroy()


def iniciar(registrar=False):
    Supervisorio(registrar=registrar).mainloop()
