"""
Testes da comunicacao Modbus TCP entre a tela (cliente) e o CLP simulado (servidor).
Rodar:  python -m unittest -v

Sobe o CLP simulado + servidor Modbus numa porta livre e confere, pela rede:
  1. o mapa de enderecos (coils, entradas, input register, holding registers) = src/tags.py;
  2. comando remoto por FC05 (coil 8) liga o sistema e o Ladder zera o pulso;
  3. setpoints por FC06 (holding 3 e 4) chegam no Ladder;
  4. entradas sao so leitura e enderecos fora do mapa dao erro.
"""
import socket
import time
import unittest

from src.clp.cliente_modbus import ClienteModbus, FalhaModbus
from src.clp.servidor_modbus import ServidorModbus
from src.clp.simulado import ClpSimulado


def porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def esperar(cond, timeout=2.0):
    fim = time.time() + timeout
    while time.time() < fim:
        if cond():
            return True
        time.sleep(0.02)
    return False


class Modbus(unittest.TestCase):
    def setUp(self):
        self.clp = ClpSimulado()
        self.clp.conectar()
        porta = porta_livre()
        self.servidor = ServidorModbus(self.clp, "127.0.0.1", porta)
        self.servidor.iniciar()
        self.ihm = ClienteModbus("127.0.0.1", porta)
        self.ihm.conectar()

    def tearDown(self):
        self.ihm.fechar()
        self.servidor.parar()
        self.clp.fechar()

    def test_mapa_de_enderecos(self):
        cli = self.ihm.cli
        hr = cli.read_holding_registers(0, count=5).registers
        self.assertEqual(hr[3], 9600)                    # SP_MIN %QW3 = holding 3
        self.assertEqual(hr[4], 28800)                   # SP_MAX %QW4 = holding 4
        di = cli.read_discrete_inputs(0, count=8).bits
        self.assertEqual(di[:4], [False, True, False, False])   # BT_DESLIGA (NF) solto = 1
        self.clp.forcar_entrada("CH_MANUAL", True)       # campo: chave em MANUAL (%IX0.2)
        self.assertTrue(esperar(lambda: cli.read_discrete_inputs(0, count=8).bits[2]))
        self.assertTrue(esperar(lambda: self.ihm.ler()["LED_MANUAL"]))   # L11 -> coil 3
        self.assertTrue(cli.read_coils(0, count=16).bits[3])
        nivel = cli.read_input_registers(0, count=1).registers[0]        # NIVEL_RAW %IW0
        self.assertEqual(nivel % 64, 0)                  # leitura do A/D x 64

    def test_comando_ligar_por_fc05(self):
        self.ihm.escrever("CMD_LIGA_REM", True)          # FC05 coil 8
        self.assertTrue(esperar(lambda: self.ihm.ler()["SISTEMA_ON"]))   # L1 selou (coil 11)
        est = self.ihm.ler()
        self.assertFalse(est["CMD_LIGA_REM"])            # L12 zerou o pulso
        self.assertTrue(est["LED_SISTEMA"])              # L9
        self.ihm.escrever("CMD_DESL_REM", True)          # FC05 coil 9
        self.assertTrue(esperar(lambda: not self.ihm.ler()["SISTEMA_ON"]))

    def test_setpoints_por_fc06(self):
        self.ihm.escrever("SP_MIN", 12800)
        self.ihm.escrever("SP_MAX", 25600)
        with self.clp.lock:
            self.assertEqual(self.clp.memoria["SP_MIN"], 12800)
            self.assertEqual(self.clp.memoria["SP_MAX"], 25600)
        est = self.ihm.ler()
        self.assertEqual((est["SP_MIN"], est["SP_MAX"]), (12800, 25600))

    def test_entrada_e_so_leitura_e_endereco_invalido(self):
        with self.assertRaises(ValueError):
            self.ihm.escrever("BT_LIGA", True)           # nao existe funcao Modbus para escrever %IX
        r = self.ihm.cli.read_coils(16, count=1)         # so existem coils 0..15
        self.assertTrue(r.isError())
        r = self.ihm.cli.read_holding_registers(4, count=2)
        self.assertTrue(r.isError())


if __name__ == "__main__":
    unittest.main()
