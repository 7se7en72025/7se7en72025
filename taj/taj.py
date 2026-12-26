"""Moonlit Mausoleum, all year round. Repaints ../img/moonlit-mausoleum.gif on its own dot grid for a given moment.
usage: taj.py out.gif [2027-02-20T19:00]   (time is IST, default now)"""
import sys, os, math, shutil, subprocess
from datetime import datetime
import numpy as np
from PIL import Image
import almanac
HERE = os.path.dirname(os.path.abspath(__file__)); TAU = 2 * math.pi; F, MS = 90, 80
W, H, CW, CH = 672, 378, 286, 161; PX = W / CW; BG = np.array([9, 9, 11], np.float32)
def axis(n, cells):
    t = (np.arange(n * 10) + .5) / 10 / PX; return ((t % 1) < .72).reshape(n, 10).mean(1), np.minimum(((np.arange(n) + .5) / PX).astype(int), cells - 1)
cx, ix = axis(W, CW); cy, iy = axis(H, CH); DOT = np.outer(cy, cx)[..., None].astype(np.float32)
c = lambda px: int(px / PX)
BAY = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25], [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]) / 64 + 1 / 128
B = np.tile(BAY, (CH // 8 + 1, CW // 8 + 1))[:CH, :CW]
yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32); HZ = c(215); YB = c(194)

# ---- take the original apart
def cells(im):
    a = np.array(im.convert("RGB")).astype(np.float64); o = np.zeros((CH, CW, 3)); w = np.zeros((CH, CW, 1)); i = (iy[:, None], ix[None])
    np.add.at(o, i, (a - BG) * DOT); np.add.at(w, i, DOT ** 2); return np.clip(o / w, 0, 255).astype(np.float32)
g = Image.open(f"{HERE}/../img/moonlit-mausoleum.gif"); ORIG = []
for k in range(g.n_frames): g.seek(k); ORIG.append(cells(g))
MEAN = np.mean(ORIG, 0); lum = MEAN.max(2)
def blur(a, n=1):
    for _ in range(n):
        p = np.pad(a, 1, mode="edge"); a = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 2 * p[1:-1, 1:-1]) / 6
    return a
soft = blur(lum, 2)
box = lambda x0, x1, y0, y1: (xx >= c(x0)) & (xx <= c(x1)) & (yy >= c(y0)) & (yy <= c(y1))
dome = ((xx - c(336)) / (c(50))) ** 2 + ((yy - c(84)) / c(49)) ** 2 < 1
BODY = (box(244, 431, 124, 196) | box(195, 480, 194, 214) | (dome & (yy < c(126))) | box(300, 372, 100, 125) | (box(205, 465, 20, 196) & (soft > 40)))
def fill(m):   # close one-dot gaps
    p = np.pad(m, 1); n = p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]; return (m & (n >= 1)) | (n >= 3)
BODY = fill(fill(BODY)); BODY |= BODY[:, ::-1] & box(205, 465, 20, 196)
ARCHES = [(338, 28, 141, 193), (259, 10, 139, 160), (287, 10, 139, 160), (388, 10, 139, 160), (416, 10, 139, 160), (259, 10, 170, 193), (287, 10, 170, 193), (388, 10, 170, 193), (416, 10, 170, 193)]
ARCH = np.zeros((CH, CW), np.float32); AID = np.zeros((CH, CW), int)
for i, (ax, r, t, b) in enumerate(ARCHES):
    X, Y = (xx + .5) * PX, (yy + .5) * PX; h = np.maximum(0, t + r - Y) / r
    m = (np.abs(X - ax) < r * np.sqrt(np.maximum(0, 1 - h * h))) & (Y > t) & (Y < b) & (lum < 70); ARCH[m] = (.25 + .75 * ((Y - t) / (b - t)) * (1 - .5 * (np.abs(X - ax) / r) ** 2))[m]; AID[m] = i
top = np.where(BODY.any(0), BODY.argmax(0), 999)
u = (yy - c(217)) / (c(356) - c(217)); POOL = (u >= 0) & (u <= 1) & (np.abs((xx + .5) * PX - 336) < 36 + 124 * u)
RIM = POOL & (np.abs((xx + .5) * PX - 336) > 28 + 116 * u)
MX, MY, MR = 503, 82, 27.5; MD = np.hypot((xx + .5) * PX - MX, (yy + .5) * PX - MY)
EDGE = np.minimum(1, np.minimum(np.minimum((xx - 13) / 24, (CW - 14 - xx) / 24), (yy - 1) / 16))

hexc = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
def ramp(v, stops, n=5):
    """value 0..1 to colour, dithered between n steps per stop so it stays halftone"""
    s = np.array([hexc(x) for x in stops.split()]); v = np.clip(v, 0, 1) * (len(s) - 1) * n; v = np.floor(v + B * .999) / n; i = np.minimum(v.astype(int), len(s) - 2); f = (v - i)[..., None]; return s[i] * (1 - f) + s[i + 1] * f
SKY = {"morning": "4f77b8 86a4d0 e0b9b4 ffc99a ffe0ae", "afternoon": "2866b8 4d8fd6 86bdea c2e0f2", "evening": "2a2560 6a3a86 c2507c f58a56 ffc66c"}
MONSOON = {"morning": "3a4860 56687e 7f8e9a b4b0a8", "afternoon": "2c3a50 43566c 627689 8496a0", "evening": "2a2a48 4e4468 8a6078 c98a78 e8b088"}
WALL = {"morning": "6a5c78 b08c90 f0c8a4 fff0d8", "afternoon": "62749c 98acca d6e2f0 ffffff", "evening": "4a3560 98527a f09468 ffdca0"}
LAWN = {"winter": "3c5a48 6c8a68", "spring": "2f7a3c 7cc258", "summer": "567038 a8b058", "monsoon": "1c6a3c 4fae58", "autumn": "6a6030 c49a48"}
LEAF = {"winter": "24483c 5a806c", "spring": "a84a78 ffb4d0", "summer": "1c5a34 5aa04c", "monsoon": "14563a 3f9c5c", "autumn": "a4461c ffb040"}

def relief():
    """How much light each bit of marble gets from the right: 0 shade .. 1 full sun."""
    X, Y = (xx + .5) * PX, (yy + .5) * PX; t = np.full((CH, CW), .74, np.float32); t[(X > 300) & (X < 376) & (Y > 124)] = .9; t[box(431 - 9, 431, 124, 194)] = .92; t[box(244, 253, 124, 194)] = .5
    def ball(x, w, y0, y1, k=.42):
        m = (np.abs(X - x) < w) & (Y > y0) & (Y < y1); t[m] = (.68 + k * (X - x) / w - .12 * np.abs((X - x) / w) ** 4)[m]
    ball(336, 52, 20, 125, .46); t[(np.abs(Y - 121) < 2.2) & (np.abs(X - 336) < 46)] -= .3; ball(265, 14, 90, 124); ball(406, 14, 90, 124)
    for x in (222, 451):
        ball(x, 11, 60, 194, .5)
        for y in (88, 118, 149, 177): t[(np.abs(X - x) < 14) & (np.abs(Y - y) < 1.8)] = .22
    ring = np.zeros((CH, CW), bool); a = ARCH > 0
    for dx, dy in ((1, 0), (-1, 0), (0, -1), (1, -1), (-1, -1)): ring |= np.roll(a, (dy, dx), (0, 1))
    t[ring & ~a] = .3
    for y in (128, 165): t[(np.abs(Y - y) < 1.4) & (np.abs(X - 338) < 94) & (np.abs(X - 338) > 38)] -= .3
    t[(np.abs(X - 338) > 34) & (np.abs(X - 338) < 37) & (Y > 124) & (Y < 194)] = .3; t[(Y > 194) & (Y < 198)] = .98; t[(Y >= 198) & (Y < 201)] = .32; t[Y >= 201] = .62; t[(Y > 203) & (np.floor(X / 7.05) % 3 == 0)] -= .16
    return np.clip(t, .05, 1)
TONE = relief()

class Scene:
    def __init__(s, st):
        s.st = st; s.time = "night" if st["time"] == "sehri" else st["time"]; s.sehri = st["time"] == "sehri"; s.sea = st["season"]; s.fest = st["fest"]; s.day = s.time in ("morning", "afternoon"); s.night = s.time == "night"
        s.xmas = s.fest == "christmas"; s.rng = np.random.default_rng(25); s.clip = False; s.glow = []; s.setup()
    def setup(s):
        r = s.rng; s.layers = []
        s.bases = s.nightbase() if s.night else [s.daybase()]
        warm = {"night": 1, "evening": .85}.get(s.time, 0) if s.fest in ("christmas", "newyear", "diwali", "ramadan", "eid") else (.55 if s.time == "evening" else 0)
        if warm: s.layers.append(lambda k: s.candle(k, warm))
        s.trees()
        if s.xmas: s.snowlay()
        if s.fest in ("christmas", "newyear", "diwali", "eid"): s.lights()
        if s.fest in ("christmas",): s.particles("snow", 170)
        elif s.sea == "winter": s.fog()
        elif s.sea == "spring": s.particles("petal", 46)
        elif s.sea == "summer" and not s.day: s.fireflies()
        elif s.sea == "monsoon" and s.fest not in ("eid", "kites"): s.particles("rain", 150); s.ripples()
        elif s.sea == "autumn": s.particles("leaf", 30)
        if not s.night and not s.xmas and not (s.sea == "monsoon" and s.fest != "kites"): s.birds()
        if s.xmas and not s.day: s.layers.append(s.sleigh)
        if s.fest == "newyear": s.fireworks(18, [(255, 214, 120), (255, 110, 130), (130, 200, 255), (190, 150, 255), (130, 240, 190)])
        if s.fest == "diwali": s.diyas(); s.fireworks(9, [(255, 190, 80), (255, 140, 60), (255, 226, 150)])
        if s.fest == "eid" and not s.day: s.fireworks(8, [(120, 240, 190), (255, 220, 140), (240, 250, 255)])
        if s.fest in ("ramadan", "eid"): s.lanterns()
        if s.fest == "holi": s.gulal()
        if s.fest == "kites": s.kites()
    # ---- skies
    def nightbase(s):
        m = s.st["moon"]; lit = .5 - .5 * math.cos(m * TAU); out = []; r = np.random.default_rng(7)
        stars = [(int(r.integers(18, 268)), int(r.integers(3, 74)), r.random()) for _ in range(int(26 + 60 * (1 - lit)))]
        for x, y, p in stars:
            if not BODY[y, x] and MD[y, x] > 34: s.glow.append((x, y, (206, 220, 255), p, .25))
        a = math.radians(28) if m < .5 else math.radians(-28); X, Y = ((xx + .5) * PX - MX) / MR, ((yy + .5) * PX - MY) / MR
        U, V = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a); term = np.sqrt(np.maximum(0, 1 - V * V)) * math.cos(m * TAU)
        on = (U > term) if m < .5 else (U < -term); disc = MD < MR; sky = ~BODY & (yy < HZ - 1)
        for o in ORIG:
            b = o.copy(); glow = sky & ~disc & (MD < 150) & (xx > c(465)); b[glow & (B > .25 + .75 * lit)] = 0
            b[disc & ~on] = (24, 27, 40); b[BODY | POOL] *= .78 + .22 * lit
            if s.sea == "monsoon": b[sky & ~disc] *= (.8, .95, 1)
            if s.sea == "summer": b[sky & ~disc] *= (1.1, 1, .9)
            if s.sehri:   # the first thread of dawn
                t = (yy / HZ - .52) / .48; d = sky & ~disc & (t > 0) & (np.clip(t, 0, 1) * .95 * np.clip(EDGE, 0, 1) > B); b[d] = ramp(t, "26305c 4a4a86 a86a86 f0a070")[d]
            out.append(b)
        return out
    def daybase(s):
        wet = s.sea == "monsoon" and s.fest != "kites"; pal = (MONSOON if wet else SKY)[s.time]; b = np.zeros((CH, CW, 3), np.float32); v = yy / HZ
        sky = (yy < HZ) & (EDGE > B); s.sky = ramp(v ** 1.1, pal); s.sunp = {"morning": (180, 152, 19), "afternoon": (520, 62, 21), "evening": (493, 160, 22)}[s.time]
        sx, sy, sr = s.sunp; d = np.hypot((xx + .5) * PX - sx, (yy + .5) * PX - sy)
        if not wet:
            hot = {"morning": "ffb070", "afternoon": "fff6da", "evening": "ff8a4c"}[s.time]; halo = np.exp(-np.maximum(0, d - sr) / (46 if s.sea == "summer" else 30)) * .95; m = halo > B; s.sky[m] = s.sky[m] * .3 + hexc(hot) * .7; s.sky[d < sr] = hexc({"morning": "fffbe6", "afternoon": "fffdf0", "evening": "fff2b8"}[s.time])
        if s.time == "evening" and s.fest in ("ramadan", "eid") and s.st["moon"] < .3:   # the hilal everyone is looking for
            U, V = [(((xx + .5) * PX - MX) * math.cos(.7) + q * ((yy + .5) * PX - MY) * math.sin(.7)) for q in (1,)][0] / 20, (-((xx + .5) * PX - MX) * math.sin(.7) + ((yy + .5) * PX - MY) * math.cos(.7)) / 20
            s.sky[(MD < 20) & (U > np.sqrt(np.maximum(0, 1 - V * V)) * min(.8, math.cos(s.st["moon"] * TAU)))] = (255, 246, 214)
        b[sky] = s.sky[sky]
        # marble, lit from the side the sun is on
        tone = s.tone()
        wall = ramp(tone, WALL[s.time], 4) * (.74 if wet else 1); wall[ARCH > 0] = hexc({"morning": "3a3250", "afternoon": "3c4664", "evening": "2c1c40"}[s.time]); b[BODY] = wall[BODY]; b[HZ - 1:HZ + 1][:, c(40):c(631)] = np.where(BODY[HZ - 1:HZ + 1, c(40):c(631), None], b[HZ - 1:HZ + 1, c(40):c(631)], 200 if s.time == "afternoon" else 150)
        # lawns and the long pool, with the sky and the dome lying in it
        dim = {"morning": .85, "afternoon": 1, "evening": .55}[s.time]; g = (yy > HZ + 1) & ~POOL; fade = np.minimum(np.minimum((xx - 13) / 24, (CW - 14 - xx) / 24), (c(362) - yy) / 34) * .92; g &= fade > B
        b[g] = (ramp(.5 + .5 * np.sin(xx * .21 + np.sin(yy * .5)) * .5 + (yy - HZ) / 120, ("8a9ab0 e8f0fa" if s.xmas else LAWN[s.sea]), 4) * dim)[g]
        b[POOL] = s.water(0)[POOL]; return b
    def tone(s): return TONE[:, ::-1] if s.time == "morning" else TONE
    def water(s, k):
        t = k / F * TAU; w = np.round(1.1 * np.sin(yy * .9 + 2 * t) * np.clip((yy - HZ) / 60, .2, 1)).astype(int); X = np.clip(xx.astype(int) + w, 0, CW - 1); Y = np.clip((HZ - 2 - (yy - HZ - 2) * 1.42), 0, HZ - 2).astype(int)
        src = s.sky.copy(); src[BODY] = s.flat[BODY] if hasattr(s, "flat") else 0
        if not hasattr(s, "flat"):
            s.flat = ramp(s.tone() * .95, WALL[s.time], 4) * (.74 if s.sea == "monsoon" and s.fest != "kites" else 1); s.flat[ARCH > 0] = (40, 44, 66); src[BODY] = s.flat[BODY]
        o = src[Y, X] * .74 + np.array([10, 20, 34]); o[(np.sin(yy * 1.7 + xx * .12 + 3 * t) > .93)] *= 1.22; o[RIM] = hexc(WALL[s.time].split()[2]) * .9; return o
    # ---- drawing
    def put(s, x, y, col, al=1, front=True):
        x, y = int(x), int(y)
        if 0 <= x < CW and 0 <= y < CH and (not s.clip or EDGE[y, x] > B[y, x]) and (front or not BODY[y, x]): s.f[y, x] = s.f[y, x] * (1 - al) + np.asarray(col, np.float32) * al
    def candle(s, k, amt):
        t = k / F * TAU; fl = .86 + .09 * np.sin(3 * t + AID * 2) + .07 * np.sin(7 * t + AID * 5); v = ARCH * fl * amt; m = (ARCH > 0) & (v > B * .95); s.f[m] = np.stack([np.full_like(v, 255), 150 + 60 * v, 60 + 50 * v], 2)[m]
        for y, x in zip(*np.where((ARCH > 0) & (AID == 0) & (v * .62 > B))):
            ry = HZ + int((YB - y) * .95) + 12
            if ry < CH - 8: s.put(x + round(math.sin(ry * .8 + 2 * t)), ry, (232, 138, 64), .6 * amt)
    def trees(s):
        spec = [(36, HZ, 27), (54, HZ + 1, 36), (68, HZ, 22), (214, HZ, 23), (229, HZ + 1, 38), (249, HZ, 28)]; lay = np.zeros((CH, CW, 3), np.float32); m = np.zeros((CH, CW), bool); r = np.random.default_rng(5)
        dim = {"morning": .92, "afternoon": 1, "evening": .66, "night": .5}[s.time]; lo, hi = (hexc(x) for x in ("163a30 46966a" if s.xmas else LEAF[s.sea]).split()); s.tl = []
        def dot(x, y, v):
            if 0 <= x < CW and 0 <= y < CH: m[y, x] = True; lay[y, x] = (hi if v > B[y, x] else lo) * dim
        for tx, ty, th in spec:
            if s.xmas:
                for j in range(th):
                    q = j / th; f = q * 4 % 1; w = (.18 + .82 * q) * th * .3 * (.62 + .38 * f) + .4
                    for x in range(int(tx - w), int(tx + w) + 1):
                        e = (x - tx) / max(w, 1); dot(x, ty - th + j, .5 + .35 * e)
                        if f < .2 and j > 2 and abs(e) > .25 or j < 3: lay[ty - th + j, x] = np.array((226, 236, 250)) * (.6 + .4 * dim)
                    if j > 4 and j % 4 == 0: s.tl.append((int(tx + r.uniform(-.7, .7) * w), ty - th + j, r.random()))
            elif s.sea in ("spring", "autumn"):
                for j in range(int(th * .5)): m[ty - 1 - j, tx + round(math.sin(j * .3))] = True; lay[ty - 1 - j, tx + round(math.sin(j * .3))] = np.array((112, 78, 66)) * dim
                for _ in range(5):
                    a, q = r.random() * TAU, r.random() * th * .2; bx, by, R = tx + math.cos(a) * q * 1.3, ty - th * .68 + math.sin(a) * q, th * r.uniform(.17, .25)
                    for y in range(int(by - R), int(by + R) + 1):
                        for x in range(int(bx - R * 1.2), int(bx + R * 1.2) + 1):
                            e = math.hypot((x - bx) / 1.2, y - by) / R
                            if e < 1 and r.random() < 1.5 - e: dot(x, y, .75 - .5 * (y - by) / R - .2 * e)
            else:   # the cypresses that really stand there
                for j in range(th):
                    q = j / th; w = th * .14 * math.sin(min(1, q * 1.15 + .06) * math.pi * .78) ** .8 + .3
                    for x in range(int(tx - w), int(tx + w) + 1): dot(x, ty - th + j, .45 + .45 * (x - tx) / max(w, 1) * (-1 if s.time == "morning" else 1))
        s.layers.append(lambda k: s.f.__setitem__(m, lay[m]))
    # ---- weather
    def particles(s, kind, n):
        r = s.rng; P = [(r.uniform(0, CW), r.random(), int(r.choice((1, 2, 3), p=(.4, .42, .18))), r.random(), r.uniform(.6, 2.2)) for _ in range(n)]
        C = {"petal": [(255, 196, 218), (255, 158, 196), (255, 226, 236)], "leaf": [(255, 168, 60), (226, 100, 40), (255, 206, 96)]}
        def draw(k):
            t = k / F * TAU; dim = .7 if s.night else 1
            if kind == "rain" and s.time != "afternoon" and k in (52, 53, 56): s.f[(yy < HZ) & ~BODY] = np.minimum(255, s.f[(yy < HZ) & ~BODY] * 1.25 + 8)
            s.clip = kind != "snow" or not s.night
            for fx, fy, z, ph, sw in P:
                if kind == "rain":
                    y = (fy + (z + 3) * k / F * 1) % 1 * (HZ + 14 + ph * 40); X = fx - y * .22
                    for d in range(2 + z): s.put((X + d * .22) % CW, y - d, (196, 216, 240), .3 + .2 * z)
                    continue
                y = (fy + z * k / F) % 1 * CH; X = (fx + sw * math.sin(t * (1 + int(ph * 2)) + ph * TAU) * z * (.8 if kind == "snow" else 2.2) + (0 if kind == "snow" else y * .35)) % CW
                if kind == "snow":
                    if y > HZ + 6 and z == 1: continue
                    s.put(X, y, (240, 245, 255) if z > 1 else (170, 184, 216), [0, .75, .9, 1][z])
                    if z == 3: [s.put(X + d, y + e, (200, 212, 240), .8) for d, e in ((1, 0), (0, 1), (1, 1))]
                else:
                    col = np.array(C[kind][int(ph * 3)]) * dim; s.put(X, y, col)
                    if z > 1: s.put(X + (1 if math.sin(t * 3 * z + ph * 9) > 0 else 0), y + (0 if math.sin(t * 3 * z + ph * 9) > 0 else 1), col * .85)
        s.layers.append(draw)
    def ripples(s):
        ys, xs = np.where(POOL & ~RIM & (yy > HZ + 8)); r = s.rng; R = [(xs[i], ys[i], r.random()) for i in r.integers(0, len(xs), 26)]
        def draw(k):
            for x, y, p in R:
                a = (2 * k / F + p) % 1; q = a * 7
                if a < .8:
                    for j in range(18): X, Y = int(x + q * math.cos(j * TAU / 18)), int(y + q * .4 * math.sin(j * TAU / 18)); 0 <= Y < CH and 0 <= X < CW and POOL[Y, X] and s.put(X, Y, (200, 220, 240), .55 * (1 - a))
        s.layers.append(draw)
    def fog(s):
        r = np.random.default_rng(3); W_ = [(r.integers(1, 3) * r.choice((-1, 1)), r.uniform(.02, .06), r.uniform(.08, .22), r.random() * TAU) for _ in range(6)]; col = np.array({"morning": (244, 224, 214), "afternoon": (222, 232, 242), "evening": (216, 160, 160), "night": (120, 136, 176)}[s.time], np.float32); amp = {"morning": .95, "afternoon": .5, "evening": .7, "night": .62}[s.time]
        env = np.exp(-((yy - (HZ - 5)) / 15) ** 2) * np.clip(np.minimum((xx - 13) / 24, (CW - 14 - xx) / 24), 0, 1)
        def draw(k):
            t = k / F * TAU; n = sum(np.sin(xx * a + yy * b + v * t + p) for v, a, b, p in W_) / 6; m = env * amp * (.62 + .75 * n) > B; s.f[m] = s.f[m] * .3 + col * .7
        s.layers.append(draw)
    def fireflies(s):
        r = s.rng; P = [(r.uniform(20, 266), r.uniform(HZ - 22, HZ + 26), r.random(), r.integers(1, 3)) for _ in range(34)]
        def draw(k):
            t = k / F * TAU
            for x, y, p, n in P:
                v = max(0, math.sin(n * 2 * t + p * TAU)); X, Y = x + 5 * math.sin(t + p * 9), y + 3 * math.sin(2 * t + p * 5); s.put(X, Y, (232, 255, 130), v)
                if v > .6: [s.put(X + a, Y + b, (170, 220, 80), .4 * v) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        s.layers.append(draw)
    def birds(s):
        r = s.rng; flock = [(-i * 7 - r.uniform(0, 3), (abs(i - 3) * 3.2 if i else 9) + r.uniform(-1, 1), r.random()) for i in range(7)]; col = (28, 26, 48) if s.time != "evening" else (30, 14, 40)
        def draw(k):
            X0 = -10 + k / F * (CW + 75); Y0 = 34 - 9 * math.sin(k / F * 3)
            for dx, dy, p in flock:
                x, y = X0 + dx, Y0 + dy; w = math.sin(k / F * TAU * 14 + p * TAU) > 0
                if not 16 < x < CW - 18: continue
                for a, b in ((0, 0), (-1, -w or 0), (1, -w or 0), (-2, -1 if w else 1), (2, -1 if w else 1)): s.put(x + a, y + b, col, 1, False)
        s.layers.append(draw)
    # ---- celebrations
    def snowlay(s):
        m = np.zeros((CH, CW), bool); jag = np.random.default_rng(1).random(CW)
        for x in range(1, CW - 1):
            if top[x] < 999 and top[x] > 16: d = max(abs(int(top[x]) - int(top[x - 1])), abs(int(top[x]) - int(top[x + 1]))); m[top[x] - 1:top[x] + (2 if d <= 1 and jag[x] < .75 else 1 if d <= 2 else 0), x] = True
        for bx in (222, 451):
            for by in (115, 146, 174): m[c(by) - 1:c(by) + 1, c(bx - 13):c(bx + 10)] = True
        for x in range(c(40), c(631)): d = round(2.2 + 1.1 * math.sin(x * .07) + .9 * math.sin(x * .19 + 2)); m[HZ - max(d, 1):HZ + 2, x] = True
        col = np.array({"morning": (255, 240, 232), "afternoon": (250, 253, 255), "evening": (240, 206, 214), "night": (236, 243, 255)}[s.time], np.float32); s.layers.append(lambda k: s.f.__setitem__(m, col))
    def lights(s):
        pal = {"christmas": [(255, 200, 90), (255, 84, 72), (92, 222, 120), (255, 200, 90), (110, 170, 255)], "newyear": [(255, 214, 120), (240, 244, 255)], "diwali": [(255, 176, 60), (255, 120, 50), (255, 214, 110)], "eid": [(110, 235, 180), (255, 220, 140), (240, 250, 255)]}[s.fest]; bulbs, wire = [], []; r = np.random.default_rng(9)
        def swag(ax, ay, bx, by, sag, step):
            L = int(math.hypot(bx - ax, by - ay) / PX); d = 0; q = None
            for i in range(L * 2 + 1):
                u_ = i / (L * 2); p = (c(ax + (bx - ax) * u_), c(ay + (by - ay) * u_ + sag * 4 * u_ * (1 - u_))); wire.append(p); d += math.dist(p, q) if q else 0; q = p
                if d >= step: bulbs.append((*p, pal[len(bulbs) % len(pal)], r.random())); d = 0
        swag(222, 78, 322, 42, 26, 7); swag(352, 42, 452, 78, 26, 7)
        for a, b in ((246, 278), (278, 310), (366, 398), (398, 430)): swag(a, 129, b, 129, 7, 6)
        for i in range(9): swag(197 + i * 31.2, 199, 228.2 + i * 31.2, 199, 7, 6)
        bulbs += [(x, y, pal[i % len(pal)], p) for i, (x, y, p) in enumerate(s.tl)]
        def draw(k):
            t = k / F * TAU
            for x, y in wire: s.put(x, y, (64, 72, 92), .8)
            for x, y, col, p in bulbs:
                v = .5 + .5 * math.sin((3 + int(p * 3)) * t + p * TAU); hot = np.minimum(255, np.array(col) * (.6 + .4 * v) + 45 * v); [s.put(x + a, y + b, hot) for a, b in ((0, 0), (1, 0), (0, 1), (1, 1))]
                if v > .55 and not s.day: [s.put(x + a, y + b, col, .5 * (v - .3)) for a, b in ((2, 0), (-1, 0), (0, 2), (0, -1), (2, 1), (-1, 1), (1, 2), (1, -1))]
        s.layers.append(draw)
    def sleigh(s, k):
        S = ["....................................#...", "..#..#...#..#...#..#..............###...", "...##.....##.....##...............###.#.", "..###....###....###...........#...#####.", "R####---####---####-----------##..#####.", "..#####..#####..#####..........########.", "..#...#..#...#..#...#...........######..", ".#...#..#...#..#...#..........#..#..#..#", "...............................########."]
        q = k / F * 1.55 - .1
        if not 0 <= q <= 1.12: return
        X = -44 + q * (CW + 70); Y = 40 - 13 * math.sin(min(1, q) * math.pi * .95) + 1.2 * math.sin(k * .5)
        for j, row in enumerate(S):
            for i, ch in enumerate(row[::-1]):
                x, y = int(X + i), int(Y + j + (1 if ch == "#" and i > 18 and j > 5 and (k // 3) % 2 else 0) - (i - 20) * .05)
                if ch == "." or not (0 <= x < CW and 0 <= y < CH): continue
                moon = s.night and MD[y, x] < MR; s.put(x, y, (255, 70, 60) if ch == "R" else (12, 14, 24) if moon else (150, 160, 190) if ch == "-" else (226, 234, 250), 1, False)
        for i in range(26):
            a = i / 26; s.put(X - 2 - i * 1.7, Y + 5 + 2.5 * math.sin(i * 1.9 + k * .3), (255, 214, 120), (1 - a) * (.4 + .6 * ((i * 7 + k) % 5 < 3)), False)
    def fireworks(s, n, pal):
        r = s.rng; L = []
        for i in range(n):
            x = r.uniform(26, 108) if i % 2 else r.uniform(178, 260); m = int(r.integers(44, 72)); L.append((x if i % 5 else 143 + r.uniform(-28, 28), r.uniform(14, 48), i / n, pal[i % len(pal)], r.uniform(17, 27), [(j * TAU / m + r.uniform(-.05, .05), r.choice((1, .96, .62, .34), p=(.5, .15, .2, .15))) for j in range(m)]))
        def draw(k):
            for x, y, p, col, R, sp in L:
                a = (k / F + p) % 1 * 2.6; col = np.array(col, np.float32)
                if a < .32:
                    f = a / .32; Y = HZ - 8 + (y - HZ + 8) * (1 - (1 - f) ** 2)
                    for d in range(6): s.put(x + math.sin(d) * .4, Y + d * 1.3, (255, 226, 170), (1 - d / 6) * .9, False)
                elif a < 1.25:
                    f = (a - .32) / .93; q = 1 - (1 - f) ** 3
                    if f < .12: s.f[(np.hypot(xx - x, yy - y) < 5) & ~BODY] = (255, 250, 235)
                    for ang, z in sp:
                        for d in range(5):
                            q2 = max(0, q - d * .055); X, Y = x + R * z * q2 * math.cos(ang), y + R * z * q2 * math.sin(ang) + 9 * f * f; al = (1 - f ** 2.2) * (1 - d / 5.5)
                            if f > .55 and (int(ang * 40) + k) % 3 == 0: al *= .25
                            s.put(X, Y, col * .75 + 64 if d == 0 else col, al, False); ry = HZ + 12 + (HZ - Y) * .7
                            if d == 0 and ry < CH - 5 and POOL[int(ry), int(np.clip(143 + (X - 143) * .55, 0, CW - 1))]: s.put(143 + (X - 143) * .55 + math.sin(ry + k * .4), ry, col, al * .55)
                    lit = BODY & (B < .22 * (1 - f)); s.f[lit] = s.f[lit] * .5 + col * .5
        s.layers.append(draw)
    def diyas(s):
        P = [(c(x), c(213), i) for i, x in enumerate(range(200, 480, 14))] + [(c(336 + sd * (40 + 122 * q)), c(222 + 130 * q), i + 30) for i, q in enumerate(np.linspace(0, 1, 11)) for sd in (-1, 1)] + [(c(336 + dx), c(y), i + 60) for i, (dx, y) in enumerate(((-20, 250), (24, 268), (-46, 292), (8, 308), (62, 318), (-70, 334), (38, 342)))]
        def draw(k):
            t = k / F * TAU
            for x, y, i in P:
                v = .75 + .25 * math.sin((5 + i % 4) * t + i * 2.4); [s.put(x + a, y + b, col, al) for a, b, col, al in ((-1, 1, (190, 92, 48), 1), (0, 1, (214, 112, 56), 1), (1, 1, (190, 92, 48), 1), (0, 0, (255, 236, 170), 1), (0, -1, (255, 180, 70), v), (-1, 0, (255, 150, 50), .5 * v), (1, 0, (255, 150, 50), .5 * v), (0, -2, (255, 140, 50), .5 * v))]
        s.layers.append(draw)
    def lanterns(s):
        """One lantern for every fast of the month; each is lit at its iftar. By Eid they are all burning."""
        n = s.st.get("of", 30); lit = s.st.get("fasts", n) if s.fest == "ramadan" else n; L = []; half = (n + 1) // 2
        for i in range(n):
            left = i < half; j = i if left else i - half; m = half if left else n - half; f = j / (m - 1); x = 17 + f * 98 if left else 171 + f * 98; e = f if left else 1 - f
            L.append((x, 3 + 9 * math.sin(f * math.pi), 2 if abs(x - c(MX)) < 15 else 6 + (11 if i % 2 else 0) + (5 if i % 4 == 2 else 0), i))
        shape = ["..o..", ".ooo.", "ooooo", "o###o", "o###o", "o###o", "ooooo", ".ooo.", "..o.."]; glass = [(255, 196, 92), (255, 196, 92), (96, 226, 196), (255, 196, 92), (255, 132, 96)]
        def draw(k):
            t = k / F * TAU
            for a, b in ((17, 115), (171, 269)):
                for q in range(a, b + 1): s.put(q, 3 + 9 * math.sin((q - a) / (b - a) * math.pi), (150, 124, 78) if not s.day else (96, 74, 52))
            for x, y0, drop, i in L:
                on = i < lit; new = s.fest == "ramadan" and i == lit - 1 and not s.day; sway = 1.1 * math.sin(t + i * .8); g_ = np.array(glass[i % 5], np.float32)
                for d in range(int(drop)): s.put(x + sway * d / drop * .6, y0 + d, (150, 124, 78) if not s.day else (96, 74, 52), .8)
                v = (.8 + .2 * math.sin((3 + i % 3) * t + i * 1.7)) if not new else .5 + .5 * math.sin(3 * t - 1); X, Y = round(x + sway * .8), int(y0 + drop)
                if on and not s.day:
                    R = 7 + 3 * v if new else 6
                    for a in range(-9, 10):
                        for b in range(-9, 10):
                            q = math.hypot(a, b) / R; yq, xq = Y + 4 + b, X + a
                            if q < 1 and 0 <= yq < CH and 0 <= xq < CW and (1 - q) * .75 * v > B[yq, xq]: s.put(xq, yq, g_, .5, False)
                for j, row in enumerate(shape):
                    for h_, ch in enumerate(row):
                        if ch == "o": s.put(X + h_ - 2, Y + j, (214, 172, 96) if on or s.day else (92, 82, 74))
                        if ch == "#": s.put(X + h_ - 2, Y + j, np.minimum(255, g_ * (.55 + .45 * v) + (70 * v if h_ == 2 else 0)) if on and not s.day else (g_ * .75 if s.day else (26, 26, 36)))
        s.layers.append(draw)
        if not s.day: s.layers.append(s.afloat)
    def afloat(s, k):   # little lamps drifting on the pool
        t = k / F * TAU
        for i, (dx, y) in enumerate(((-16, 246), (26, 262), (-44, 284), (10, 300), (64, 312), (-78, 332), (34, 340))):
            x, Y = c(336 + dx) + 1.6 * math.sin(t + i), c(y); v = .7 + .3 * math.sin(4 * t + i * 2); [s.put(x + a, Y + b, col, al) for a, b, col, al in ((-1, 1, (170, 120, 70), 1), (0, 1, (190, 134, 80), 1), (1, 1, (170, 120, 70), 1), (0, 0, (255, 238, 180), 1), (0, -1, (255, 186, 80), v), (-1, 0, (255, 160, 60), .45 * v), (1, 0, (255, 160, 60), .45 * v), (0, 3, (255, 170, 80), .5 * v), (0, 4, (255, 170, 80), .3 * v))]
    def gulal(s):
        r = s.rng; P = [(x, y, i / 9, col, r.uniform(20, 30), r.random((620, 3))) for i, (x, y, col) in enumerate(zip((40, 236, 88, 200, 60, 246, 100, 108, 184), (82, 78, 52, 44, 40, 46, 30, 84, 80), [(255, 70, 150), (255, 200, 40), (70, 210, 120), (150, 90, 240), (255, 130, 40), (60, 180, 250), (255, 90, 170), (255, 210, 60), (90, 220, 150)]))]
        def draw(k):
            for x, y, p, col, R, d in P:
                a = (k / F + p) % 1; q = 1 - (1 - a) ** 3; al = min(1, (1 - a) * 1.7) * min(1, a * 12)
                for u_, v_, w_ in d:
                    rr = R * q * math.sqrt(u_); X, Y = x + rr * 1.3 * math.cos(v_ * TAU) + 4 * a * math.sin(w_ * 9), y + rr * .8 * math.sin(v_ * TAU) + 14 * a * a * w_
                    if w_ < al * 1.1 and 14 < X < CW - 14: s.put(X, Y, np.minimum(255, np.array(col) * (.8 + .35 * w_)), .92, w_ > .75)
        s.layers.append(draw)
    def kites(s):
        K = [(52, 40, 6, 0), (92, 24, 5, 2), (30, 74, 4, 4), (196, 26, 5, 1), (240, 44, 7, 3), (258, 82, 4, 5), (182, 60, 4, 2.6), (76, 66, 4, 5.2)]
        def draw(k):
            t = k / F * TAU
            for x, y, R, p in K:
                X, Y = x + 5 * math.sin(t + p), y + 3 * math.sin(2 * t + p)
                for a in range(-R, R + 1):
                    for b in range(-R, R + 1):
                        if abs(a) + abs(b) <= R: s.put(X + a, Y + b, (255, 140, 40) if b < -R * .3 else (252, 252, 252) if b < R * .3 else (30, 150, 70), 1, False)
                for d in range(26): s.put(X + 2.4 * math.sin(d * .45 - 2 * t + p) * d / 14, Y + R + d, (252, 252, 252) if d % 4 < 2 else (255, 140, 40), .9 - d / 32, False)
        s.layers.append(draw)
    def frame(s, k):
        s.f = s.bases[round((len(s.bases) - 1) * (1 - abs(2 * k / F - 1)))].copy(); t = k / F * TAU
        if not s.night:
            s.f[POOL] = s.water(k)[POOL]; s.clouds(k)
        for x, y, col, p, lo in s.glow: s.put(x, y, col, lo + (1 - lo) * (.5 + .5 * math.sin((1 + int(p * 3)) * t + p * 50)) * (.4 + .6 * p))
        for l in s.layers: l(k); s.clip = False
        out = BG * (1 - DOT) + np.maximum(s.f, BG)[iy][:, ix] * DOT; return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    def clouds(s, k):
        wet = s.sea == "monsoon" and s.fest != "kites"; C = [(60, 34, 24), (112, 20, 17), (226, 62, 22), (182, 24, 15)] if not wet else [(40, 22, 40), (100, 14, 44), (170, 18, 46), (240, 26, 40), (70, 44, 30), (222, 50, 30)]
        if s.sea == "winter" or (s.sea == "summer" and s.time == "afternoon"): C = C[1:3]
        d = np.full((CH, CW), 9., np.float32)
        for i, (x, y, R) in enumerate(C):
            X = x + 5 * math.sin(k / F * TAU + i * 2)
            for a, b, z in ((-.6, .12, .5), (-.15, -.1, .62), (.35, 0, .55), (.8, .16, .36), (-1, .22, .3)): d = np.minimum(d, np.hypot((xx - X - a * R) / (z * R), (yy - y - b * R * .6) / (z * R * .42)))
        hi, lo = {"morning": ("fff0e2", "e0a8a4"), "afternoon": ("ffffff", "b4cbe4"), "evening": ("ffb08a", "8a4478")}[s.time] if not wet else {"morning": ("98a2ac", "566272"), "afternoon": ("8492a2", "465468"), "evening": ("8a6a80", "3e3452")}[s.time]
        m = (np.clip(1.5 - d, 0, 1) * 1.6 > B) & (yy < HZ - 20) & ~BODY & (EDGE > B); sh = np.clip(d - .15, 0, 1) if wet else np.clip(1.15 - d, 0, 1); s.f[m] = np.where((sh > B)[..., None], hexc(hi), hexc(lo))[m] * .82 + s.f[m] * .18
def save(frames, out):
    """GIF through ffmpeg: one palette, and only the dots that changed in each frame."""
    exe = shutil.which("ffmpeg") or __import__("imageio_ffmpeg").get_ffmpeg_exe()
    p = subprocess.Popen([exe, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"1000/{MS}", "-i", "-", "-filter_complex", "split[a][b];[a]palettegen=max_colors=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", "-f", "gif", out], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit("ffmpeg failed")
def main(out, when=None):
    t = datetime.fromisoformat(when).replace(tzinfo=almanac.IST) if when else datetime.now(almanac.IST); st = almanac.now(t); print(almanac.name(st)); sc = Scene(st); save((sc.frame(k) for k in range(F)), out)
if __name__ == "__main__": main(*sys.argv[1:3])
