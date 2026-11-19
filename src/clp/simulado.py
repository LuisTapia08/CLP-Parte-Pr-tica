"""
CLP SIMULADO - executa o programa Ladder (CLP_Nivel_Agua/plc.xml) dentro do Python.

Faz o mesmo ciclo de um CLP real, a cada 50 ms (tarefa do plc.xml):
    1. le as entradas    (botoes da tela -> %IX, reservatorio simulado -> %IW0)
    2. executa o Ladder  (src/clp/ladder.py, linhas 1 a 14 em ordem)
    3. atualiza saidas   (BOMBA -> reservatorio simulado)

A tela usa tres funcoes: ler() (todas as tags), escrever() (comandos e setpoints, como uma IHM)
e forcar_entrada() (o dedo apertando o botao do painel).
"""
import threading
import time

from src.clp import ladder
from src.clp.estado import Estado
from src.clp.processo import Reservatorio
from src.tags import TAG, VALOR_INICIAL


class ClpSimulado:
    simulado = True

    def __init__(self, adc_vazio=0, adc_cheio=600):
        self.memoria = dict(VALOR_INICIAL)          # tabela de variaveis do CLP
        self.entradas = {n: VALOR_INICIAL[n] for n, t in TAG.items() if t.area == "di"}
        self.processo = Reservatorio(adc_vazio, adc_cheio)
        self.lock = threading.Lock()
        self._rodando = False

    # ------------------------------------------------------------ ciclo do CLP
    def _ciclo(self, dt):
        with self.lock:
            m = self.memoria
            m.update(self.entradas)                         # 1. entradas digitais %IX
            m["NIVEL_RAW"] = self.processo.leitura_a0()     #    entrada analogica %IW0
            ladder.varredura(m, dt)                         # 2. programa Ladder
        self.processo.passo(dt, m["BOMBA"])                 # 3. saida %QX0.0 age no processo

    def _laco(self):
        t_ant = time.perf_counter()
        while self._rodando:
            time.sleep(ladder.PERIODO_TAREFA)
            agora = time.perf_counter()
            self._ciclo(min(agora - t_ant, 0.2))
            t_ant = agora

    # ------------------------------------------------------------ usado pela tela
    def conectar(self):
        self._rodando = True
        threading.Thread(target=self._laco, daemon=True).start()

    def fechar(self):
        self._rodando = False

    def ler(self) -> Estado:
        with self.lock:
            return Estado(self.memoria)

    def escrever(self, tag, valor):
        """Como uma IHM: so saidas/memorias %QX e palavras %QW aceitam escrita; entradas %IX nao."""
        if TAG[tag].area not in ("coil", "hr"):
            raise ValueError(f"{tag} ({TAG[tag].endereco}) e entrada: so o botao do painel muda")
        with self.lock:
            self.memoria[tag] = int(valor) if TAG[tag].tipo == "UINT" else bool(valor)

    # ------------------------------------------------------------ o dedo no painel
    def forcar_entrada(self, tag, valor):
        """Simula o botao/chave fisico: muda a entrada %IX lida no proximo ciclo."""
        if TAG[tag].area != "di":
            raise ValueError(f"{tag} nao e entrada fisica")
        with self.lock:
            self.entradas[tag] = bool(valor)
