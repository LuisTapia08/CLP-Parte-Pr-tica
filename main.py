"""
Simulador do CLP - Controle de Nivel de Agua.

    python main.py               abre a tela com o CLP simulado (Ladder de CLP_Nivel_Agua/plc.xml)
    python main.py --registrar   idem, gravando o ensaio em registros/*.csv
"""
import sys

from src.interface.janela import iniciar

if __name__ == "__main__":
    iniciar(registrar="--registrar" in sys.argv)
