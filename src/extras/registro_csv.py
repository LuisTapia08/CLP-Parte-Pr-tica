"""EXTRA (opcional, `python main.py --registrar`) - grava o ensaio em registros/ensaio_AAAAMMDD_HHMMSS.csv."""
import csv
import os
from datetime import datetime

from src.config import PASTA_LOG
from src.tags import TAGS

COLUNAS = ["data_hora", "nivel_pct"] + [t.nome for t in TAGS]


class RegistroCSV:
    def __init__(self):
        os.makedirs(PASTA_LOG, exist_ok=True)
        self.nome = os.path.join(PASTA_LOG, f"ensaio_{datetime.now():%Y%m%d_%H%M%S}.csv")
        self.arq = open(self.nome, "w", newline="", encoding="utf-8")
        self.w = csv.writer(self.arq, delimiter=";")
        self.w.writerow(COLUNAS)

    def gravar(self, estado, nivel_pct):
        self.w.writerow([datetime.now().isoformat(timespec="milliseconds"), f"{nivel_pct:.1f}"]
                        + [int(estado[t.nome]) for t in TAGS])
        self.arq.flush()

    def fechar(self):
        self.arq.close()
