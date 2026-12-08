import math, random, time, tkinter as tk

C, R, CELL = 120, 48, 13
RAMP = "rvjJfoSh4Gb6H8RM"
BG = "#03040a"

HOT0, HOT1 = "#fff8e6", "#ff9a3c"
DISK_DARK = "#4a1a06"
RING = "#ffffff"
SPARK_COLS = ["#8fd8ff", "#c9a6ff", "#ff9ad5", "#ffe9a8", "#9dffd2", "#ffffff"]

PH_A, PH_B, PH_C = 0.0, 2.4, 8.2

CX, CY = (C - 1) / 2.0, (R - 1) / 2.0
RS = 6.2
DISK_A, DISK_B = 44.0, 9.6
TILT = math.radians(9.0)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a = tuple(int(c1[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(c2[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(round(lerp(a[i], b[i], t))) for i in range(3))


def glyph(v):
    v = max(0.0, min(1.0, v))
    return RAMP[int(round(v * (len(RAMP) - 1)))]


class Hole:
    def __init__(self, root):
        self.cv = tk.Canvas(root, width=C * CELL, height=R * CELL, bg=BG,
                            highlightthickness=0)
        self.cv.pack()
        self.it = {}
        self.prev = {}
        self.font = ("Consolas", 13, "bold")
        for y in range(R):
            for x in range(C):
                self.it[(x, y)] = self.cv.create_text(
                    x * CELL + CELL / 2, y * CELL + CELL / 2, text="",
                    fill=BG, font=self.font)
        self.t0 = time.perf_counter()
        self.last = self.t0
        self.parts = []
        self.spawn_acc = 0.0
        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("<space>", lambda e: self.reset())
        self.cv.bind("<Button-1>", lambda e: self.reset())
        self.tick()

    def reset(self):
        self.t0 = time.perf_counter()
        self.parts = []
        self.spawn_acc = 0.0

    def spawn(self, t):
        """Рождение частицы на периферии: спиральный поток внутрь."""
        ang = random.uniform(0, 2 * math.pi)
        rad = random.uniform(46, 74)
        self.parts.append({
            "a": ang, "r": rad, "w": 0.0,
            "col": random.choice(SPARK_COLS),
            "life": 1.0, "tr": [],
            "spin": random.uniform(0.85, 1.15),
        })

    def step(self, dt, t):
        if PH_B - 0.6 <= t < PH_C:
            self.spawn_acc += dt * 95
            while self.spawn_acc >= 1.0:
                self.spawn_acc -= 1.0
                self.spawn(t)
        alive = []
        for p in self.parts:
            r = p["r"]
            v = 1.4 + 34.0 / max(2.0, r) ** 1.35
            p["r"] = r - v * dt * 3.1
            p["a"] += (1.2 + 26.0 / max(3.0, p["r"]) ** 0.9) * dt * p["spin"]
            p["tr"].append((p["a"], p["r"]))
            if len(p["tr"]) > 14:
                p["tr"].pop(0)
            if p["r"] > RS + 0.6:
                alive.append(p)
        self.parts = alive

    def cells(self, t):
        out = {}
        # ── фаза A: чёрный шар с белой обводкой ──────────────────────────
        if t < PH_A + 1.4:
            k = min(1.0, t / 1.2)
            rad = 1.0 + (RS - 1.0) * (k ** 0.7)
            for y in range(R):
                for x in range(C):
                    dx, dy = x - CX, y - CY
                    d = math.hypot(dx, dy)
                    if d < rad - 0.6:
                        out[(x, y)] = ("", BG)
                    elif d < rad:
                        out[(x, y)] = (glyph(0.95), RING)
                    elif d < rad + 1.1:
                        out[(x, y)] = (glyph(0.35), "#7f8fa6")
            return out

        # ── фаза B: центрифуга ───────────────────────────────────────────
        if t < PH_C:
            k = min(1.0, (t - PH_A) / (PH_C - PH_A))
            for p in self.parts:
                for i, (a, r) in enumerate(p["tr"]):
                    x = int(round(CX + math.cos(a) * r))
                    y = int(round(CY + math.sin(a) * r * 0.92))
                    if 0 <= x < C and 0 <= y < R:
                        f = (i + 1) / len(p["tr"])
                        out[(x, y)] = (glyph(0.25 + 0.7 * f * (0.5 + 0.5 * k)), p["col"])
                x = int(round(CX + math.cos(p["a"]) * p["r"]))
                y = int(round(CY + math.sin(p["a"]) * p["r"] * 0.92))
                if 0 <= x < C and 0 <= y < R:
                    out[(x, y)] = (glyph(0.95), p["col"])
            # спиральные рукава пыли
            for i in range(420):
                a0 = i * 0.618
                rr = 6.5 + (i % 26) * 1.35
                aa = a0 + t * (1.4 + 12.0 / rr)
                x = int(round(CX + math.cos(aa) * rr))
                y = int(round(CY + math.sin(aa) * rr * 0.92))
                if 0 <= x < C and 0 <= y < R:
                    out.setdefault((x, y), (glyph(0.26 + 0.22 * k), mix("#1d4a63", "#63b6d6", 0.35 + 0.45 * k)))
            self._shadow(out, t, ring_k=0.5 + 0.5 * k)
            return out

        # ── фаза C: диск аккреции ────────────────────────────────────────
        ca, sa = math.cos(TILT), math.sin(TILT)
        span = int(DISK_A) + 2
        for y in range(max(0, int(CY) - int(DISK_B) - 3), min(R, int(CY) + int(DISK_B) + 4)):
            for x in range(max(0, int(CX) - span), min(C, int(CX) + span + 1)):
                sh = self._disk_shade(x, y, ca, sa, t)
                if sh is not None:
                    out[(x, y)] = sh
        self._shadow(out, t, ring_k=1.0)
        # линзированная дуга над тенью
        for i in range(110):
            a = math.pi * (1.06 + 0.88 * i / 109.0)
            rr = RS * 1.30
            x = int(round(CX + math.cos(a) * rr))
            y = int(round(CY + math.sin(a) * rr * 0.98))
            if 0 <= x < C and 0 <= y < R:
                out[(x, y)] = (glyph(0.42 + 0.20 * math.sin(i * 0.55 + t * 2.4)), "#ff9f52")
        return out

    def _disk_shade(self, x, y, ca, sa, t):
        """Яркость и цвет клетки диска: горячий внутренний край, тёмная периферия."""
        dx, dy = x - CX, y - CY
        u = (dx * ca + dy * sa) / DISK_A
        v = (-dx * sa + dy * ca) / DISK_B
        rho = math.hypot(u, v)
        if rho > 1.32:
            return None
        if rho > 1.0:
            kk = (rho - 1.0) / 0.32
            v = 0.20 * (1.0 - kk) ** 1.6
            if v < 0.03:
                return None
            return (glyph(v), mix(BG, "#8a3a12", 0.55 * (1.0 - kk)))
        if rho < 0.16:
            return None
        k = (rho - 0.16) / 0.84
        glow = (1.0 - k) ** 1.25
        wave = 0.72 + 0.28 * math.sin(u * 5.5 - t * 1.9 + 1.7 * math.sin(v * 3.1 + t * 0.5))
        dopp = 1.0 + 0.34 * (-u)
        inner = 1.0 + 0.85 * math.exp(-((k - 0.06) / 0.15) ** 2)
        heat = max(0.0, min(1.0, (0.34 + 0.66 * glow * wave * dopp) * inner))
        if heat < 0.02:
            return None
        col = mix(DISK_DARK, mix(HOT1, HOT0, heat ** 1.1), 0.62 + 0.38 * heat)
        return (glyph(0.30 + 0.70 * heat), col)

    def _ring(self, out, t):
        for y in range(max(0, int(CY) - 9), min(R, int(CY) + 10)):
            for x in range(max(0, int(CX) - 9), min(C, int(CX) + 10)):
                dx, dy = x - CX, y - CY
                d = math.hypot(dx, dy)
                if RS - 0.2 <= d < RS + 0.85:
                    flick = 0.86 + 0.14 * math.sin(t * 6.5 + math.atan2(dy, dx) * 3.0)
                    out[(x, y)] = (glyph(0.97 * flick), RING)
                elif RS + 0.85 <= d < RS + 1.7:
                    out[(x, y)] = (glyph(0.34), "#b4703c")

    def _shadow(self, out, t, ring_k=1.0):
        for y in range(max(0, int(CY) - 9), min(R, int(CY) + 10)):
            for x in range(max(0, int(CX) - 9), min(C, int(CX) + 10)):
                dx, dy = x - CX, y - CY
                d = math.hypot(dx, dy)
                if d < RS:
                    out[(x, y)] = ("", BG)
                elif d < RS + 0.9:
                    flick = 0.82 + 0.18 * math.sin(t * 6.0 + math.atan2(dy, dx) * 3.0)
                    out[(x, y)] = (glyph(0.98 * flick * ring_k), RING if ring_k > 0.8 else "#dfe9ff")
                elif d < RS + 1.9:
                    out[(x, y)] = (glyph(0.42 * ring_k), "#c98a4a")

    def draw(self, t):
        cur = self.cells(t)
        for k, v in cur.items():
            if self.prev.get(k) != v:
                self.cv.itemconfigure(self.it[k], text=v[0], fill=v[1])
                self.prev[k] = v
        for k in list(self.prev.keys()):
            if k not in cur:
                self.cv.itemconfigure(self.it[k], text="", fill=BG)
                del self.prev[k]

    def tick(self):
        now = time.perf_counter()
        dt = min(0.05, now - self.last)
        self.last = now
        t = now - self.t0
        self.step(dt, t)
        self.draw(t)
        self.cv.after(16, self.tick)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Aivora black hole")
    root.configure(bg=BG)
    Hole(root)
    root.mainloop()
