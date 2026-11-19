"""Desenho do reservatorio e do grafico nivel x tempo (so visualizacao)."""
from src.config import JANELA_GRAFICO
from src.extras.calibracao import pct
from src.interface.estilo import COR


def desenhar_tanque(c, cfg, est):
    c.delete("all")
    x0, y0, x1, y1 = 70, 15, 160, 215
    if est is not None:
        ya = y1 - (y1 - y0) * pct(cfg, est["NIVEL_RAW"]) / 100
        c.create_rectangle(x0, ya, x1, y1, fill=COR["agua"], outline="")
        for tag, nome in (("SP_MAX", "SP_MAX"), ("SP_MIN", "SP_MIN")):
            yy = y1 - (y1 - y0) * pct(cfg, est[tag]) / 100
            c.create_line(x0 - 6, yy, x1 + 6, yy, fill=COR["alarme"], dash=(4, 3), width=2)
            c.create_text(x1 + 9, yy, text=nome, anchor="w", fill=COR["alarme"], font=("Segoe UI", 8, "bold"))
        c.create_oval(8, y1 - 28, 36, y1, fill=COR["agua"] if est["BOMBA"] else COR["off"], outline=COR["tinta"])
        c.create_text(22, y1 - 14, text="B", fill="white", font=("Segoe UI", 10, "bold"))
        c.create_line(22, y1 - 28, 22, y0 - 6, x0 + 18, y0 - 6, x0 + 18, y0 + 6, fill=COR["tinta"], width=3)
    c.create_rectangle(x0, y0, x1, y1, outline=COR["tinta"], width=3)
    for k in range(0, 101, 25):
        c.create_text(x0 - 5, y1 - (y1 - y0) * k / 100, text=f"{k}", anchor="e", fill=COR["suave"], font=("Segoe UI", 7))


def desenhar_grafico(c, cfg, hist, est):
    c.delete("all")
    w, h = c.winfo_width(), c.winfo_height()
    if w < 50 or not hist:
        return
    ml, mr, mt, mb = 34, 10, 8, 18
    X = lambda t: ml + (w - ml - mr) * (1 - (est.instante - t) / JANELA_GRAFICO)
    Y = lambda p: mt + (h - mt - mb) * (1 - p / 100)
    for k in range(0, 101, 25):
        c.create_line(ml, Y(k), w - mr, Y(k), fill="#e4e7eb")
        c.create_text(ml - 4, Y(k), text=f"{k}%", anchor="e", fill=COR["suave"], font=("Segoe UI", 7))
    for s in range(0, JANELA_GRAFICO + 1, 30):
        c.create_text(X(est.instante - s), h - 7, text=f"-{s}s" if s else "agora", fill=COR["suave"], font=("Segoe UI", 7))
    pts = list(hist)
    for (t0, _, b), (t1, _, _) in zip(pts, pts[1:]):
        if b:
            c.create_rectangle(X(t0), mt, X(t1), h - mb, fill="#e3effa", outline="")
    for tag in ("SP_MIN", "SP_MAX"):
        y = Y(pct(cfg, est[tag]))
        c.create_line(ml, y, w - mr, y, fill=COR["alarme"], dash=(4, 3))
    if len(pts) > 1:
        c.create_line(*[v for t, p, _ in pts for v in (X(t), Y(p))], fill=COR["agua"], width=2)
