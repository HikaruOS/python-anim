import math, random, time, tkinter as tk

C, R, CELL = 104, 40, 13
RAMP = "rvjJfoSh4Gb6H8RM"
BG = "#04070c"
BODY, WING, GLASS = "#e6f6ff", "#86cbe6", "#ffffff"
TR0, TR1 = "#4ff0e0", "#0d3446"
SPARK = "#9fe8ff"

MAX_SPEED = 30.0
SPRING = 2.2
DAMP = 2.6
TRAIL_LIFE = 6.0
TRAIL_MAX = 700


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


def plane_cells(px, py, ang):
    """Силуэт самолёта: локальные координаты вдоль курса, 3x3 подвыборка."""
    out = {}
    ca, sa = math.cos(ang), math.sin(ang)
    for y in range(max(0, int(py) - 7), min(R, int(py) + 8)):
        for x in range(max(0, int(px) - 7), min(C, int(px) + 8)):
            acc = 0.0
            col = BODY
            for oy in (1 / 6, 0.5, 5 / 6):
                for ox in (1 / 6, 0.5, 5 / 6):
                    dx, dy = x + ox - px, y + oy - py
                    f = dx * ca + dy * sa
                    s = -dx * sa + dy * ca
                    a = abs(s)
                    v, c = 0.0, BODY
                    if a <= 0.52 and -3.6 <= f <= 4.3:
                        v = 0.95
                        if f > 3.1:
                            taper = 1.0 - (f - 3.1) / 1.2
                            if a > 0.52 * taper:
                                v = 0.0
                        elif 1.5 <= f <= 2.5 and a <= 0.30:
                            v, c = 1.0, GLASS
                    if v == 0.0 and a <= 3.4 and (-0.55 - 0.58 * a) <= f <= (0.75 - 0.30 * a):
                        v, c = 0.64, WING
                    if v == 0.0 and a <= 1.7 and -3.1 <= f <= -2.25:
                        v, c = 0.56, WING
                    acc += v
                    if v >= 0.9:
                        col = c
            if acc > 0:
                out[(x, y)] = (glyph(acc / 9.0), col)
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
                v = 0.14 + 0.84 * k * k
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
