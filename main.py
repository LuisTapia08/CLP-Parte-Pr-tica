import sys

from src.modules.interface.main import iniciar_supervisorio

# Uso:
#   python main.py            (escolher a porta na tela)
#   python main.py --simular  (testar a tela sem o Arduino)
if __name__ == "__main__":
    iniciar_supervisorio(simular="--simular" in sys.argv)
