"""
PAINEL DE RASTREIO - mostra as 14 linhas do Ladder AO VIVO, como o modo online do OpenPLC.

  verde        = contato FECHADO (deixa passar energia)
  cinza        = contato ABERTO (bloqueia)
  azul         = bobina energizada
  amarelo      = tag em destaque (passe o mouse sobre um botao/lampada da tela)

Clique em uma linha para ver o PORQUE ela esta (ou nao esta) energizada.
Os desenhos sao gerados da propria tabela src/clp/ladder.py: nao existe uma segunda copia da logica.
"""
import re
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from src.clp import ladder
from src.interface.estilo import COR
from src.tags import TAG


def onde_atua(tag):
    """'lido em L1, L8 · escrito em L7 (SET), L8 (RESET)'."""
    partes = []
    lidas = ladder.linhas_que_leem(tag)
    if lidas:
        partes.append("lido em " + ", ".join(f"L{n}" for n in lidas))
    if ladder.linhas_que_escrevem(tag):
        partes.append("escrito em " + ladder.descrever_escrita(tag))
    return " · ".join(partes)


class PainelRastreio(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, style="P.TFrame", padding=10)
        cab = ttk.Frame(self, style="P.TFrame")
        cab.pack(fill="x")
        ttk.Label(cab, text="Ladder ao vivo  (CLP_Nivel_Agua/plc.xml)", style="T.TLabel").pack(side="left")
        ttk.Label(cab, text="verde = contato fechado · cinza = aberto · azul = bobina ligada · clique numa linha",
                  style="End.TLabel").pack(side="right")
        # fontes que crescem/encolhem com a largura do painel (projetor x notebook)
        self.f_normal = tkfont.Font(family="Consolas", size=9)
        self.f_negrito = tkfont.Font(family="Consolas", size=9, weight="bold")
        self.f_titulo = tkfont.Font(family="Consolas", size=8)
        self.txt = tk.Text(self, height=28, font=self.f_normal, wrap="none", relief="flat", bg="#fbfcfd",
                           cursor="hand2", padx=6, pady=4)
        self.txt.pack(fill="both", expand=True, pady=(4, 4))
        t = self.txt
        t.tag_configure("titulo", foreground=COR["suave"], font=self.f_titulo)
        t.tag_configure("num_on", foreground="white", background=COR["ok"], font=self.f_negrito)
        t.tag_configure("num_off", foreground=COR["tinta"], background=COR["off"], font=self.f_negrito)
        t.tag_configure("passa", foreground=COR["passa_fg"], background=COR["passa_bg"], font=self.f_negrito)
        t.tag_configure("bloq", foreground=COR["bloq_fg"])
        t.tag_configure("neutro", foreground=COR["linha"])
        t.tag_configure("bob_on", foreground="white", background=COR["agua"], font=self.f_negrito)
        t.tag_configure("bob_off", foreground=COR["suave"])
        t.tag_configure("sel", background="#eef2f6")
        t.tag_configure("destaque", background=COR["destaque"], foreground=COR["tinta"])
        t.tag_raise("destaque")
        t.bind("<Button-1>", self._clique)

        self.lbl_info = ttk.Label(self, style="P.TLabel", foreground=COR["tinta"], wraplength=820,
                                  font=("Segoe UI", 9, "bold"))
        self.lbl_info.pack(fill="x")
        self.lbl_explica = ttk.Label(self, style="P.TLabel", wraplength=820, justify="left", font=("Segoe UI", 10))
        self.lbl_explica.pack(fill="x", pady=(2, 0))
        self.bind("<Configure>", self._redimensionar)

        self.estado = None
        self.destaque = None
        self.selecionada = 6           # comeca explicando a linha da BOMBA

    # ------------------------------------------------------------------ eventos
    def _redimensionar(self, ev):
        for lbl in (self.lbl_info, self.lbl_explica):
            lbl.configure(wraplength=max(300, ev.width - 24))
        maior_linha = "0" * 118                       # a linha L01 tem ~118 caracteres
        tam = 7
        for t in range(8, 15):
            if tkfont.Font(family="Consolas", size=t, weight="bold").measure(maior_linha) <= ev.width - 40:
                tam = t
        if tam != self.f_normal.cget("size"):
            self.f_normal.configure(size=tam)
            self.f_negrito.configure(size=tam)
            self.f_titulo.configure(size=max(7, tam - 1))

    def _clique(self, ev):
        linha_txt = int(self.txt.index(f"@{ev.x},{ev.y}").split(".")[0])
        self.selecionada = (linha_txt - 1) // 2 + 1
        self._desenhar()
        return "break"

    def destacar(self, tag):
        self.destaque = tag
        if tag:
            t = TAG.get(tag)
            desc = f"{tag}  {t.endereco} · {t.descricao}" if t else tag
            self.lbl_info.configure(text=f"▶ {desc}  —  {onde_atua(tag) or 'nao usado no Ladder'}")
        else:
            self.lbl_info.configure(text="")
        self._desenhar()

    def atualizar(self, estado):
        self.estado = estado
        self._desenhar()

    # ------------------------------------------------------------------ desenho
    def _desenhar(self):
        m = self.estado
        if m is None:
            return
        t = self.txt
        t.configure(state="normal")
        t.delete("1.0", "end")
        padrao = re.compile(rf"\b{re.escape(self.destaque)}\b") if self.destaque else None
        for ln in ladder.LINHAS:
            energ = ln.logica.valor(m)
            ini = t.index("end-1c")
            t.insert("end", f"      {ln.titulo}   · plc.xml: comentario id {ln.comentario_id}, bobina id {ln.bobina.id}\n",
                     "titulo")
            t.insert("end", f" L{ln.num:02d} ", "num_on" if energ else "num_off")
            t.insert("end", " ")
            for texto, passa in ln.logica.segmentos(m):
                tags = ("neutro",) if passa is None else ("passa",) if passa else ("bloq",)
                if padrao and padrao.search(texto):
                    tags += ("destaque",)
                t.insert("end", texto, tags)
            t.insert("end", "──", "neutro")
            bob = ln.bobina
            tags = ("bob_on" if energ else "bob_off",)
            if padrao and padrao.search(bob.texto()):
                tags += ("destaque",)
            t.insert("end", bob.texto(), tags)
            t.insert("end", f"  {bob.tag}={int(m[bob.tag])}\n", "titulo")
            if ln.num == self.selecionada:
                t.tag_add("sel", ini, t.index("end-1c"))
        t.configure(state="disabled")
        self.lbl_explica.configure(text=self._explicacao(m))

    def _explicacao(self, m):
        ln = ladder.LINHAS[self.selecionada - 1]
        b = ln.bobina
        if ln.logica.valor(m):
            efeito = {"": f"bobina comum → {b.tag} = 1",
                      "set": f"SET → {b.tag} = 1 e FICA em 1 mesmo depois que a linha desenergizar",
                      "reset": f"RESET → {b.tag} = 0"}[b.tipo]
            txt = f"L{ln.num} ENERGIZADA: existe caminho fechado da esquerda ate a bobina. {efeito}."
        else:
            efeito = (f"bobina comum → {b.tag} = 0" if b.tipo == "" else
                      f"a bobina ({'S' if b.tipo == 'set' else 'R'}) nao age; {b.tag} mantem {int(m[b.tag])}")
            motivos = "; ".join(ln.logica.bloqueios(m))
            txt = f"L{ln.num} NAO energiza ({efeito}).  Bloqueado por: {motivos}."
        return txt + f"\nQuem mais escreve {b.tag}: {ladder.descrever_escrita(b.tag)}.  " \
                     f"Quem le {b.tag}: {', '.join(f'L{n}' for n in ladder.linhas_que_leem(b.tag)) or 'ninguem (saida)'}."
