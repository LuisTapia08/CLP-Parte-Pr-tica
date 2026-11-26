"""Caminhos, periodos e a escala do sensor simulado."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA_LOG = RAIZ / "registros"

MODBUS_HOST = "127.0.0.1"   # servidor Modbus TCP do CLP simulado (so neste computador)
MODBUS_PORTA = 502          # porta padrao do Modbus TCP (a mesma do OpenPLC Runtime)

PERIODO_TELA = 0.2    # s entre leituras da tela (o CLP simulado varre a cada 50 ms)
JANELA_GRAFICO = 120   # s exibidos no grafico

# Escala do sensor simulado: valor do A/D (0..1023) com o reservatorio vazio e cheio.
# So serve para a tela mostrar %; o Ladder compara valores brutos (NIVEL_RAW x SP_MIN/SP_MAX).
ESCALA_SENSOR = {"adc_vazio": 0, "adc_cheio": 600}
