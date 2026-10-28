"""
SUPERVISORIO (IHM/SCADA didatico) - Controle de Nivel de Agua
Faculdade Martha Falcao - Engenharia de Computacao - Disciplina de CLP

Arquitetura:
    Sensor/botoes -> [ARDUINO UNO = CLP, programa em LADDER] -> LED da bomba (D7)
                                   |
                         Modbus RTU (USB, 115200)
                                   |
                     [PYTHON = supervisorio, esta tela]

O Python NAO controla a bomba diretamente: ele mostra o processo, registra os
dados e envia comandos/setpoints. A decisao de ligar/desligar e do Ladder.
"""
import threading
import time
import tkinter as tk
from collections import deque
from datetime import datetime
from tkinter import ttk, messagebox

from src.modules.calibracao.main import pct, raw_de_pct
from src.modules.interface.componentes import Lampada, aplicar_estilos
from src.modules.interface.desenho import desenhar_grafico, desenhar_tanque
from src.modules.modbus.main import ClpModbus, listar_portas
from src.modules.registro_csv.main import RegistroCSV
from src.modules.simulador.main import ClpSimulado
from src.shared.config import carregar_cfg, salvar_cfg
from src.shared.constants import (
    COIL_CMD_DESLIGA, COIL_CMD_LIGA, COIL_CMD_RECONHECE, COR, JANELA_GRAFICO, PERIODO,
)
from src.shared.estado import EstadoCLP


class Supervisorio(tk.Tk):
    def __init__(self, simular=False):
        super().__init__()
        self.title("Supervisorio - CLP Controle de Nivel de Agua")
        self.configure(bg=COR["fundo"])
        self.minsize(1100, 680)
        self.cfg = carregar_cfg()
        self.clp = None
        self.estado = None
        self.rodando = False
        self.hist = deque()           # (t, %nivel, bomba)
        self.ultimo = None
        self.registro = None
        self._montar()
        if simular:
            self.var_sim.set(True)
            self.after(300, self.conectar)

    # ------------------------------------------------------------------ UI
    def _montar(self):
        aplicar_estilos(self)

        topo = ttk.Frame(self, padding=(12, 10))
        topo.pack(fill="x")
        ttk.Label(topo, text="Controle de Nivel de Agua - Supervisorio", style="H.TLabel").pack(side="left")
        self.lbl_con = ttk.Label(topo, text="Desconectado", foreground=COR["alarme"])
        self.lbl_con.pack(side="right")

        con = ttk.Frame(self, padding=(12, 0))
        con.pack(fill="x")
        ttk.Label(con, text="Porta:").pack(side="left")
        self.var_porta = tk.StringVar(value=self.cfg["porta"])
        self.cb_porta = ttk.Combobox(con, textvariable=self.var_porta, width=16, values=listar_portas())
        self.cb_porta.pack(side="left", padx=4)
        ttk.Button(con, text="Atualizar", command=lambda: self.cb_porta.configure(values=listar_portas())).pack(side="left")
        ttk.Label(con, text="  Slave ID:").pack(side="left")
        self.var_slave = tk.IntVar(value=self.cfg["slave_id"])
        ttk.Spinbox(con, from_=0, to=247, width=5, textvariable=self.var_slave).pack(side="left", padx=4)
        self.var_sim = tk.BooleanVar(value=False)
        ttk.Checkbutton(con, text="Modo simulacao (sem Arduino)", variable=self.var_sim).pack(side="left", padx=10)
        self.bt_con = ttk.Button(con, text="Conectar", command=self.alternar_conexao)
        self.bt_con.pack(side="left")

        corpo = ttk.Frame(self, padding=12)
        corpo.pack(fill="both", expand=True)
        corpo.columnconfigure(1, weight=1)
        corpo.rowconfigure(0, weight=1)

        # --- Reservatorio
        p1 = ttk.Frame(corpo, style="P.TFrame", padding=12)
        p1.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        ttk.Label(p1, text="Reservatorio", style="T.TLabel").pack(anchor="w")
        self.cv_tanque = tk.Canvas(p1, width=250, height=330, bg=COR["painel"], highlightthickness=0)
        self.cv_tanque.pack(pady=6)
        self.lbl_nivel = ttk.Label(p1, text="-- %", style="P.TLabel", font=("Segoe UI", 22, "bold"))
        self.lbl_nivel.pack()
        self.lbl_raw = ttk.Label(p1, text="A0: --", style="P.TLabel", foreground=COR["suave"])
        self.lbl_raw.pack()

        # --- Centro: grafico + eventos
        p2 = ttk.Frame(corpo, style="P.TFrame", padding=12)
        p2.grid(row=0, column=1, sticky="nsew")
        ttk.Label(p2, text="Nivel x tempo (faixa azul = bomba ligada)", style="T.TLabel").pack(anchor="w")
        self.cv_graf = tk.Canvas(p2, height=280, bg=COR["painel"], highlightthickness=0)
        self.cv_graf.pack(fill="both", expand=True, pady=6)
        ttk.Label(p2, text="Eventos", style="T.TLabel").pack(anchor="w")
        self.txt_ev = tk.Text(p2, height=8, font=("Consolas", 9), bg="#fbfcfd", relief="flat")
        self.txt_ev.pack(fill="x")

        # --- Direita: estados + comandos
        p3 = ttk.Frame(corpo, style="P.TFrame", padding=12)
        p3.grid(row=0, column=2, sticky="ns", padx=(10, 0))
        ttk.Label(p3, text="Estado do CLP (Ladder)", style="T.TLabel").pack(anchor="w")
        self.lamp = {}
        for chave, txt, cor in [("sistema_on", "Sistema ligado", COR["ok"]), ("bomba", "Bomba (saida D7)", COR["agua"]),
                                ("demanda", "Demanda (histerese)", COR["agua2"]), ("nivel_baixo", "Nivel <= minimo", COR["amarelo"]),
                                ("nivel_alto", "Nivel >= maximo", COR["amarelo"]), ("manual", "Modo MANUAL", COR["amarelo"]),
                                ("alarme", "ALARME bomba a seco", COR["alarme"])]:
            self.lamp[chave] = Lampada(p3, txt, cor)
            self.lamp[chave].pack(anchor="w")
        ttk.Label(p3, text="Entradas fisicas", style="T.TLabel").pack(anchor="w", pady=(10, 0))
        for chave, txt in [("bt_liga", "D2 Botao LIGA"), ("bt_desliga_nf", "D3 DESLIGA (NF)"),
                           ("bt_bomba_man", "D5 Botao bomba manual")]:
            self.lamp[chave] = Lampada(p3, txt, COR["ok"])
            self.lamp[chave].pack(anchor="w")

        ttk.Label(p3, text="Comandos remotos", style="T.TLabel").pack(anchor="w", pady=(10, 2))
        fb = ttk.Frame(p3, style="P.TFrame")
        fb.pack(fill="x")
        ttk.Button(fb, text="Ligar", command=lambda: self.comando(COIL_CMD_LIGA, "LIGAR")).pack(side="left", expand=True, fill="x")
        ttk.Button(fb, text="Desligar", command=lambda: self.comando(COIL_CMD_DESLIGA, "DESLIGAR")).pack(side="left", expand=True, fill="x", padx=4)
        ttk.Button(p3, text="Reconhecer alarme", command=lambda: self.comando(COIL_CMD_RECONHECE, "RECONHECER")).pack(fill="x", pady=4)

        ttk.Label(p3, text="Setpoints (% do reservatorio)", style="T.TLabel").pack(anchor="w", pady=(8, 2))
        fs = ttk.Frame(p3, style="P.TFrame")
        fs.pack(fill="x")
        self.var_spmin, self.var_spmax = tk.StringVar(value="25"), tk.StringVar(value="75")
        ttk.Label(fs, text="Liga em", style="P.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Entry(fs, textvariable=self.var_spmin, width=6).grid(row=0, column=1)
        ttk.Label(fs, text="Desliga em", style="P.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Entry(fs, textvariable=self.var_spmax, width=6).grid(row=1, column=1)
        ttk.Button(fs, text="Enviar", command=self.enviar_sp).grid(row=0, column=2, rowspan=2, padx=6, sticky="ns")
        self.lbl_sp = ttk.Label(p3, text="No CLP: --", style="P.TLabel", foreground=COR["suave"])
        self.lbl_sp.pack(anchor="w")

        ttk.Label(p3, text="Calibracao do sensor", style="T.TLabel").pack(anchor="w", pady=(8, 2))
        fc = ttk.Frame(p3, style="P.TFrame")
        fc.pack(fill="x")
        ttk.Button(fc, text="Marcar VAZIO", command=lambda: self.calibrar("adc_vazio")).pack(side="left", expand=True, fill="x")
        ttk.Button(fc, text="Marcar CHEIO", command=lambda: self.calibrar("adc_cheio")).pack(side="left", expand=True, fill="x", padx=4)
        self.lbl_cal = ttk.Label(p3, style="P.TLabel", foreground=COR["suave"])
        self.lbl_cal.pack(anchor="w")
        self._atualiza_lbl_cal()

        rod = ttk.Frame(self, padding=(12, 0, 12, 8))
        rod.pack(fill="x")
        self.lbl_log = ttk.Label(rod, text="Registro CSV: --", foreground=COR["suave"])
        self.lbl_log.pack(side="left")
        desenhar_tanque(self.cv_tanque, self.cfg, None)
        self.protocol("WM_DELETE_WINDOW", self.sair)

    def _atualiza_lbl_cal(self):
        self.lbl_cal.configure(text=f"A0 vazio = {self.cfg['adc_vazio']} | cheio = {self.cfg['adc_cheio']}")

    # --------------------------------------------------------------- conexao
    def alternar_conexao(self):
        if self.rodando:
            self.desconectar()
        else:
            self.conectar()

    def conectar(self):
        try:
            if self.var_sim.get():
                self.clp = ClpSimulado(self.cfg["adc_vazio"], self.cfg["adc_cheio"])
                origem = "SIMULACAO"
            else:
                porta = self.var_porta.get().strip()
                if not porta:
                    messagebox.showwarning("Porta", "Escolha a porta serial do Arduino.")
                    return
                self.cfg["porta"], self.cfg["slave_id"] = porta, int(self.var_slave.get())
                salvar_cfg(self.cfg)
                self.lbl_con.configure(text="Conectando (o Arduino reinicia ao abrir a porta)...", foreground=COR["amarelo"])
                self.update()
                self.clp = ClpModbus(porta, self.cfg["baud"], self.cfg["slave_id"])
                self.clp.conectar()
                origem = f"{porta} - Modbus RTU, ID {self.cfg['slave_id']}"
        except Exception as e:
            self.lbl_con.configure(text="Desconectado", foreground=COR["alarme"])
            messagebox.showerror("Falha na conexao", f"{e}\n\nConfira: porta correta, OpenPLC fechado, Arduino gravado com "
                                 "Modbus RTU habilitado, baud 115200 e Slave ID 1.")
            self.clp = None
            return
        self.registro = RegistroCSV()
        self.lbl_log.configure(text=f"Registro CSV: {self.registro.nome}")
        self.rodando = True
        self.bt_con.configure(text="Desconectar")
        self.lbl_con.configure(text=f"Conectado: {origem}", foreground=COR["ok"])
        self.evento(f"Conectado ({origem})")
        threading.Thread(target=self._laco, daemon=True).start()

    def desconectar(self):
        self.rodando = False
        time.sleep(PERIODO)
        if self.clp:
            self.clp.fechar()
        self.clp = None
        if self.registro:
            self.registro.fechar()
            self.registro = None
        self.bt_con.configure(text="Conectar")
        self.lbl_con.configure(text="Desconectado", foreground=COR["alarme"])
        self.evento("Desconectado")

    def _laco(self):
        falhas = 0
        while self.rodando:
            t0 = time.time()
            try:
                est = self.clp.ler()
                falhas = 0
                self.after(0, self._novo_estado, est)
            except Exception as e:
                falhas += 1
                if falhas == 3:
                    self.after(0, self.evento, f"Sem resposta do CLP: {e}")
                    self.after(0, lambda: self.lbl_con.configure(text="Sem comunicacao", foreground=COR["alarme"]))
            time.sleep(max(0.05, PERIODO - (time.time() - t0)))

    # ----------------------------------------------------------- atualizacao
    def _novo_estado(self, est: EstadoCLP):
        if not self.rodando:
            return
        self.estado = est
        p = pct(self.cfg, est.nivel_raw)
        self.hist.append((est.instante, p, est.bomba))
        while self.hist and est.instante - self.hist[0][0] > JANELA_GRAFICO:
            self.hist.popleft()
        self.lbl_nivel.configure(text=f"{p:5.1f} %")
        self.lbl_raw.configure(text=f"A0 = {est.adc} (ADC)  |  %IW0 = {est.nivel_raw}")
        for k, lamp in self.lamp.items():
            lamp.set(getattr(est, k))
        self.lbl_sp.configure(text=f"No CLP: liga {pct(self.cfg, est.sp_min):.0f}% ({est.sp_min}) | "
                                   f"desliga {pct(self.cfg, est.sp_max):.0f}% ({est.sp_max})")
        self._detecta_eventos(est, p)
        if self.registro:
            self.registro.gravar(est, p)
        desenhar_tanque(self.cv_tanque, self.cfg, est)
        desenhar_grafico(self.cv_graf, self.cfg, self.hist, est)

    def _detecta_eventos(self, est, p):
        u = self.ultimo
        if u is not None:
            for campo, on, off in [("bomba", "Bomba LIGOU", "Bomba DESLIGOU"),
                                   ("sistema_on", "Sistema LIGADO", "Sistema DESLIGADO"),
                                   ("alarme", "ALARME: bomba ligada > 60 s sem encher", "Alarme rearmado"),
                                   ("manual", "Modo MANUAL", "Modo AUTOMATICO")]:
                if getattr(est, campo) != getattr(u, campo):
                    self.evento(f"{on if getattr(est, campo) else off}  (nivel {p:.1f} %)")
        self.ultimo = est

    def evento(self, txt):
        self.txt_ev.insert("end", f"{datetime.now():%H:%M:%S}  {txt}\n")
        self.txt_ev.see("end")

    # ------------------------------------------------------------- comandos
    def comando(self, coil, nome):
        if not self.rodando:
            return
        try:
            self.clp.pulso(coil)
            self.evento(f"Comando remoto enviado ao CLP: {nome}")
        except Exception as e:
            messagebox.showerror("Comando", str(e))

    def enviar_sp(self):
        if not self.rodando:
            return
        try:
            pmin, pmax = float(self.var_spmin.get().replace(",", ".")), float(self.var_spmax.get().replace(",", "."))
            if not (0 <= pmin < pmax <= 100):
                raise ValueError("Use 0 <= minimo < maximo <= 100")
            if pmax - pmin < 10:
                raise ValueError("Deixe pelo menos 10 % de diferenca (histerese)")
            rmin, rmax = raw_de_pct(self.cfg, pmin), raw_de_pct(self.cfg, pmax)
            self.clp.escrever_setpoints(rmin, rmax)
            self.evento(f"Setpoints enviados: liga {pmin:.0f}% ({rmin}) / desliga {pmax:.0f}% ({rmax})")
        except Exception as e:
            messagebox.showerror("Setpoints", str(e))

    def calibrar(self, chave):
        if not self.estado:
            messagebox.showinfo("Calibracao", "Conecte ao CLP primeiro.")
            return
        self.cfg[chave] = self.estado.adc
        if self.cfg["adc_cheio"] == self.cfg["adc_vazio"]:
            self.cfg["adc_cheio"] = self.cfg["adc_vazio"] + 1
        salvar_cfg(self.cfg)
        self._atualiza_lbl_cal()
        self.evento(f"Calibracao: {chave} = {self.estado.adc}")

    def sair(self):
        if self.rodando:
            self.desconectar()
        self.destroy()


def iniciar_supervisorio(simular=False):
    Supervisorio(simular=simular).mainloop()
