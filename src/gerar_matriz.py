"""
Gera docs/MATRIZ_RASTREABILIDADE.md a partir do PROPRIO codigo (tags.py + ladder.py).
Assim a matriz nunca fica desatualizada.      Rodar:  python -m src.gerar_matriz
"""
import re

from src.clp import ladder
from src.config import RAIZ
from src.tags import TAG, TAGS, VALOR_INICIAL

# Controles da tela (na ordem em que aparecem) -> o que se espera ver ao acionar
CONTROLES = [
    ("Botao **segure** de BT_LIGA", "BT_LIGA",
     "Enquanto segura: contato NA fecha na L1 → SISTEMA_ON = 1 e se SELA (contato SISTEMA_ON em paralelo). "
     "Ao soltar, continua ligado. L9 acende LED_SISTEMA."),
    ("Botao **segure (abre)** de BT_DESLIGA", "BT_DESLIGA",
     "Botao NF: em repouso vale 1. Enquanto segura vale 0 → abre o contato em serie da L1 (quebra o selo: "
     "SISTEMA_ON = 0) e fecha o contato NF da L8 (RESET do ALARME)."),
    ("Caixa **MANUAL** de CH_MANUAL", "CH_MANUAL",
     "Marcada: na L6 o ramo AUTO (┤/CH_MANUAL├ ┤DEMANDA├) abre e o ramo MANUAL "
     "(┤CH_MANUAL├ ┤BT_BOMBA_MAN├ ┤/NIVEL_ALTO├) passa a valer. L11 acende LED_MANUAL."),
    ("Botao **segure** de BT_BOMBA_MAN", "BT_BOMBA_MAN",
     "So age com CH_MANUAL = 1 e SISTEMA_ON = 1 e ALARME = 0: BOMBA = 1 enquanto segura (L6). "
     "Intertravamento: com NIVEL_ALTO = 1 o contato NF abre e a bomba nao liga."),
    ("Botao **Ligar**", "CMD_LIGA_REM",
     "Pulso da tela. Mesmo efeito do BT_LIGA na L1 (ramo em paralelo). A L12 zera o bit no mesmo ciclo."),
    ("Botao **Desligar**", "CMD_DESL_REM",
     "Pulso da tela. Contato NF em serie na L1 abre → SISTEMA_ON = 0. A L13 zera o bit."),
    ("Botao **Reconhecer**", "CMD_RECONHECE",
     "Pulso da tela. Fecha o ramo da L8 → RESET do ALARME. A L14 zera o bit."),
    ("Campo **SP_MIN** + Enviar", "SP_MIN",
     "Tela converte % → valor bruto e escreve %QW3. L2 passa a comparar NIVEL_RAW <= novo SP_MIN."),
    ("Campo **SP_MAX** + Enviar", "SP_MAX",
     "Escreve %QW4. L3 passa a comparar NIVEL_RAW >= novo SP_MAX."),
]


def expressao(linha):
    m = dict(VALOR_INICIAL)
    txt = "".join(txt for txt, _ in linha.logica.segmentos(m))
    return re.sub(r"=\d+(?=[ \]])", "", txt).replace("|", "\\|")    # tira os valores ao vivo


def quem_escreve(tag):
    t = TAG[tag]
    externo = {"entrada": "botao do painel (campo)", "analogica": "sensor (processo simulado)",
               "comando": "tela (pulso, Modbus FC05)", "setpoint": "tela (Modbus FC06)"}.get(t.papel)
    partes = [p for p in (ladder.descrever_escrita(tag), externo) if p and p != "-"]
    return " + ".join(partes)


def modbus(tag):
    """Endereco Modbus (mesmo mapa do OpenPLC) e funcoes usadas: 'coil 8 (FC01/FC05)'."""
    t = TAG[tag]
    area, fc = {"di": ("entrada", "FC02"), "coil": ("coil", "FC01"),
                "ir": ("input reg", "FC04"), "hr": ("holding", "FC03")}[t.area]
    if t.papel == "comando":
        fc += "/FC05"
    elif t.papel == "setpoint":
        fc += "/FC06"
    return f"{area} {t.indice} ({fc})"


def lista(nums):
    return ", ".join(f"L{n}" for n in nums) or "—"


def gerar():
    out = ["# Matriz de rastreabilidade — Interface ↔ Ladder", "",
           "> **Arquivo gerado** por `python -m src.gerar_matriz` a partir de `src/tags.py` e `src/clp/ladder.py`.",
           "> A tabela do Ladder em Python e conferida contra o `plc.xml` pelo teste `tests/test_ladder.py`.",
           "> A tela fala com o CLP simulado por **Modbus TCP** (127.0.0.1:502); o mapa Modbus e conferido por `tests/test_modbus.py`.",
           "> Botoes do painel e sensor sao o *campo* (fios nas entradas): no Modbus, entradas sao so leitura.",
           "> Nao edite a mao: altere o codigo e gere de novo.", "",
           "Legenda: **L** = linha (rung) do Ladder · NA `┤ ├` · NF `┤/ ├` · `( )` bobina · `(S)` SET · `(R)` RESET", "",
           "## 1. Controles da tela → tag → Ladder", "",
           "| Controle na tela | Tag (Ladder) | Endereco IEC | Modbus | Lido em | Escrito por | O que acontece |",
           "|---|---|---|---|---|---|---|"]
    for ctrl, tag, efeito in CONTROLES:
        t = TAG[tag]
        out.append(f"| {ctrl} | `{tag}` | `{t.endereco}` | {modbus(tag)} | "
                   f"{lista(ladder.linhas_que_leem(tag))} | {quem_escreve(tag)} | {efeito} |")
    out += ["| Caixa **Falha: bomba gira a seco** | — (processo, fora do CLP) | — | — | — | — | "
            "Agua para de entrar. Com BOMBA = 1 por 60 s o TON_SECO da L7 da SET em ALARME; "
            "no ciclo seguinte o NF ┤/ALARME├ da L6 abre e a bomba desliga. |", "",
            "## 2. Todas as tags", "",
            "| Tag | Endereco | Modbus | Papel | Descricao | Lida em | Escrita por |",
            "|---|---|---|---|---|---|---|"]
    for t in TAGS:
        out.append(f"| `{t.nome}` | `{t.endereco}` | {modbus(t.nome)} | {t.papel} | "
                   f"{t.descricao} | {lista(ladder.linhas_que_leem(t.nome))} | {quem_escreve(t.nome)} |")
    out += ["", "## 3. As 14 linhas do Ladder", "",
            "| Linha | O que faz | Logica (esquerda → direita) | Bobina | plc.xml (localId) |",
            "|---|---|---|---|---|"]
    for ln in ladder.LINHAS:
        out.append(f"| L{ln.num} | {ln.titulo} | `{expressao(ln)}` | `{ln.bobina.texto()}` | "
                   f"comentario {ln.comentario_id}, bobina {ln.bobina.id} |")
    out += ["", "## 4. Cruzamento tag × linha", "",
            "`L` = a linha le a tag (contato/comparador) · `B` = bobina comum · `S` = SET · `R` = RESET", "",
            "| Tag | " + " | ".join(f"L{l.num}" for l in ladder.LINHAS) + " |",
            "|---|" + "---|" * len(ladder.LINHAS)]
    for t in TAGS:
        cel = []
        for ln in ladder.LINHAS:
            c = ""
            if t.nome in ln.logica.tags():
                c += "L"
            if ln.bobina.tag == t.nome:
                c += {"": "B", "set": "S", "reset": "R"}[ln.bobina.tipo]
            cel.append(c)
        out.append(f"| `{t.nome}` | " + " | ".join(cel) + " |")
    out.append("")
    destino = RAIZ / "docs" / "MATRIZ_RASTREABILIDADE.md"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text("\n".join(out), encoding="utf-8")
    print(f"gerado: {destino}")


if __name__ == "__main__":
    gerar()
