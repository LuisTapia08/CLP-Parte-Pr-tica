"""
CLP simulado - SOMENTE para testar a interface sem o hardware.
Reproduz a mesma logica do Ladder + uma "fisica" simples do reservatorio.
"""
import random
import threading
import time

from src.shared.constants import (
    COIL_ALARME, COIL_BOMBA, COIL_CMD_DESLIGA, COIL_CMD_LIGA, COIL_CMD_RECONHECE, COIL_DEMANDA,
    COIL_LED_ALARME, COIL_LED_MANUAL, COIL_LED_SISTEMA, COIL_NIVEL_ALTO, COIL_NIVEL_BAIXO,
    COIL_SISTEMA_ON, ESCALA_ADC,
)
from src.shared.estado import EstadoCLP, montar_estado


class ClpSimulado:
    def __init__(self, adc_vazio=0, adc_cheio=600):
        self.adc_vazio, self.adc_cheio = adc_vazio, adc_cheio
        self.nivel = 0.35  # fracao do reservatorio
        self.sp_min, self.sp_max = 9600, 28800
        self.co = [False] * 16
        self.di = [False, True, False, False]
        self.t_bomba = 0.0
        self.t_ant = time.time()
        self.lock = threading.Lock()
        self.raw = 0

    def conectar(self):
        pass

    def fechar(self):
        pass

    def _varredura(self):
        agora = time.time()
        dt = min(agora - self.t_ant, 1.0)
        self.t_ant = agora
        co = self.co
        # "fisica": bomba enche 4 %/s, consumo esvazia 1.5 %/s
        self.nivel += dt * ((0.04 if co[COIL_BOMBA] else 0) - 0.015)
        self.nivel = max(0.0, min(1.0, self.nivel))
        adc = self.adc_vazio + self.nivel * (self.adc_cheio - self.adc_vazio) + random.uniform(-3, 3)
        raw = int(max(0, min(1023, adc))) * ESCALA_ADC
        self.raw = raw
        bt_liga, bt_desl, manual, bt_man = self.di
        # ---- mesma logica das linhas Ladder ----
        co[COIL_SISTEMA_ON] = (not co[COIL_CMD_DESLIGA]) and bt_desl and (bt_liga or co[COIL_CMD_LIGA] or co[COIL_SISTEMA_ON])
        co[COIL_NIVEL_BAIXO] = raw <= self.sp_min
        co[COIL_NIVEL_ALTO] = raw >= self.sp_max
        if co[COIL_NIVEL_BAIXO]:
            co[COIL_DEMANDA] = True
        if co[COIL_NIVEL_ALTO]:
            co[COIL_DEMANDA] = False
        co[COIL_BOMBA] = co[COIL_SISTEMA_ON] and not co[COIL_ALARME] and (
            (not manual and co[COIL_DEMANDA]) or (manual and bt_man and not co[COIL_NIVEL_ALTO]))
        self.t_bomba = self.t_bomba + dt if co[COIL_BOMBA] else 0.0
        if self.t_bomba >= 60:
            co[COIL_ALARME] = True
        if co[COIL_CMD_RECONHECE] or not bt_desl:
            co[COIL_ALARME] = False
        co[COIL_LED_SISTEMA], co[COIL_LED_ALARME], co[COIL_LED_MANUAL] = co[COIL_SISTEMA_ON], co[COIL_ALARME], manual
        co[COIL_CMD_LIGA] = co[COIL_CMD_DESLIGA] = co[COIL_CMD_RECONHECE] = False

    def ler(self) -> EstadoCLP:
        with self.lock:
            self._varredura()
            return montar_estado(self.co, self.di, nivel_raw=self.raw, sp_min=self.sp_min, sp_max=self.sp_max)

    def pulso(self, coil):
        with self.lock:
            self.co[coil] = True

    def escrever_setpoints(self, sp_min, sp_max):
        with self.lock:
            self.sp_min, self.sp_max = int(sp_min), int(sp_max)
