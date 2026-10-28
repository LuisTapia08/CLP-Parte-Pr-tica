"""Desenho do reservatorio e do grafico nivel x tempo nos Canvas da tela."""
from src.modules.calibracao.main import pct
from src.shared.constants import COR, JANELA_GRAFICO


def desenhar_tanque(c, cfg, est):
    c.delete("all")
    x0, y0, x1, y1 = 80, 20, 190, 310
    if est is not None:
        p = pct(cfg, est.nivel_raw)
        ya = y1 - (y1 - y0) * p / 100
        c.create_rectangle(x0, ya, x1, y1, fill=COR["agua"], outline="")
        for raw, nome in [(est.sp_max, "MAX"), (est.sp_min, "MIN")]:
            yy = y1 - (y1 - y0) * pct(cfg, raw) / 100
            c.create_line(x0 - 8, yy, x1 + 8, yy, fill=COR["alarme"], dash=(4, 3), width=2)
            c.create_text(x1 + 12, yy, text=nome, anchor="w", fill=COR["alarme"], font=("Segoe UI", 9, "bold"))
        # bomba
        c.create_oval(10, y1 - 30, 40, y1, fill=COR["agua"] if est.bomba else COR["off"], outline=COR["tinta"])
        c.create_text(25, y1 - 15, text="B", fill="white", font=("Segoe UI", 10, "bold"))
        c.create_line(25, y1 - 30, 25, y0 - 8, x0 + 20, y0 - 8, x0 + 20, y0 + 6, fill=COR["tinta"], width=3)
    c.create_rectangle(x0, y0, x1, y1, outline=COR["tinta"], width=3)
    for k in range(0, 101, 25):
        yy = y1 - (y1 - y0) * k / 100
        c.create_text(x0 - 6, yy, text=f"{k}", anchor="e", fill=COR["suave"], font=("Segoe UI", 8))


def desenhar_grafico(c, cfg, hist, est):
    c.delete("all")
    w, h = c.winfo_width(), c.winfo_height()
    if w < 50 or not hist:
        return
    ml, mr, mt, mb = 40, 26, 10, 22
    X = lambda t: ml + (w - ml - mr) * (1 - (est.instante - t) / JANELA_GRAFICO)
    Y = lambda p: mt + (h - mt - mb) * (1 - p / 100)
    for k in range(0, 101, 25):
        c.create_line(ml, Y(k), w - mr, Y(k), fill="#e4e7eb")
        c.create_text(ml - 6, Y(k), text=f"{k}%", anchor="e", fill=COR["suave"], font=("Segoe UI", 8))
    for s in range(0, JANELA_GRAFICO + 1, 30):
        c.create_text(X(est.instante - s), h - 8, text=f"-{s}s" if s else "agora", fill=COR["suave"], font=("Segoe UI", 8))
    pts = list(hist)
    for (t0, _, b), (t1, _, _) in zip(pts, pts[1:]):
        if b:
            c.create_rectangle(X(t0), mt, X(t1), h - mb, fill="#e3effa", outline="")
    for raw in (est.sp_min, est.sp_max):
        c.create_line(ml, Y(pct(cfg, raw)), w - mr, Y(pct(cfg, raw)), fill=COR["alarme"], dash=(4, 3))
    if len(pts) > 1:
        c.create_line(*[v for t, p, _ in pts for v in (X(t), Y(p))], fill=COR["agua"], width=2)
