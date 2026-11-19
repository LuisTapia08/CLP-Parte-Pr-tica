"""
PROCESSO SIMULADO (fica FORA do CLP): o reservatorio e o sensor de nivel.
Nao contem nenhuma logica de controle - so a "fisica" que o Ladder enxerga pela entrada A0.
"""
import random

from src.tags import ESCALA_ADC

VAZAO_BOMBA = 0.04      # fracao do tanque por segundo com a bomba ligada (4 %/s)
CONSUMO = 0.015         # consumo continuo (1,5 %/s)


class Reservatorio:
    def __init__(self, adc_vazio=0, adc_cheio=600, nivel=0.35):
        self.adc_vazio, self.adc_cheio = adc_vazio, adc_cheio
        self.nivel = nivel              # 0.0 (vazio) .. 1.0 (cheio)
        self.falha_seco = False         # bomba liga mas nao entra agua (para demonstrar o ALARME)

    def passo(self, dt, bomba_ligada):
        entrada = VAZAO_BOMBA if (bomba_ligada and not self.falha_seco) else 0.0
        self.nivel = max(0.0, min(1.0, self.nivel + dt * (entrada - CONSUMO)))

    def leitura_a0(self):
        """Leitura do sensor entregue ao Ladder como %IW0 (NIVEL_RAW)."""
        adc = self.adc_vazio + self.nivel * (self.adc_cheio - self.adc_vazio) + random.uniform(-2, 2)
        return int(max(0, min(1023, adc))) * ESCALA_ADC
