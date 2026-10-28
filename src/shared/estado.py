"""Estado do CLP compartilhado entre o cliente Modbus, o simulador e a interface."""
import time
from dataclasses import dataclass, field

from src.shared.constants import (
    COIL_ALARME, COIL_BOMBA, COIL_DEMANDA, COIL_LED_ALARME, COIL_LED_MANUAL, COIL_LED_SISTEMA,
    COIL_NIVEL_ALTO, COIL_NIVEL_BAIXO, COIL_SISTEMA_ON, DI_BT_BOMBA_MAN, DI_BT_DESLIGA,
    DI_BT_LIGA, DI_CH_MANUAL, ESCALA_ADC,
)


@dataclass
class EstadoCLP:
    """Fotografia do CLP lida em um ciclo de supervisao."""
    nivel_raw: int = 0
    sp_min: int = 0
    sp_max: int = 0
    bomba: bool = False
    sistema_on: bool = False
    demanda: bool = False
    alarme: bool = False
    nivel_baixo: bool = False
    nivel_alto: bool = False
    manual: bool = False
    bt_liga: bool = False
    bt_desliga_nf: bool = True
    bt_bomba_man: bool = False
    leds: dict = field(default_factory=dict)
    instante: float = 0.0

    @property
    def adc(self):
        """Valor do conversor A/D do Arduino (0..1023)."""
        return self.nivel_raw // ESCALA_ADC


def montar_estado(co, di, nivel_raw, sp_min, sp_max) -> EstadoCLP:
    """Monta o EstadoCLP a partir das tabelas de coils e entradas discretas."""
    return EstadoCLP(
        nivel_raw=nivel_raw, sp_min=sp_min, sp_max=sp_max,
        bomba=co[COIL_BOMBA], sistema_on=co[COIL_SISTEMA_ON], demanda=co[COIL_DEMANDA],
        alarme=co[COIL_ALARME], nivel_baixo=co[COIL_NIVEL_BAIXO], nivel_alto=co[COIL_NIVEL_ALTO],
        manual=di[DI_CH_MANUAL], bt_liga=di[DI_BT_LIGA], bt_desliga_nf=di[DI_BT_DESLIGA],
        bt_bomba_man=di[DI_BT_BOMBA_MAN],
        leds={"sistema": co[COIL_LED_SISTEMA], "alarme": co[COIL_LED_ALARME], "manual": co[COIL_LED_MANUAL]},
        instante=time.time())
