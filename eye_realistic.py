import math, random, tkinter as tk

C, R, CELL = 104, 40, 12
EW, EH = 58.0, 24.0
IR, PMAX, PMIN, GMAX = 10.5, 4.0, 1.9, 0.38
# Плотность глифов замерена рендером моноширинного шрифта: строго по возрастанию.
RAMP = "rvjJfoSh4Gb6H8RM"
BG = "#04060a"
SC, SH, VN = "#ece5dd", "#9aa4ad", "#c9a9a6"
ID, IL, IC = "#0a2028", "#2b8f96", "#39d7c8"
PUP, HI, LASH = "#0b1a22", "#ffffff", "#04070a"
NL = len(RAMP) - 1

def _hash(a, b):
    v = math.sin(a * 127.1 + b * 311.7) * 43758.5453
    return v - math.floor(v)

def _lid(u, lid):
    b = max(0.0, 1.0 - u * u)
    up = (b ** 0.62) * (1.0 + 0.09 * u + 0.035 * math.sin(u * 3.1))
    lo = (b ** 0.86) * (1.0 - 0.06 * u - 0.025 * math.cos(u * 2.3))
    return (up - lo) * 0.5, (up + lo) * 0.5 * max(0.015, lid)

def shade(x, y, gx, gy, lid, pr):
    cx, cy = (C - 1) * 0.5, (R - 1) * 0.5
    u = (x - cx) / (EW * 0.5)
    if u <= -1.0 or u >= 1.0:
        return 0.0, None
    c, h = _lid(u, lid)
    v = (y - cy) / (EH * 0.5)
    e = (v - c) / h
    if e <= -1.0 or e >= 1.0:
        return 0.0, None
    iu = gx * GMAX * 0.5
    iv = gy * GMAX * 0.5 * 0.9
    du = (u - iu) / (IR / (EW * 0.5))
    dv = (v - iv) / (IR / (EH * 0.5) * 1.18)
    d = math.hypot(du, dv)
    a = math.atan2(dv, du)
    pn = pr / IR
    hs = math.hypot(du + 0.30, dv + 0.34)
    if hs < 0.19:
        return 1.0 - 0.50 * (hs / 0.19) ** 2, HI
    hs2 = math.hypot(du - 0.30, dv - 0.34)
    if hs2 < 0.10:
        return 0.90 - 0.35 * (hs2 / 0.10), HI
    lidsh = 1.0 - 0.30 * max(0.0, -(e + 0.50)) / 0.50
    if d <= pn:
        return 0.07 * lidsh, PUP
    if d <= 1.0:
        k = d
        f = (0.55 * math.sin(a * 13.0 + 0.6 * math.sin(a * 5.0))
             + 0.45 * math.sin(a * 29.0 + 1.3 * k + 0.4 * math.sin(a * 7.0)))
        val = 0.25 + 0.09 * (1.0 - k) + 0.05 * f
        val *= lidsh
        if k > 0.88:
            return 0.04 + 0.06 * (1.0 - k) / 0.12, ID
        if k > 0.74:
            val *= 1.0 - 0.55 * ((k - 0.74) / 0.14)
        return val, (IL if f > 0.0 else IC)
    if d <= 1.14:
        t = (d - 1.0) / 0.14
        return 0.20 * (1.0 - t), ID
    ae = abs(e)
    rim = max(0.0, 1.0 - ae) ** 0.36
    cu = abs(u)
    fade = 1.0
    if cu > 0.86:
        fade = max(0.0, 1.0 - ((cu - 0.86) / 0.14) ** 1.5)
    val = (0.50 + 0.06 * (1.0 - e * e)) * (0.84 + 0.16 * rim) * fade
    val *= 1.0 - 0.22 * math.exp(-((d - 1.0) / 0.55) ** 2)
    if e < -0.45:
        val *= 1.0 - 0.40 * ((-e - 0.45) / 0.55) ** 1.2
    if cu > 0.86 and e < 0.0:
        val *= 1.0 - 0.30 * ((cu - 0.86) / 0.14)
    n = _hash(round(u * 28), round(e * 20))
    if n > 0.95 and cu > 0.40:
        return val * 0.78, VN
    return val, (SH if e < -0.38 else SC)

def frame(gx, gy, lid, pr):
    g = [[("", BG) for _ in range(C)] for _ in range(R)]
    cx, cy = (C - 1) * 0.5, (R - 1) * 0.5
    if lid < 0.10:
        # Закрытое веко: мягкая дуга с ресничной кромкой и тенью под ней.
        for x in range(C):
            u = (x - cx) / (EW * 0.5)
            if abs(u) > 0.98:
                continue
            b = max(0.0, 1.0 - u * u)
            yy = int(round(cy - 2.9 * b ** 0.7 + 0.5 * u))
            for dy, ch, col in ((0, "l", LASH), (1, "i", LASH), (2, "r", "#16222b")):
                y2 = yy + dy
                if 0 <= y2 < R:
                    g[y2][x] = (ch, col)
            if abs(u) < 0.90 and _hash(x, 9.1) > 0.86 and yy - 1 >= 0:
                g[yy - 1][x] = ("i", LASH)
        return g
    for y in range(R):
        for x in range(C):
            acc, col = 0.0, None
            for sy in (0.25, 0.75):
                for sx in (0.25, 0.75):
                    v, c = shade(x - 0.5 + sx, y - 0.5 + sy, gx, gy, lid, pr)
                    acc += v
                    if c is not None and v > 0.0:
                        col = c
            s = acc * 0.25
            if s > 0.03 and col is not None:
                g[y][x] = (RAMP[min(NL, int(s * NL + 0.5))], col)
    if lid > 0.30:
        for x in range(1, C - 1):
            u = (x - cx) / (EW * 0.5)
            if abs(u) > 0.90:
                continue
            c, h = _lid(u, lid)
            top = int(round((c - h) * (EH * 0.5) + cy))
            if 0 <= top < R:
                g[top][x] = ("l", LASH)
                tip = _hash(x, 3.7)
                if tip > 0.82 and top - 2 >= 0 and abs(u) < 0.84:
                    g[top - 1][x] = ("i", LASH)
                    if tip > 0.93:
                        g[top - 2][x] = ("r", LASH)
            low = int(round((c + h) * (EH * 0.5) + cy))
            if 0 <= low < R:
                g[low][x] = ("r", "#16222b")
    return g

class Eye:
    def __init__(s, root):
        root.configure(bg=BG)
        root.title("Eye")
        s.cv = tk.Canvas(root, bg=BG, highlightthickness=0)
        s.cv.pack(fill="both", expand=True)
        s.it = {(x, y): s.cv.create_text(x * CELL + 7, y * CELL + 7, text="",
                                         font=("Consolas", 12), fill=BG)
                for y in range(R) for x in range(C)}
        s.dr = {}
        s.gx = s.gy = s.tx = s.ty = 0.0
        s.op = s.opt = 1.0
        s.pr = s.prt = PMAX
        s.bt = -1.0
        s.nb = 2.0
        s.hov = False
        s.br = 0.0
        s.cv.bind("<Motion>", s.move)
        s.cv.bind("<Button-1>", lambda e: s.blink())
        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("<space>", lambda e: s.blink())
        s.tick()

    def move(s, e):
        cx, cy = C * CELL * 0.5, R * CELL * 0.5
        dx, dy = (e.x - cx) / (C * CELL * 0.5), (e.y - cy) / (R * CELL * 0.5)
        n = math.hypot(dx, dy) or 1.0
        k = min(1.0, n * 1.6)
        s.tx, s.ty = dx / n * k, dy / n * k
        irx = (C * 0.5 + s.gx * EW * 0.5 * GMAX) * CELL
        iry = (R * 0.5 + s.gy * EH * 0.5 * GMAX * 0.9) * CELL
        d = math.hypot(e.x - irx, e.y - iry) / CELL
        s.hov = d < 5.0
        s.prt = PMIN if d < 3.6 else (PMIN + 0.7 if d < 7.0 else PMAX)

    def blink(s):
        if s.bt < 0:
            s.bt = 0.0

    def tick(s):
        s.br += 0.016
        s.gx += (s.tx - s.gx) * 0.18
        s.gy += (s.ty - s.gy) * 0.18
        s.pr += (s.prt - s.pr) * 0.14
        if s.bt < 0:
            s.nb -= 0.016
            if s.nb <= 0:
                s.blink()
                s.nb = random.uniform(2.2, 6.5)
            s.opt = 1.0
        else:
            s.bt += 0.016 / 0.13
            p = min(1.0, s.bt)
            s.opt = 1.0 - math.sin(p * math.pi) ** 1.25
            if s.bt >= 1:
                s.bt, s.opt = -1.0, 1.0
        s.op += (s.opt * (0.90 if s.hov else 1.0) - s.op) * 0.45
        lid = min(1.0, max(0.0, s.op) * (1.0 + 0.012 * math.sin(s.br * 1.1)))
        g = frame(s.gx, s.gy, lid, s.pr)
        for y in range(R):
            for x in range(C):
                v = g[y][x]
                if s.dr.get((x, y)) != v:
                    s.cv.itemconfigure(s.it[(x, y)], text=v[0], fill=v[1])
                    s.dr[(x, y)] = v
        s.cv.after(16, s.tick)

if __name__ == "__main__":
    r = tk.Tk()
    Eye(r)
    r.mainloop()
