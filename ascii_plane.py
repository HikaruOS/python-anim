import math, random, time, tkinter as tk

C, R, CELL = 120, 48, 12
RAMP = "rvjJfoSh4Gb6H8RM"
BG = "#04070c"
BODY, WING, GLASS = "#e6f6ff", "#86cbe6", "#ffffff"
TR0, TR1 = "#7ff8ea", "#12455c"
SPARK = "#9fe8ff"

MAX_SPEED = 30.0
SPRING = 2.2
DAMP = 2.6
TRAIL_LIFE = 14.0
TRAIL_MAX = 160
TRAIL_STEP = 0.5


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


# ── Детальный силуэт (вид сверху, нос вверху) ────────────────────────────
# Полуширины по строкам: фюзеляж, законцовка крыла, начало мотогондолы.
_PLANE_ROWS = [
    (0.5, 0.0, 0.0), (1.4, 0.0, 0.0), (1.4, 0.0, 0.0), (2.4, 0.0, 0.0),
    (2.5, 0.0, 0.0), (2.5, 0.0, 0.0), (2.5, 0.0, 0.0), (2.5, 0.0, 0.0),
    (2.5, 0.0, 0.0), (2.5, 3.2, 0.0), (2.5, 5.2, 0.0), (2.5, 7.2, 0.0),
    (2.5, 8.8, 3.2), (2.5, 10.0, 3.4), (2.5, 10.4, 3.5), (2.5, 10.4, 3.5),
    (2.5, 9.6, 3.4), (2.5, 7.8, 3.2), (2.5, 5.8, 0.0), (2.5, 3.2, 0.0),
    (2.4, 0.0, 0.0), (2.2, 0.0, 0.0), (2.0, 0.0, 0.0), (1.9, 4.6, 0.0),
    (1.8, 4.2, 0.0), (1.6, 3.2, 0.0), (1.4, 0.0, 0.0), (1.1, 0.0, 0.0),
    (0.8, 0.0, 0.0), (0.4, 0.0, 0.0),
]
_MAT = {
    "F": (0.66, "#eaf7ff"),  # фюзеляж
    "C": (0.95, "#ffffff"),  # кабина
    "W": (0.48, "#8fd2ea"),  # крыло
    "E": (0.82, "#dcf1ff"),  # мотогондола
    "T": (0.42, "#79c0dd"),  # стабилизатор
    "V": (0.60, "#e2f4ff"),  # киль
    "L": (0.98, "#ffffff"),  # огни на законцовках
}
PLANE_SCALE = 0.66


def _sprite():
    """Вид сверху: тонкий фюзеляж, стреловидное крыло с хордой, стабилизатор, киль."""
    W, H = 27, 32
    cx = W // 2
    rows = [["." for _ in range(W)] for _ in range(H)]
    for r in range(H):
        for c in range(W):
            a = abs(c - cx)
            if r <= 7:
                fh = 0.45 + 1.05 * (r / 7.0) ** 0.5
            elif r >= 26:
                fh = 1.5 * max(0.0, 1.0 - ((r - 26) / 6.5) ** 1.4)
            else:
                fh = 1.5
            ch = "F" if a <= fh else "."
            if 1.0 < a <= 13.0:
                le = 9.0 + 0.75 * (a - 1.0)
                chord = 6.0 - 0.24 * (a - 1.0)
                if le <= r <= le + chord:
                    ch = "W"
            if 4.0 <= a <= 5.6 and 13.0 <= r <= 19.5:
                ch = "E"
            if 1.0 < a <= 5.2:
                lt = 25.0 + 0.70 * (a - 1.0)
                if lt <= r <= lt + 2.0 - 0.10 * (a - 1.0):
                    ch = "T"
            if ch == "F" and r <= 3 and a <= 1.0:
                ch = "C"
            if r >= 28 and a <= 0.6:
                ch = "V"
            if a >= 11.5 and 17 <= r <= 22:
                ch = "L"
            rows[r][c] = ch
    return rows


_SPRITE = _sprite()
_SH, _SW = len(_SPRITE), len(_SPRITE[0])


def _rotations():
    """16 повёрнутых копий спрайта: целые клетки, без размытия сэмплингом."""
    base = _SPRITE
    H, W = len(base), len(base[0])
    cx, cy = W / 2.0, H / 2.0
    rad = int(math.hypot(W, H) / 2.0) + 2
    cache = []
    for k in range(16):
        th = k * math.pi / 8.0
        ca, sa = math.cos(th), math.sin(th)
        cells = {}
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                hit = 0
                mat = {}
                for oy in (0.25, 0.75):
                    for ox in (0.25, 0.75):
                        fx, fy = dx + ox, dy + oy
                        f = fx * ca + fy * sa
                        sl = -fx * sa + fy * ca
                        rr = int(cy - f / PLANE_SCALE)
                        cc = int(cx + sl / PLANE_SCALE)
                        if 0 <= rr < H and 0 <= cc < W:
                            ch = base[rr][cc]
                            if ch != ".":
                                hit += 1
                                mat[ch] = mat.get(ch, 0) + 1
                if hit:
                    ch = max(mat, key=mat.get)
                    base_v, col = _MAT[ch]
                    cov = hit / 4.0
                    v = base_v * (0.55 + 0.45 * cov)
                    if cov < 0.5:
                        v *= 0.72
                    cells[(dx, dy)] = (glyph(v), col)
        cache.append(cells)
    return cache


_ROT = _rotations()


def plane_cells(px, py, ang):
    k = int(round(ang / (math.pi / 8.0))) % 16
    ox, oy = int(round(px)), int(round(py))
    out = {}
    for (dx, dy), cell in _ROT[k].items():
        x, y = ox + dx, oy + dy
        if 0 <= x < C and 0 <= y < R:
            out[(x, y)] = cell
    return out


class Plane:
    def __init__(self, root):
        self.cv = tk.Canvas(root, width=C * CELL, height=R * CELL,
                            bg=BG, highlightthickness=0)
        self.cv.pack()
        self.it = {}
        self.prev = {}
        for y in range(R):
            for x in range(C):
                self.it[(x, y)] = self.cv.create_text(
                    x * CELL + CELL / 2, y * CELL + CELL / 2, text="",
                    fill=BG, font=("Consolas", int(CELL * 0.92)))
        self.px, self.py = C / 2.0, R / 2.0
        self.vx = self.vy = 0.0
        self.tx, self.ty = self.px, self.py
        self.ang = 0.0
        self.trail = []
        self.sparks = []
        self.last = time.perf_counter()
        self.cv.bind("<Motion>", self.on_move)
        root.bind("<Escape>", lambda e: root.destroy())
        root.bind("<space>", lambda e: self.boost())
        self.cv.bind("<Button-1>", lambda e: self.boost())
        self.tick()

    def on_move(self, e):
        self.tx = e.x / CELL
        self.ty = e.y / CELL

    def boost(self):
        for _ in range(26):
            self.sparks.append([self.px, self.py,
                                random.uniform(-7, 7), random.uniform(-7, 7),
                                random.uniform(0.35, 0.8)])

    def step(self, dt):
        ax = (self.tx - self.px) * SPRING - self.vx * DAMP
        ay = (self.ty - self.py) * SPRING - self.vy * DAMP
        self.vx += ax * dt
        self.vy += ay * dt
        sp = math.hypot(self.vx, self.vy)
        if sp > MAX_SPEED:
            self.vx *= MAX_SPEED / sp
            self.vy *= MAX_SPEED / sp
        self.px += self.vx * dt
        self.py += self.vy * dt
        self.px = max(1.0, min(C - 2.0, self.px))
        self.py = max(1.0, min(R - 2.0, self.py))
        if sp > 0.8:
            tgt = math.atan2(self.vy, self.vx)
            d = (tgt - self.ang + math.pi) % (2 * math.pi) - math.pi
            self.ang += d * min(1.0, dt * 7.0)
        # Точки следа ставим по расстоянию, а не каждый кадр: иначе на малой
        # скорости след сжимается в точку, а на большой рвётся.
        if not self.trail:
            self.trail.append([self.px, self.py, 0.0])
        else:
            lx, ly = self.trail[-1][0], self.trail[-1][1]
            gap = math.hypot(self.px - lx, self.py - ly)
            if gap >= TRAIL_STEP:
                # промежуточная точка: след остаётся непрерывной линией
                if gap > TRAIL_STEP * 1.4:
                    self.trail.append([(self.px + lx) / 2, (self.py + ly) / 2, 0.0])
                self.trail.append([self.px, self.py, 0.0])
        if len(self.trail) > TRAIL_MAX:
            self.trail.pop(0)
        for p in self.trail:
            p[2] += dt
        self.trail = [p for p in self.trail if p[2] < TRAIL_LIFE]
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
        self.sparks = [s for s in self.sparks if s[4] > 0]
        if sp > 6 and random.random() < dt * 26:
            self.sparks.append([self.px - math.cos(self.ang) * 1.4,
                                self.py - math.sin(self.ang) * 1.4,
                                -self.vx * 0.35 + random.uniform(-2, 2),
                                -self.vy * 0.35 + random.uniform(-2, 2),
                                random.uniform(0.25, 0.6)])

    def cells(self):
        out = {}
        n = max(1, len(self.trail) - 1)
        for i, (x, y, age) in enumerate(self.trail):
            k_age = 1.0 - age / TRAIL_LIFE
            k_pos = (i / n) ** 0.75
            k = min(k_age, k_pos)
            if k <= 0.02:
                continue
            cx, cy = int(round(x)), int(round(y))
            if 0 <= cx < C and 0 <= cy < R:
                v = 0.34 + 0.64 * k ** 1.25
                out[(cx, cy)] = (glyph(v), mix(TR1, TR0, k ** 0.75))
        for s in self.sparks:
            cx, cy = int(round(s[0])), int(round(s[1]))
            if 0 <= cx < C and 0 <= cy < R:
                out[(cx, cy)] = (glyph(0.35 + 0.6 * min(1.0, s[4] * 1.6)), SPARK)
        out.update(plane_cells(self.px, self.py, self.ang))
        return out

    def draw(self):
        cur = self.cells()
        for pos, val in cur.items():
            if self.prev.get(pos) != val:
                self.cv.itemconfigure(self.it[pos], text=val[0], fill=val[1])
        for pos in self.prev:
            if pos not in cur:
                self.cv.itemconfigure(self.it[pos], text="", fill=BG)
        self.prev = cur

    def tick(self):
        now = time.perf_counter()
        dt = min(0.05, now - self.last)
        self.last = now
        self.step(dt)
        self.draw()
        self.cv.after(16, self.tick)


if __name__ == "__main__":
    r = tk.Tk()
    r.title("plane")
    Plane(r)
    r.mainloop()
