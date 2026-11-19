"""Fotografia do CLP lida em um ciclo: dicionario {NOME_DA_TAG: valor} (mesmos nomes do Ladder)."""
import time

from src.tags import ESCALA_ADC


class Estado(dict):
    """Ex.: estado["BOMBA"], estado["SP_MIN"]. Chaves extras do simulador: "TON_SECO.ET"."""

    def __init__(self, valores, instante=None):
        super().__init__(valores)
        self.instante = instante or time.time()

    @property
    def adc(self):
        """Valor do conversor A/D simulado (0..1023) = NIVEL_RAW / 64."""
        return self["NIVEL_RAW"] // ESCALA_ADC
