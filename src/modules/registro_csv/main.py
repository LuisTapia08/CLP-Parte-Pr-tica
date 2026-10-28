"""Gravacao do ensaio em CSV (registros/ensaio_AAAAMMDD_HHMMSS.csv)."""
import csv
import os
from datetime import datetime

from src.shared.constants import PASTA_LOG

CABECALHO = ["data_hora", "nivel_pct", "adc_A0", "IW0", "sp_min", "sp_max", "bomba",
             "sistema_on", "demanda", "alarme", "manual"]


class RegistroCSV:
    def __init__(self):
        os.makedirs(PASTA_LOG, exist_ok=True)
        self.nome = os.path.join(PASTA_LOG, f"ensaio_{datetime.now():%Y%m%d_%H%M%S}.csv")
        self.arq = open(self.nome, "w", newline="", encoding="utf-8")
        self.w = csv.writer(self.arq, delimiter=";")
        self.w.writerow(CABECALHO)

    def gravar(self, e, p):
        self.w.writerow([datetime.now().isoformat(timespec="milliseconds"), f"{p:.1f}", e.adc, e.nivel_raw,
                         e.sp_min, e.sp_max, int(e.bomba), int(e.sistema_on), int(e.demanda),
                         int(e.alarme), int(e.manual)])
        self.arq.flush()

    def fechar(self):
        self.arq.close()
