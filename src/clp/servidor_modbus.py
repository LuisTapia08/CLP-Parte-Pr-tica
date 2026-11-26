"""
SERVIDOR MODBUS TCP DO CLP SIMULADO - faz o ClpSimulado responder Modbus como o OpenPLC Runtime.

O supervisorio (tela) NAO acessa mais a memoria do CLP diretamente: ele e um cliente Modbus
(src/clp/cliente_modbus.py) e conversa com este servidor pela rede (127.0.0.1, porta MODBUS_PORTA).

Mapa de enderecos = o mesmo do OpenPLC (indice de cada tag em src/tags.py):
    Coils              (FC01 ler, FC05/FC15 escrever)  -> %QX  coil n = %QX(n//8).(n%8)   0..15
    Discrete inputs    (FC02 ler)                      -> %IX  entrada n = %IX(n//8).(n%8) 0..7
    Input registers    (FC04 ler)                      -> %IW  0
    Holding registers  (FC03 ler, FC06/FC16 escrever)  -> %QW  0..4 (SP_MIN = 3, SP_MAX = 4)

Como no protocolo Modbus, entradas (%IX e %IW) sao SO LEITURA: nao existe funcao Modbus
para escrever nelas. Quem muda uma entrada e o "campo" (botao do painel, sensor).

Implementacao: pymodbus 3.16 chama async_getValues / async_setValues a cada pedido;
aqui essas duas funcoes leem e escrevem direto na tabela de variaveis do ClpSimulado.
"""
import asyncio
import threading

from pymodbus.constants import ExcCodes
from pymodbus.datastore import ModbusServerContext
from pymodbus.server import ModbusTcpServer

from src.tags import TAGS

# funcao Modbus -> area de memoria
AREA_DA_FUNCAO = {1: "coil", 5: "coil", 15: "coil",
                  2: "di",
                  4: "ir",
                  3: "hr", 6: "hr", 16: "hr", 22: "hr", 23: "hr"}
TAMANHO_AREA = {"coil": 16, "di": 8, "ir": 1, "hr": 5}
TAG_NO_ENDERECO = {(t.area, t.indice): t for t in TAGS}


class MemoriaModbus(ModbusServerContext):
    """Liga os enderecos Modbus a tabela de variaveis do ClpSimulado.

    Herda de ModbusServerContext so para o pymodbus aceitar o objeto; o construtor
    original nao e usado (old_simulator=True faz o servidor chamar os metodos abaixo)."""

    def __init__(self, clp, ao_escrever=None):          # noqa: super().__init__ nao e chamado de proposito
        self.clp = clp
        self.ao_escrever = ao_escrever                   # callback(funcao, area, endereco, valores)
        self.old_simulator = True
        self.simdevices = []
        self._devices = {}

    def _faixa(self, func_code, address, count):
        area = AREA_DA_FUNCAO.get(func_code)
        if area is None:
            return None, ExcCodes.ILLEGAL_FUNCTION
        if address < 0 or count < 1 or address + count > TAMANHO_AREA[area]:
            return None, ExcCodes.ILLEGAL_ADDRESS
        return area, None

    async def async_getValues(self, device_id, func_code, address, count=1):
        area, erro = self._faixa(func_code, address, count)
        if erro:
            return erro
        with self.clp.lock:
            m = self.clp.memoria
            valores = []
            for i in range(address, address + count):
                tag = TAG_NO_ENDERECO.get((area, i))
                if tag is None:                          # endereco livre: 0 / False
                    valores.append(0 if area in ("ir", "hr") else False)
                elif area in ("ir", "hr"):
                    valores.append(int(m[tag.nome]) & 0xFFFF)
                else:
                    valores.append(bool(m[tag.nome]))
        return valores

    async def async_setValues(self, device_id, func_code, address, values):
        area, erro = self._faixa(func_code, address, len(values))
        if erro:
            return erro
        for i, v in enumerate(values, start=address):
            tag = TAG_NO_ENDERECO.get((area, i))
            if tag is not None:
                self.clp.escrever(tag.nome, v)           # coil/hr: igual uma IHM escrevendo no CLP
        if self.ao_escrever:
            self.ao_escrever(func_code, area, address, list(values))
        return None

    def device_ids(self):
        return [0]


class ServidorModbus:
    """Roda o servidor Modbus TCP numa thread propria (o CLP continua varrendo na dele)."""

    def __init__(self, clp, host="127.0.0.1", porta=502, ao_escrever=None):
        self.contexto = MemoriaModbus(clp, ao_escrever)
        self.host, self.porta = host, porta
        self._loop = None
        self._servidor = None
        self._pronto = threading.Event()
        self._erro = None

    def iniciar(self, timeout=5.0):
        threading.Thread(target=self._rodar, daemon=True, name="servidor-modbus").start()
        if not self._pronto.wait(timeout):
            raise TimeoutError("Servidor Modbus nao iniciou")
        if self._erro:
            raise self._erro

    def _rodar(self):
        try:
            asyncio.run(self._principal())
        except Exception as e:                           # porta ocupada, etc.
            self._erro = e
            self._pronto.set()

    async def _principal(self):
        self._loop = asyncio.get_running_loop()
        self._servidor = ModbusTcpServer(self.contexto, address=(self.host, self.porta))
        await self._servidor.serve_forever(background=True)
        self._pronto.set()
        await self._servidor.serving

    def parar(self):
        if self._loop and self._servidor:
            fut = asyncio.run_coroutine_threadsafe(self._servidor.shutdown(), self._loop)
            try:
                fut.result(2)
            except Exception:
                pass
