"""
CLIENTE MODBUS TCP - e assim que a tela (IHM) fala com o CLP.

A tela so faz o que uma IHM/SCADA real faz pelo Modbus:
    ler()      -> FC01 coils 0-15, FC02 entradas 0-7, FC04 input reg 0, FC03 holding 3-4
    escrever() -> FC05 em um coil (comandos %QX1.0-1.2) ou FC06 em um holding (setpoints %QW3/4)

Os enderecos saem de src/tags.py (campo `indice`), que e conferido contra o plc.xml pelos testes.
Funciona igual com o CLP simulado (src/clp/servidor_modbus.py) ou com um OpenPLC Runtime real
configurado como servidor Modbus TCP.
"""
import threading

from pymodbus.client import ModbusTcpClient

from src.clp.estado import Estado
from src.tags import TAG, TAGS

FUNCAO_ESCRITA = {"coil": "FC05 write_coil", "hr": "FC06 write_register"}


class FalhaModbus(IOError):
    pass


class ClienteModbus:
    def __init__(self, host="127.0.0.1", porta=502, device_id=1, timeout=1.0):
        self.host, self.porta, self.device_id = host, porta, device_id
        self.cli = ModbusTcpClient(host, port=porta, timeout=timeout)
        self.lock = threading.Lock()

    def conectar(self):
        if not self.cli.connect():
            raise FalhaModbus(f"Nao conectou em {self.host}:{self.porta}")

    def fechar(self):
        self.cli.close()

    def _ok(self, r, oque):
        if r is None or r.isError():
            raise FalhaModbus(f"Falha Modbus ao {oque}: {r}")
        return r

    def ler(self) -> Estado:
        """Le TODAS as tags do CLP em 4 pedidos Modbus e monta o Estado com os nomes do Ladder."""
        d = self.device_id
        with self.lock:
            co = self._ok(self.cli.read_coils(0, count=16, device_id=d), "ler coils (FC01)").bits
            di = self._ok(self.cli.read_discrete_inputs(0, count=8, device_id=d), "ler entradas (FC02)").bits
            ir = self._ok(self.cli.read_input_registers(0, count=1, device_id=d), "ler nivel (FC04)").registers
            hr = self._ok(self.cli.read_holding_registers(0, count=5, device_id=d), "ler setpoints (FC03)").registers
        area = {"coil": co, "di": di, "ir": ir, "hr": hr}
        return Estado({t.nome: (int(area[t.area][t.indice]) if t.tipo == "UINT" else bool(area[t.area][t.indice]))
                       for t in TAGS})

    def escrever(self, tag, valor):
        """Escreve um comando (coil) ou setpoint (holding). Entradas %IX/%IW nao tem escrita no Modbus."""
        t = TAG[tag]
        with self.lock:
            if t.area == "coil":
                self._ok(self.cli.write_coil(t.indice, bool(valor), device_id=self.device_id),
                         f"escrever {tag} (FC05 coil {t.indice})")
            elif t.area == "hr":
                self._ok(self.cli.write_register(t.indice, int(valor), device_id=self.device_id),
                         f"escrever {tag} (FC06 holding {t.indice})")
            else:
                raise ValueError(f"{tag} ({t.endereco}) e entrada: no Modbus entrada e so leitura")

    @staticmethod
    def descrever(tag):
        """'FC05 write_coil, coil 8' - para mostrar nos eventos da tela."""
        t = TAG[tag]
        nome = {"coil": "coil", "di": "entrada", "ir": "input reg", "hr": "holding"}[t.area]
        return f"{FUNCAO_ESCRITA.get(t.area, 'so leitura')}, {nome} {t.indice}"
