"""Constantes do supervisorio: caminhos, tempos, cores e mapa Modbus do CLP."""
from pathlib import Path

# --------------------------------------------------------------------------
# Caminhos e tempos
# --------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[2]
ARQ_CFG = RAIZ / "config.json"
PASTA_LOG = RAIZ / "registros"
PERIODO = 0.5          # s entre leituras
JANELA_GRAFICO = 180   # s exibidos no grafico

CFG_PADRAO = {"porta": "", "baud": 115200, "slave_id": 1, "adc_vazio": 0, "adc_cheio": 600}

COR = {"fundo": "#f4f6f8", "painel": "#ffffff", "tinta": "#1f2933", "suave": "#616e7c",
       "agua": "#3b82c4", "agua2": "#7fb3e0", "ok": "#2f9e44", "alarme": "#d64545",
       "amarelo": "#e0a100", "off": "#cbd2d9", "linha": "#9aa5b1"}

# --------------------------------------------------------------------------
# Tabela de enderecos - IGUAL a tabela de variaveis do programa Ladder
#   Coils (0x)           -> saidas %QX   (coil n = %QX(n//8).(n%8))
#   Discrete inputs (1x) -> entradas %IX
#   Input registers (3x) -> entradas analogicas %IW
#   Holding registers(4x)-> saidas analogicas %QW
# --------------------------------------------------------------------------
COIL_BOMBA = 0          # %QX0.0  D7  saida da bomba (LED indicador no prototipo)
COIL_LED_SISTEMA = 1    # %QX0.1  D8
COIL_LED_ALARME = 2     # %QX0.2  D12
COIL_LED_MANUAL = 3     # %QX0.3  D13
COIL_CMD_LIGA = 8       # %QX1.0  comando remoto LIGA (pulso)
COIL_CMD_DESLIGA = 9    # %QX1.1  comando remoto DESLIGA (pulso)
COIL_CMD_RECONHECE = 10 # %QX1.2  rearme de alarme (pulso)
COIL_SISTEMA_ON = 11    # %QX1.3
COIL_DEMANDA = 12       # %QX1.4
COIL_ALARME = 13        # %QX1.5
COIL_NIVEL_BAIXO = 14   # %QX1.6
COIL_NIVEL_ALTO = 15    # %QX1.7

DI_BT_LIGA = 0          # %IX0.0  D2
DI_BT_DESLIGA = 1       # %IX0.1  D3 (NF)
DI_CH_MANUAL = 2        # %IX0.2  D4
DI_BT_BOMBA_MAN = 3     # %IX0.3  D5

IR_NIVEL_RAW = 0        # %IW0    A0
HR_SP_MIN = 3           # %QW3
HR_SP_MAX = 4           # %QW4

ESCALA_ADC = 64         # OpenPLC: %IW = analogRead() * 64  (0..1023 -> 0..65472)
