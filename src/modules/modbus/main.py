"""
Comunicacao entre o Supervisorio (Python) e o CLP (Arduino Uno rodando Ladder via OpenPLC).

IMPORTANTE - divisao de responsabilidades:
  * Toda a LOGICA DE CONTROLE (leitura das entradas, comparacao com setpoints,
    histerese, intertravamento, alarme e acionamento da bomba) esta no programa
    LADDER gravado no Arduino.
  * Este modulo apenas LE o estado do CLP e ENVIA comandos/setpoints pela rede
    Modbus RTU (cabo USB). Quem decide ligar ou desligar a bomba e sempre o Ladder.

O mapa de enderecos fica em src/shared/constants.py.
"""
import inspect
import threading
import time

from src.shared.constants import HR_SP_MIN, IR_NIVEL_RAW
from src.shared.estado import EstadoCLP, montar_estado


def listar_portas():
    try:
        from serial.tools import list_ports
        return [p.device for p in list_ports.comports()]
    except Exception:
        return []


class ClpModbus:
    def __init__(self, porta, baud=115200, slave_id=1, timeout=0.5):
        from pymodbus.client import ModbusSerialClient
        self.cli = ModbusSerialClient(port=porta, baudrate=baud, bytesize=8, parity="N",
                                      stopbits=1, timeout=timeout)
        self.slave_id = slave_id
        self.lock = threading.Lock()
        # pymodbus mudou o nome do parametro (unit -> slave -> device_id) entre versoes
        params = inspect.signature(self.cli.read_coils).parameters
        self._kw = next((k for k in ("device_id", "slave", "unit") if k in params), "slave")

    def conectar(self):
        if not self.cli.connect():
            raise ConnectionError("Nao foi possivel abrir a porta serial")
        # Abrir a serial reinicia o Arduino Uno (DTR); aguarda o CLP voltar a varrer.
        time.sleep(2.5)
        self.ler()  # teste de comunicacao

    def fechar(self):
        self.cli.close()

    def _chk(self, r, oque):
        if r is None or r.isError():
            raise IOError(f"Falha Modbus ao {oque}: {r}")
        return r

    def ler(self) -> EstadoCLP:
        kw = {self._kw: self.slave_id}
        with self.lock:
            co = self._chk(self.cli.read_coils(0, count=16, **kw), "ler coils").bits
            di = self._chk(self.cli.read_discrete_inputs(0, count=8, **kw), "ler entradas").bits
            ir = self._chk(self.cli.read_input_registers(IR_NIVEL_RAW, count=1, **kw), "ler nivel").registers
            hr = self._chk(self.cli.read_holding_registers(HR_SP_MIN, count=2, **kw), "ler setpoints").registers
        return montar_estado(co, di, nivel_raw=ir[0], sp_min=hr[0], sp_max=hr[1])

    def pulso(self, coil):
        """Envia um comando. O proprio Ladder zera o bit (linhas 12-14)."""
        with self.lock:
            self._chk(self.cli.write_coil(coil, True, **{self._kw: self.slave_id}), "enviar comando")

    def escrever_setpoints(self, sp_min, sp_max):
        with self.lock:
            self._chk(self.cli.write_registers(HR_SP_MIN, [int(sp_min), int(sp_max)],
                                               **{self._kw: self.slave_id}), "escrever setpoints")
