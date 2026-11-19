"""
TABELA UNICA DE TAGS - igual a tabela de variaveis do programa Ladder (CLP_Nivel_Agua/plc.xml).

Os nomes aqui sao EXATAMENTE os nomes das variaveis do Ladder. Nao existe "traducao":
o nome que aparece na tela, no simulador e no Ladder e o mesmo.

Areas de memoria (enderecos IEC 61131-3):
    %IX a.b  entradas digitais  (botoes e chave)   - so o painel muda; a tela/IHM nao escreve
    %QX a.b  saidas e memorias  (bits)              - escritos pelo Ladder (e os comandos, pela IHM)
    %IW n    entrada analogica  (sensor de nivel)  - vem do processo simulado
    %QW n    palavras           (setpoints)        - escritas pela IHM
O campo `indice` e a posicao do bit/palavra na area (a*8 + b para bits), como no OpenPLC.

As LINHAS do Ladder em que cada tag e lida/escrita NAO ficam aqui: elas sao calculadas
a partir do proprio programa em src/clp/ladder.py (funcoes linhas_que_leem / linhas_que_escrevem),
para nunca ficarem desatualizadas.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Tag:
    nome: str          # nome da variavel no Ladder
    endereco: str      # endereco IEC 61131-3 (%IX0.0, %QX1.3, ...)
    area: str          # "di" (%IX) | "coil" (%QX) | "ir" (%IW) | "hr" (%QW)
    indice: int        # posicao dentro da area
    tipo: str          # BOOL | UINT
    pino: str          # pino previsto no projeto fisico com Arduino (so documentacao)
    papel: str         # entrada | saida | memoria | comando | analogica | setpoint
    descricao: str


TAGS = [
    # ---- Entradas fisicas (%IX) - botoes e chave do painel (simulados na tela)
    Tag("BT_LIGA",       "%IX0.0", "di",   0,  "BOOL", "D2", "entrada",   "Botao LIGA (NA, pulsador)"),
    Tag("BT_DESLIGA",    "%IX0.1", "di",   1,  "BOOL", "D3", "entrada",   "Botao DESLIGA (NF: 1 = solto, 0 = apertado)"),
    Tag("CH_MANUAL",     "%IX0.2", "di",   2,  "BOOL", "D4", "entrada",   "Chave AUTO(0) / MANUAL(1)"),
    Tag("BT_BOMBA_MAN",  "%IX0.3", "di",   3,  "BOOL", "D5", "entrada",   "Botao da bomba no modo manual (NA)"),
    # ---- Entrada analogica (%IW)
    Tag("NIVEL_RAW",     "%IW0",   "ir",   0,  "UINT", "A0", "analogica", "Nivel do reservatorio (analogRead x 64)"),
    # ---- Saidas fisicas (%QX0.x)
    Tag("BOMBA",         "%QX0.0", "coil", 0,  "BOOL", "D7",  "saida",    "Bomba (LED indicador no prototipo)"),
    Tag("LED_SISTEMA",   "%QX0.1", "coil", 1,  "BOOL", "D8",  "saida",    "LED sistema ligado"),
    Tag("LED_ALARME",    "%QX0.2", "coil", 2,  "BOOL", "D12", "saida",    "LED de alarme"),
    Tag("LED_MANUAL",    "%QX0.3", "coil", 3,  "BOOL", "D13", "saida",    "LED modo manual"),
    # ---- Comandos remotos (%QX1.0-1.2) - escritos pelo supervisorio como PULSO
    Tag("CMD_LIGA_REM",  "%QX1.0", "coil", 8,  "BOOL", "-", "comando",    "Comando remoto LIGA (pulso do Python)"),
    Tag("CMD_DESL_REM",  "%QX1.1", "coil", 9,  "BOOL", "-", "comando",    "Comando remoto DESLIGA (pulso do Python)"),
    Tag("CMD_RECONHECE", "%QX1.2", "coil", 10, "BOOL", "-", "comando",    "Comando remoto RECONHECER alarme (pulso)"),
    # ---- Memorias internas do Ladder (%QX1.3-1.7) - mapeadas em %QX so para o Python poder LER
    Tag("SISTEMA_ON",    "%QX1.3", "coil", 11, "BOOL", "-", "memoria",    "Sistema ligado (selo da linha 1)"),
    Tag("DEMANDA",       "%QX1.4", "coil", 12, "BOOL", "-", "memoria",    "Pedido de enchimento (histerese S/R)"),
    Tag("ALARME",        "%QX1.5", "coil", 13, "BOOL", "-", "memoria",    "Alarme de bomba a seco (TON 60 s)"),
    Tag("NIVEL_BAIXO",   "%QX1.6", "coil", 14, "BOOL", "-", "memoria",    "NIVEL_RAW <= SP_MIN"),
    Tag("NIVEL_ALTO",    "%QX1.7", "coil", 15, "BOOL", "-", "memoria",    "NIVEL_RAW >= SP_MAX"),
    # ---- Setpoints (%QW) - escritos pelo supervisorio
    Tag("SP_MIN",        "%QW3",   "hr",   3,  "UINT", "-", "setpoint",   "Liga a bomba abaixo deste valor (inicial 9600)"),
    Tag("SP_MAX",        "%QW4",   "hr",   4,  "UINT", "-", "setpoint",   "Desliga a bomba acima deste valor (inicial 28800)"),
]

TAG = {t.nome: t for t in TAGS}

# Valores iniciais declarados no Ladder (SP_MIN AT %QW3 : UINT := 9600, ...)
VALOR_INICIAL = {t.nome: (0 if t.tipo == "UINT" else False) for t in TAGS}
VALOR_INICIAL.update({"BT_DESLIGA": True, "SP_MIN": 9600, "SP_MAX": 28800})

ESCALA_ADC = 64   # como no OpenPLC: %IW = leitura do A/D (0..1023) * 64  (0..65472)


def rotulo(nome):
    """Texto curto para a tela: o endereco IEC (%IX0.1)."""
    t = TAG[nome]
    return t.endereco
