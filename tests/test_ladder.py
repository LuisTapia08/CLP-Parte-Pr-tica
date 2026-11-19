"""
Testes do programa Ladder em Python.   Rodar:  python -m unittest -v

1. A tabela de src/clp/ladder.py e IDENTICA ao plc.xml (mesmo localId, variavel,
   contato NA/NF e bobina comum/SET/RESET).
2. Cenarios de funcionamento (partida, selo, histerese, manual, alarme, pulsos).
"""
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from src.clp import ladder
from src.clp.ladder import NA, NF, OU, E, TON, Comparador, LINHAS, varredura
from src.tags import TAG, TAGS, VALOR_INICIAL

PLC_XML = Path(__file__).resolve().parents[1] / "CLP_Nivel_Agua" / "plc.xml"
NS = {"p": "http://www.plcopen.org/xml/tc6_0201"}


def _elementos(no):
    """Todos os contatos e comparadores de uma expressao da tabela."""
    if isinstance(no, (E, OU)):
        return [x for i in no.itens for x in _elementos(i)]
    if isinstance(no, TON):
        return [no] + _elementos(no.entrada)
    return [no]


class TabelaIgualAoPlcXml(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raiz = ET.parse(PLC_XML).getroot()
        cls.ld = {int(e.get("localId")): e for e in raiz.find(".//p:LD", NS)}
        cls.variaveis = {v.get("name"): v for v in raiz.iter(f"{{{NS['p']}}}variable")}

    def test_contatos_e_bobinas(self):
        conferidos = set()
        for linha in LINHAS:
            for el in _elementos(linha.logica) + [linha.bobina]:
                xml = self.ld[el.id]
                conferidos.add(el.id)
                if isinstance(el, (NA, NF)):
                    self.assertEqual(xml.tag.split("}")[1], "contact", f"L{linha.num} id {el.id}")
                    self.assertEqual(xml.find("p:variable", NS).text, el.tag)
                    self.assertEqual(xml.get("negated") == "true", isinstance(el, NF), f"L{linha.num} {el.tag}")
                elif isinstance(el, (Comparador, TON)):
                    self.assertEqual(xml.get("typeName"), getattr(el, "funcao", "TON"))
                else:  # bobina
                    self.assertEqual(xml.find("p:variable", NS).text, el.tag)
                    self.assertEqual(xml.get("storage") or "", el.tipo, f"L{linha.num} {el.tag}")
        todos = {i for i, e in self.ld.items() if e.tag.split("}")[1] in ("contact", "coil", "block")}
        self.assertEqual(todos, conferidos, "existe elemento no plc.xml que nao esta na tabela (ou vice-versa)")

    def test_comentarios_existem(self):
        for linha in LINHAS:
            self.assertTrue(self.ld[linha.comentario_id].tag.endswith("comment"))

    def test_enderecos_das_tags(self):
        for t in TAGS:
            v = self.variaveis[t.nome]
            self.assertEqual(v.get("address"), t.endereco, t.nome)
        for t in TAGS:     # coerencia endereco IEC <-> indice (a*8 + b)
            if t.area in ("di", "coil"):
                a, b = t.endereco[3:].split(".")
                self.assertEqual(int(a) * 8 + int(b), t.indice, t.nome)


class Cenarios(unittest.TestCase):
    def setUp(self):
        self.m = dict(VALOR_INICIAL)
        self.m["NIVEL_RAW"] = 20000          # entre SP_MIN (9600) e SP_MAX (28800)

    def ciclo(self, n=1, dt=0.05, **entradas):
        self.m.update(entradas)
        for _ in range(n):
            varredura(self.m, dt)

    def test_partida_e_selo(self):
        self.ciclo(BT_LIGA=True)
        self.assertTrue(self.m["SISTEMA_ON"])
        self.ciclo(BT_LIGA=False)                     # solta o botao: selo mantem
        self.assertTrue(self.m["SISTEMA_ON"])
        self.ciclo(BT_DESLIGA=False)                  # NF aberto: quebra o selo
        self.assertFalse(self.m["SISTEMA_ON"])

    def test_comando_remoto_e_pulso(self):
        self.ciclo(CMD_LIGA_REM=True)
        self.assertTrue(self.m["SISTEMA_ON"])
        self.assertFalse(self.m["CMD_LIGA_REM"])      # linha 12 zerou no mesmo ciclo
        self.ciclo(CMD_DESL_REM=True)
        self.assertFalse(self.m["SISTEMA_ON"])
        self.assertFalse(self.m["CMD_DESL_REM"])      # linha 13

    def test_desliga_tem_prioridade(self):
        self.ciclo(BT_LIGA=True, BT_DESLIGA=False)
        self.assertFalse(self.m["SISTEMA_ON"])

    def test_histerese(self):
        self.ciclo(BT_LIGA=True)
        self.assertFalse(self.m["BOMBA"])             # nivel no meio, sem demanda
        self.ciclo(NIVEL_RAW=9600)                    # <= SP_MIN
        self.assertTrue(self.m["DEMANDA"] and self.m["BOMBA"])
        self.ciclo(NIVEL_RAW=20000)                   # no meio: mantem
        self.assertTrue(self.m["BOMBA"])
        self.ciclo(NIVEL_RAW=28800)                   # >= SP_MAX
        self.assertFalse(self.m["DEMANDA"] or self.m["BOMBA"])
        self.ciclo(NIVEL_RAW=20000)                   # no meio: continua desligada
        self.assertFalse(self.m["BOMBA"])

    def test_bomba_precisa_sistema_ligado(self):
        self.ciclo(NIVEL_RAW=5000)
        self.assertTrue(self.m["DEMANDA"])
        self.assertFalse(self.m["BOMBA"])

    def test_manual_e_intertravamento(self):
        self.ciclo(BT_LIGA=True, CH_MANUAL=True, NIVEL_RAW=5000)
        self.assertFalse(self.m["BOMBA"])             # manual ignora DEMANDA
        self.ciclo(BT_BOMBA_MAN=True)
        self.assertTrue(self.m["BOMBA"])
        self.ciclo(NIVEL_RAW=30000)                   # intertravamento por nivel alto
        self.assertFalse(self.m["BOMBA"])
        self.assertTrue(self.m["LED_MANUAL"])

    def test_alarme_bomba_a_seco_e_rearme(self):
        self.ciclo(BT_LIGA=True, NIVEL_RAW=5000)
        self.ciclo(n=1199)                            # 59,95 s ligada
        self.assertFalse(self.m["ALARME"])
        self.ciclo()                                  # 60 s
        self.assertTrue(self.m["ALARME"] and self.m["LED_ALARME"])
        self.ciclo()
        self.assertFalse(self.m["BOMBA"])             # NF ALARME abriu a linha 6
        self.ciclo(CMD_RECONHECE=True)
        self.assertFalse(self.m["ALARME"])
        self.assertFalse(self.m["CMD_RECONHECE"])     # linha 14

    def test_rearme_pelo_botao_desliga(self):
        self.m.update(ALARME=True)
        self.ciclo(BT_DESLIGA=False)
        self.assertFalse(self.m["ALARME"])

    def test_rastreabilidade(self):
        self.assertEqual(ladder.linhas_que_leem("BT_DESLIGA"), [1, 8])
        self.assertEqual(ladder.linhas_que_escrevem("ALARME"), [(7, "set"), (8, "reset")])
        self.assertEqual(ladder.linhas_que_leem("CH_MANUAL"), [6, 11])
        for t in TAGS:   # toda tag do Ladder e usada em alguma linha (exceto setpoints sao lidos)
            self.assertTrue(ladder.linhas_que_leem(t.nome) or ladder.linhas_que_escrevem(t.nome), t.nome)


if __name__ == "__main__":
    unittest.main()
