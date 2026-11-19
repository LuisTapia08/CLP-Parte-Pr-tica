"""
EXTRA - conversao entre NIVEL_RAW (%IW0) e % do reservatorio, usando a calibracao do sensor.
Nao interfere no Ladder: o CLP compara valores BRUTOS (NIVEL_RAW x SP_MIN/SP_MAX);
a porcentagem existe so para a tela ficar legivel.
"""
from src.tags import ESCALA_ADC


def pct(cfg, raw):
    a0, a1 = cfg["adc_vazio"], cfg["adc_cheio"]
    if a1 == a0:
        return 0.0
    return max(0.0, min(100.0, (raw / ESCALA_ADC - a0) * 100.0 / (a1 - a0)))


def raw_de_pct(cfg, p):
    a0, a1 = cfg["adc_vazio"], cfg["adc_cheio"]
    return int(round((a0 + p / 100.0 * (a1 - a0)) * ESCALA_ADC))
