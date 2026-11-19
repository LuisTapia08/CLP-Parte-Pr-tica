"""
O PROGRAMA LADDER, escrito como TABELA (uma entrada por linha do Ladder).

Fonte da verdade: CLP_Nivel_Agua/plc.xml (e o equivalente em ST, NivelAgua_equivalente_ST.txt).
Cada contato/bobina abaixo traz o `id` = localId do MESMO elemento no plc.xml.
O teste tests/test_ladder.py confere, elemento por elemento, que esta tabela e
identica ao plc.xml (variavel, contato NA/NF, bobina normal/SET/RESET).

Esta tabela tem tres usos:
  1. SIMULADOR: `varredura()` executa as 14 linhas em ordem, como o CLP faz a cada ciclo.
  2. RASTREIO NA TELA: `segmentos()` desenha cada linha com os contatos abertos/fechados.
  3. EXPLICACAO: `bloqueios()` diz QUAL contato impede uma linha de energizar.

Notacao:  NA = contato normalmente aberto  ┤ ├  (fecha quando a tag = 1)
          NF = contato normalmente fechado ┤/├  (fecha quando a tag = 0)
          ( )  bobina comum   (S) bobina SET (liga e mantem)   (R) bobina RESET (desliga)
"""
from dataclasses import dataclass


# ============================================================ elementos do Ladder
class Elemento:
    def valor(self, m):                 # resultado logico (sem efeitos colaterais)
        raise NotImplementedError

    def executar(self, m, dt):          # usado na varredura (so o TON tem estado)
        return self.valor(m)

    def segmentos(self, m):             # [(texto, passa?)] para desenhar na tela
        raise NotImplementedError

    def bloqueios(self, m):             # lista de motivos quando valor == False
        return []

    def tags(self):                     # tags lidas por este elemento
        return set()


@dataclass
class NA(Elemento):
    tag: str
    id: int

    def valor(self, m):
        return bool(m[self.tag])

    def segmentos(self, m):
        return [(f"┤{self.tag}├", self.valor(m))]

    def bloqueios(self, m):
        return [] if self.valor(m) else [f"{self.tag} está em 0 (este contato só fecha com 1)"]

    def tags(self):
        return {self.tag}


@dataclass
class NF(Elemento):
    tag: str
    id: int

    def valor(self, m):
        return not m[self.tag]

    def segmentos(self, m):
        return [(f"┤/{self.tag}├", self.valor(m))]

    def bloqueios(self, m):
        return [] if self.valor(m) else [f"{self.tag} está em 1 (este contato NF só fecha com 0)"]

    def tags(self):
        return {self.tag}


@dataclass
class Comparador(Elemento):
    """Bloco LE/GE do OpenPLC: compara IN1 com IN2."""
    funcao: str       # "LE" (<=) ou "GE" (>=)
    in1: str
    in2: str
    id: int

    def valor(self, m):
        a, b = m[self.in1], m[self.in2]
        return a <= b if self.funcao == "LE" else a >= b

    def segmentos(self, m):
        op = "<=" if self.funcao == "LE" else ">="
        return [(f"[{self.funcao}: {self.in1}={m[self.in1]} {op} {self.in2}={m[self.in2]}]", self.valor(m))]

    def bloqueios(self, m):
        op = ">" if self.funcao == "LE" else "<"
        return [] if self.valor(m) else [f"{self.in1}={m[self.in1]} {op} {self.in2}={m[self.in2]}"]

    def tags(self):
        return {self.in1, self.in2}


@dataclass
class TON(Elemento):
    """Temporizador com retardo na ligacao. Q = 1 quando IN fica em 1 por PT segundos."""
    nome: str
    entrada: Elemento
    pt: float
    id: int

    def valor(self, m):
        return bool(m.get(f"{self.nome}.Q", False))

    def executar(self, m, dt):
        ent = self.entrada.executar(m, dt)
        et = min(m.get(f"{self.nome}.ET", 0.0) + dt, self.pt) if ent else 0.0
        m[f"{self.nome}.ET"] = et
        m[f"{self.nome}.Q"] = ent and et >= self.pt
        return m[f"{self.nome}.Q"]

    def segmentos(self, m):
        et = m.get(f"{self.nome}.ET")
        tempo = f" ET={et:4.1f}s" if et is not None else ""
        return self.entrada.segmentos(m) + [(f"─[{self.nome} PT={self.pt:.0f}s{tempo}]", self.valor(m))]

    def bloqueios(self, m):
        if self.valor(m):
            return []
        if not self.entrada.valor(m):
            return self.entrada.bloqueios(m)
        et = m.get(f"{self.nome}.ET")
        return [f"{self.nome} ainda contando" + (f" ({et:.1f} de {self.pt:.0f} s)" if et is not None else "")]

    def tags(self):
        return self.entrada.tags()


class E(Elemento):
    """Contatos em SERIE: todos precisam fechar."""
    def __init__(self, *itens):
        self.itens = itens

    def valor(self, m):
        return all(i.valor(m) for i in self.itens)

    def executar(self, m, dt):
        return all([i.executar(m, dt) for i in self.itens])   # lista: executa todos

    def segmentos(self, m):
        out = []
        for k, i in enumerate(self.itens):
            if k:
                out.append(("─", None))
            out += i.segmentos(m)
        return out

    def bloqueios(self, m):
        return [b for i in self.itens for b in i.bloqueios(m)]

    def tags(self):
        return set().union(*(i.tags() for i in self.itens))


class OU(Elemento):
    """Ramos em PARALELO: basta um fechar."""
    def __init__(self, *itens):
        self.itens = itens

    def valor(self, m):
        return any(i.valor(m) for i in self.itens)

    def executar(self, m, dt):
        return any([i.executar(m, dt) for i in self.itens])

    def segmentos(self, m):
        out = [("[ ", None)]
        for k, i in enumerate(self.itens):
            if k:
                out.append((" OU ", None))
            out += i.segmentos(m)
        return out + [(" ]", None)]

    def bloqueios(self, m):
        if self.valor(m):
            return []
        ramos = [" e ".join(i.bloqueios(m)) for i in self.itens]
        return ["nenhum dos caminhos em paralelo fecha (" + "; ".join(f"caminho {k + 1}: {r}" for k, r in enumerate(ramos)) + ")"]

    def tags(self):
        return set().union(*(i.tags() for i in self.itens))


@dataclass
class Bobina:
    tag: str
    id: int
    tipo: str = ""        # "" = comum, "set" = (S), "reset" = (R)

    def aplicar(self, m, energizada):
        if self.tipo == "":
            m[self.tag] = energizada
        elif energizada:
            m[self.tag] = (self.tipo == "set")

    def texto(self):
        return {"": f"( {self.tag} )", "set": f"(S {self.tag} )", "reset": f"(R {self.tag} )"}[self.tipo]


@dataclass
class Linha:
    num: int
    comentario_id: int    # localId do comentario no plc.xml
    titulo: str
    logica: Elemento
    bobina: Bobina


# ============================================================ O PROGRAMA (14 linhas)
LINHAS = [
    Linha(1, 1, "Liga/desliga com selo",
          E(OU(NA("BT_LIGA", 3), NA("CMD_LIGA_REM", 4), NA("SISTEMA_ON", 5)),
            NA("BT_DESLIGA", 6), NF("CMD_DESL_REM", 7)),
          Bobina("SISTEMA_ON", 8)),
    Linha(2, 10, "Nível chegou no mínimo?",
          Comparador("LE", "NIVEL_RAW", "SP_MIN", 14), Bobina("NIVEL_BAIXO", 15)),
    Linha(3, 17, "Nível chegou no máximo?",
          Comparador("GE", "NIVEL_RAW", "SP_MAX", 21), Bobina("NIVEL_ALTO", 22)),
    Linha(4, 24, "No mínimo: pede água (SET)",
          NA("NIVEL_BAIXO", 26), Bobina("DEMANDA", 27, "set")),
    Linha(5, 24, "No máximo: para de pedir (RESET)",
          NA("NIVEL_ALTO", 28), Bobina("DEMANDA", 29, "reset")),
    Linha(6, 31, "Liga a bomba (AUTO ou MANUAL)",
          E(NA("SISTEMA_ON", 33), NF("ALARME", 34),
            OU(E(NF("CH_MANUAL", 35), NA("DEMANDA", 36)),
               E(NA("CH_MANUAL", 37), NA("BT_BOMBA_MAN", 38), NF("NIVEL_ALTO", 39)))),
          Bobina("BOMBA", 40)),
    Linha(7, 42, "60 s de bomba sem encher: alarme",
          TON("TON_SECO", NA("BOMBA", 44), 60.0, 46), Bobina("ALARME", 47, "set")),
    Linha(8, 49, "Rearme do alarme",
          OU(NF("BT_DESLIGA", 51), NA("CMD_RECONHECE", 52)), Bobina("ALARME", 53, "reset")),
    Linha(9, 55, "LED sistema", NA("SISTEMA_ON", 57), Bobina("LED_SISTEMA", 58)),
    Linha(10, 55, "LED alarme", NA("ALARME", 59), Bobina("LED_ALARME", 60)),
    Linha(11, 55, "LED manual", NA("CH_MANUAL", 61), Bobina("LED_MANUAL", 62)),
    Linha(12, 64, "Zera o comando Ligar", NA("CMD_LIGA_REM", 66), Bobina("CMD_LIGA_REM", 67, "reset")),
    Linha(13, 64, "Zera o comando Desligar", NA("CMD_DESL_REM", 68), Bobina("CMD_DESL_REM", 69, "reset")),
    Linha(14, 64, "Zera o comando Reconhecer", NA("CMD_RECONHECE", 70), Bobina("CMD_RECONHECE", 71, "reset")),
]

PERIODO_TAREFA = 0.05   # TASK TarefaPrincipal(INTERVAL := T#50ms) - igual ao plc.xml


def varredura(m, dt=PERIODO_TAREFA):
    """Um ciclo de varredura: executa as linhas 1..14 em ordem, de cima para baixo."""
    for linha in LINHAS:
        linha.bobina.aplicar(m, linha.logica.executar(m, dt))


# ============================================================ consultas de rastreabilidade
def linhas_que_leem(tag):
    return [l.num for l in LINHAS if tag in l.logica.tags()]


def linhas_que_escrevem(tag):
    return [(l.num, l.bobina.tipo) for l in LINHAS if l.bobina.tag == tag]


def descrever_escrita(tag):
    nomes = {"": "bobina", "set": "SET", "reset": "RESET"}
    return ", ".join(f"L{n} ({nomes[t]})" for n, t in linhas_que_escrevem(tag)) or "-"
