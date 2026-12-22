"""The sets and pieces of the 3D mini-games (user 2026-12-22: "there are mini games that are very flat 2d and simple, 3d
quality them up ... and upgrade their play"; colours: "bright vibrant colors"). RokuganStage3D.sk and RokuganMini3D.sk use
them. Writes resource/native_environment/mini_*.pm/.mdl and tex/mini_*.png.

../venv/Scripts/python -X utf8 -E tools/build_mini3d.py            (needs _art/sources/environment3d, like build_sumai_ring.py)

Units: x east, y north (away from the camera), z up, one unit = one metre in the game."""
import copy
import json
from math import cos, pi, sin
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

R = Path(__file__).resolve().parents[1]
SRC = R / "_art/sources/environment3d"
sys.path.insert(0, str(SRC))
import export_coast                                                        # noqa: E402
from export_coast import Geometry, export                                  # noqa: E402

ENV = R / "_tools/rpgcobo-tool/project/resource/native_environment"
WORK = R / "_art/preview/mini3d"
(WORK / "tex").mkdir(parents=True, exist_ok=True)
export_coast.STAGE = WORK
SURF = SRC / "surface_sources"
MADE = []


# ------------------------------------------------------------------------------------------------ pictures
def save(name, im):
    (im if isinstance(im, Image.Image) else Image.fromarray(np.clip(im, 0, 255).astype("uint8"))).convert("RGB").save(
        WORK / ("tex/mini_%s.png" % name))


def cloud(seed, size=512, cells=8):
    """tiling noise, 0..1"""
    rng, out = np.random.default_rng(seed), np.zeros((size, size))
    for o in range(5):
        n = cells * 2 ** o
        if n > size:
            break
        g = rng.random((n, n))
        g = np.pad(g, ((0, 1), (0, 1)), mode="wrap")
        t = np.arange(size) * n / size
        i, f = t.astype(int), t - t.astype(int)
        f = f * f * (3 - 2 * f)
        a = g[i][:, i] * (1 - f)[None] + g[i][:, i + 1] * f[None]
        b = g[i + 1][:, i] * (1 - f)[None] + g[i + 1][:, i + 1] * f[None]
        out += (a * (1 - f)[:, None] + b * f[:, None]) / 2 ** o
    return (out - out.min()) / (out.max() - out.min())


def tint(seed, lo, hi, cells=8, size=512, grain=4):
    n = cloud(seed, size, cells)[..., None]
    im = np.array(lo, float) * (1 - n) + np.array(hi, float) * n
    return im + np.random.default_rng(seed).normal(0, grain, (size, size, 1))


def straw(size=256):
    yy, xx = np.mgrid[0:size, 0:size]
    rng = np.random.default_rng(3)
    s = .5 + .5 * np.sin((yy + 6 * np.sin(xx * .05)) * .55 + rng.normal(0, .6, (size, 1)))
    im = np.array((226, 184, 84)) * (.74 + .34 * s[..., None]) + rng.normal(0, 7, (size, size, 1))
    im[:, (xx[0] % 64) < 6] = (150, 88, 36)
    return im


def wood(seed, base, size=256):
    yy, xx = np.mgrid[0:size, 0:size]
    n = cloud(seed, size, 4)
    s = .5 + .5 * np.sin(xx * .16 + n * 9)
    return np.array(base, float) * (.80 + .30 * s[..., None]) + np.random.default_rng(seed).normal(0, 3, (size, size, 1))


def stones(size=512):
    im = Image.new("RGB", (size, size), (96, 100, 112))
    d, rng = ImageDraw.Draw(im), np.random.default_rng(5)
    for row in range(8):
        y, x = row * 64, (row % 2) * -48
        while x < size:
            w = int(rng.integers(70, 120))
            c = int(rng.integers(-16, 18))
            d.rounded_rectangle((x + 3, y + 3, x + w - 3, y + 61), 9, fill=(168 + c, 172 + c, 186 + c))
            x += w
    im = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), float)
    return im * (.86 + .26 * cloud(6, size, 16)[..., None])


def tiles(size=256):
    yy, xx = np.mgrid[0:size, 0:size]
    a = .5 + .5 * np.cos(xx * 2 * pi / 32)
    b = ((yy % 64) / 64.) ** .5
    return np.array((62, 86, 138), float) * (.55 + .55 * (a * b)[..., None])


def round_target(rings, size=512, back=(226, 184, 84)):
    im = Image.fromarray(np.clip(straw(size), 0, 255).astype("uint8")) if back else Image.new("RGB", (size, size))
    d = ImageDraw.Draw(im)
    for r, col in rings:
        d.ellipse((size / 2 - r * size, size / 2 - r * size, size / 2 + r * size, size / 2 + r * size), fill=col)
    return im


def cloth(col, mark=None, size=(256, 512), trim=(255, 226, 140)):
    b = Image.new("RGB", size, col)
    d = ImageDraw.Draw(b)
    w, h = size
    d.rectangle((0, 0, w - 1, h - 1), outline=trim, width=max(6, w // 18))
    if mark:
        r, cx, cy = w * .30, w / 2, h * .32
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=trim)
        d.ellipse((cx - r * .74, cy - r * .74, cx + r * .74, cy + r * .74), fill=col)
        if mark == "crab":
            for s in (-1, 1):
                d.pieslice((cx + s * r * .34 - r * .34, cy - r * .5, cx + s * r * .34 + r * .34, cy + r * .18), 200, 520, fill=trim)
            d.ellipse((cx - r * .42, cy - r * .1, cx + r * .42, cy + r * .5), fill=trim)
        elif mark == "horse":
            d.polygon([(cx - r * .4, cy + r * .5), (cx - r * .1, cy - r * .5), (cx + r * .15, cy - r * .55), (cx + r * .5, cy - r * .05),
                       (cx + r * .3, cy + r * .1), (cx + r * .1, cy), (cx + r * .2, cy + r * .5)], fill=trim)
    return b


def go_board(size=1024):
    im = Image.fromarray(np.clip(wood(21, (232, 178, 92), size), 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    m = size / 10.                                          # nine lines: 1/10 .. 9/10
    for i in range(1, 10):
        d.line((m, m * i, m * 9, m * i), fill=(44, 28, 16), width=5)
        d.line((m * i, m, m * i, m * 9), fill=(44, 28, 16), width=5)
    for x in (3, 5, 7):
        for y in (3, 5, 7):
            if (x == 5) == (y == 5):
                d.ellipse((m * x - 10, m * y - 10, m * x + 10, m * y + 10), fill=(44, 28, 16))
    return im


ELEMENTS = {"earth": ((120, 176, 66), (74, 116, 44)), "water": ((64, 170, 236), (24, 84, 176)), "fire": ((255, 128, 40), (206, 40, 24)),
            "air": ((236, 244, 255), (142, 188, 226)), "void": ((158, 92, 232), (62, 26, 122))}
CLOTHS = {"crab": (30, 78, 158), "lion": (232, 164, 30), "unicorn": (122, 44, 168), "red": (208, 38, 42), "white": (250, 244, 230)}


def pictures():
    save("snow", tint(1, (216, 230, 250), (255, 255, 255), 6, 512, 2))
    save("track", tint(2, (166, 104, 58), (206, 146, 88), 10, 512, 6))
    save("grass", tint(4, (78, 158, 48), (142, 206, 74), 14, 512, 7))
    save("straw", straw())
    save("wood", wood(8, (178, 104, 52)))
    save("dark", wood(9, (104, 56, 34)))
    save("stone", stones())
    save("plaster", tint(10, (244, 240, 230), (255, 253, 246), 6, 256, 2))
    save("tile", tiles())
    save("white", Image.new("RGB", (32, 32), (250, 246, 236)))
    save("black", Image.new("RGB", (32, 32), (34, 32, 44)))
    save("gold", Image.new("RGB", (32, 32), (250, 196, 52)))
    save("crimson", Image.new("RGB", (32, 32), (206, 36, 36)))
    save("steel", Image.new("RGB", (32, 32), (196, 206, 222)))
    save("jade", tint(12, (46, 170, 108), (120, 226, 164), 5, 256, 2))
    save("butt", round_target(((.46, (246, 240, 224)), (.34, (52, 120, 208)), (.23, (214, 40, 40)), (.10, (255, 214, 60)))))
    save("fan", round_target(((.48, (122, 44, 168)), (.36, (250, 244, 230)), (.24, (214, 40, 40)), (.10, (255, 214, 60))), back=None))
    g = straw(256)
    im = Image.fromarray(np.clip(g, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    d.ellipse((58, 84, 104, 134), fill=(255, 236, 90)); d.ellipse((152, 84, 198, 134), fill=(255, 236, 90))
    d.ellipse((76, 100, 94, 126), fill=(30, 20, 20)); d.ellipse((162, 100, 180, 126), fill=(30, 20, 20))
    d.line((48, 74, 106, 92), fill=(70, 34, 20), width=11); d.line((208, 74, 150, 92), fill=(70, 34, 20), width=11)
    d.polygon([(64, 168), (192, 168), (176, 214), (80, 214)], fill=(96, 26, 24))
    for x in range(72, 184, 24):
        d.polygon([(x, 168), (x + 20, 168), (x + 10, 190)], fill=(255, 250, 230))
    save("goblin", im)
    yy, xx = np.mgrid[0:256, 0:256]
    glow = np.exp(-((xx - 128) ** 2 / 9000. + (yy - 132) ** 2 / 9000.))[..., None]
    rib = (.90 + .10 * np.cos(yy * 2 * pi / 21.))[..., None]
    save("lantern", (np.array((236, 62, 36)) * (1 - glow) + np.array((255, 226, 120)) * glow) * rib)
    for k, c in CLOTHS.items():
        save("cloth_" + k, cloth(c, {"crab": "crab", "unicorn": "horse", "lion": "ring"}.get(k), trim=(196, 38, 40) if k == "white" else (255, 226, 140)))
    save("board", go_board())
    save("tatami", Image.open(SURF / "hoshi_tatami.png").convert("RGB").resize((512, 512)) if False else tint(14, (176, 190, 96), (206, 212, 122), 24, 512, 5))
    save("lacquer", tint(15, (150, 26, 30), (196, 44, 40), 4, 256, 1))
    for k, (a, b) in ELEMENTS.items():
        save("ring_" + k, tint(20 + len(k), b, a, 5, 256, 2))
    save("card_edge", Image.new("RGB", (32, 32), (240, 228, 196)))
    save("card_back", Image.new("RGB", (32, 32), (150, 30, 34)))     # (the game puts rt_memory_back.png on it)
    save("paper", tint(16, (246, 236, 208), (255, 250, 232), 5, 512, 2))
    save("ink", Image.new("RGB", (32, 32), (22, 22, 34)))
    save("skin", tint(17, (232, 180, 138), (246, 202, 160), 4, 512, 1))


# ------------------------------------------------------------------------------------------------ shapes
def box(g, x0, x1, y0, y1, z0, z1, side, top=None, s=1., bottom=False):
    P = lambda x, y, z: (x, y, z)
    fs = [([P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1)], (x1 - x0, z1 - z0), side),
          ([P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1)], (x1 - x0, z1 - z0), side),
          ([P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1)], (y1 - y0, z1 - z0), side),
          ([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], (y1 - y0, z1 - z0), side),
          ([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], (x1 - x0, y1 - y0), top or side)]
    if bottom:
        fs.append(([P(x0, y1, z0), P(x1, y1, z0), P(x1, y0, z0), P(x0, y0, z0)], (x1 - x0, y1 - y0), side))
    for pts, (u, v), m in fs:
        g.quad(pts, [(0, 0), (u / s, 0), (u / s, v / s), (0, v / s)], m)


def ground(g, x0, x1, y0, y1, m, z=0., s=4., cell=6., wave=0., seed=0):
    nx, ny = max(1, round((x1 - x0) / cell)), max(1, round((y1 - y0) / cell))
    h = lambda x, y: z + wave * (sin(x * .7 + seed) * cos(y * .9 + seed * 2) * .5 + .5)
    for i in range(nx):
        for j in range(ny):
            a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            c, d = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            q = [(a, c), (b, c), (b, d), (a, d)]
            g.quad([(x, y, h(x, y)) for x, y in q], [(x / s, y / s) for x, y in q], m)


def lathe(g, profile, m, n=16, at=(0., 0., 0.), axis="z", uv=1.):
    """a turned shape: profile = [(radius, height), ...] from the bottom up"""
    X, Y, Z = at

    def P(r, h, a):
        u, v = r * cos(a), r * sin(a)
        return {"z": (X + u, Y + v, Z + h), "y": (X + u, Y + h, Z - v), "x": (X + h, Y + u, Z + v)}[axis]
    for i in range(n):
        a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
        for k in range(len(profile) - 1):
            (r0, h0), (r1, h1) = profile[k], profile[k + 1]
            r0, r1 = max(r0, 1e-3), max(r1, 1e-3)
            g.quad([P(r0, h0, a), P(r0, h0, b), P(r1, h1, b), P(r1, h1, a)],
                   [(i / n * uv, k / (len(profile) - 1)), ((i + 1) / n * uv, k / (len(profile) - 1)),
                    ((i + 1) / n * uv, (k + 1) / (len(profile) - 1)), (i / n * uv, (k + 1) / (len(profile) - 1))], m)


def disc(g, r, m, at=(0., 0., 0.), n=20, face="-y"):
    """a flat round face with the picture laid straight on it (quads: two steps a piece)"""
    X, Y, Z = at
    for i in range(0, n, 2):
        a = [2 * pi * (i + k) / n for k in range(3)]
        pts = [(0, 0)] + [(cos(t) * r, sin(t) * r) for t in a]
        uv = [(.5 + x / r / 2, .5 + y / r / 2) for x, y in pts]
        if face == "-y":
            q = [(X + x, Y, Z + y) for x, y in pts]
        elif face == "z":
            q = [(X + x, Y + y, Z) for x, y in pts]
        else:                                                              # +y
            q = [(X - x, Y, Z + y) for x, y in pts]
        g.quad(q, uv, m)


def banner(g, x, y, z0, h, m, w=.8, pole="dark"):
    box(g, x - .05, x + .05, y - .05, y + .05, 0, z0 + h + .15, pole)
    for s in (-1, 1):
        q = [(x + .06, y + s * .012, z0), (x + .06 + w, y + s * .012, z0), (x + .06 + w, y + s * .012, z0 + h), (x + .06, y + s * .012, z0 + h)]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        g.quad(q if s < 0 else q[::-1], uv if s < 0 else uv[::-1], m)


def roof(g, x0, x1, y0, y1, z, h, over=.6, m="tile", inset=.42):
    """a hipped tile roof with a lifted lip"""
    a, b, c, d = x0 - over, x1 + over, y0 - over, y1 + over
    ix, iy = min((b - a) * inset, (d - c) * inset), (d - c) * .5 * .96
    A = [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]
    B = [(a + ix, c + iy, z + h), (b - ix, c + iy, z + h), (b - ix, d - iy, z + h), (a + ix, d - iy, z + h)]
    for i in range(4):
        j = (i + 1) % 4
        L = ((A[j][0] - A[i][0]) ** 2 + (A[j][1] - A[i][1]) ** 2) ** .5
        g.quad([A[i], A[j], B[j], B[i]], [(0, 0), (L / 2, 0), (L / 2 * .8, 1.6), (L / 2 * .2, 1.6)], m)
    g.quad(B, [(0, 0), (1, 0), (1, 1), (0, 1)], m)
    box(g, a, b, c, d, z - .14, z, "white", s=2.)
    box(g, B[0][0], B[1][0], B[0][1] - .1, B[2][1] + .1, z + h, z + h + .22, "tile")


MAT = {}


def mats(*keys):
    return {k: ("mini_%s.png" % k, {"steel": .3, "gold": .35, "lacquer": .35, "jade": .35, "black": .4}.get(k, .9)) for k in keys}


def put(name, g):
    export("mini_" + name, g, mats(*dict.fromkeys(g.materials)))
    MADE.append(name)


# ------------------------------------------------------------------------------------------------ the sets
def castle(g, y, clan, seed=0):
    """a long castle wall with a keep behind it, bright enough to read as a holiday"""
    box(g, -60, 60, y, y + 2, 0, 3.4, "stone", s=5.)
    box(g, -60, 60, y + .3, y + 1.7, 3.4, 5.0, "plaster", s=3.)
    roof(g, -60, 60, y + .3, y + 1.7, 5.05, .8, .5, inset=.01)
    for x in range(-54, 60, 9):
        box(g, x - .28, x + .28, y + .26, y + .32, 3.9, 4.5, "dark")
        banner(g, x + 4.2, y - .4, 1.7, 2.6, "cloth_" + clan, 1.2)
    for cx, w, tiers in ((-9, 7., 4), (25, 4.2, 2), (-34, 4.2, 2)):
        z, k = 0., 1.
        box(g, cx - w * 1.15, cx + w * 1.15, y + 8 - w * .8, y + 8 + w * 1.4, 0, 6., "stone", s=5.)
        z = 6.
        for t in range(tiers):
            ww, dd = w * k, w * k * .8
            box(g, cx - ww, cx + ww, y + 8 - dd, y + 8 + dd, z, z + 2.5, "plaster", s=3.)
            box(g, cx - ww - .02, cx + ww + .02, y + 8 - dd - .03, y + 8 + dd, z + .1, z + .42, "dark")
            for i in range(int(ww)):
                x = cx - ww + (i + .5) * 2 * ww / int(ww)
                box(g, x - .3, x + .3, y + 8 - dd - .04, y + 8 - dd, z + .9, z + 1.7, "dark")
            roof(g, cx - ww, cx + ww, y + 8 - dd, y + 8 + dd, z + 2.5, 1.5, .9)
            z, k = z + 3.6, k * .78


def range_yard():
    g = Geometry()                                                         # the archery yard: x across, y down the range
    ground(g, -60, 60, -14, 46, "snow", wave=.10, seed=1)
    ground(g, -13, 13, 1.6, 30, "track", z=.115, s=5.)
    for y in (10, 18, 26):
        box(g, -13, 13, y - .06, y + .06, .11, .13, "white")
    for x in (-13.4, 13.4):
        for y in range(3, 31, 3):
            box(g, x - .09, x + .09, y - .09, y + .09, 0, 1.1, "wood")
        box(g, x - .05, x + .05, 3, 30, .85, .97, "crimson")
    castle(g, 40, "crab")
    put("range", g)
    g = Geometry()                                                         # the shooting rail
    box(g, -7, 7, -.09, .09, .78, .92, "wood")
    for x in (-6.9, -3.5, 0, 3.5, 6.9):
        box(g, x - .08, x + .08, -.08, .08, 0, .80, "dark")
    for i in range(7):
        x = -7 + i * 2
        g.quad([(x + .04, -.10, .16), (x + 1.96, -.10, .16), (x + 1.96, -.10, .80), (x + .04, -.10, .80)], [(0, 0), (1, 0), (1, 1), (0, 1)], "cloth_red")
        g.quad([(x + 1.96, .10, .16), (x + .04, .10, .16), (x + .04, .10, .80), (x + 1.96, .10, .80)], [(0, 0), (1, 0), (1, 1), (0, 1)], "cloth_red")
    put("rail", g)


TILE = 24.


def track(name, side, clan):
    g = Geometry()                                                         # one 24 m length of course; the game repeats it
    ground(g, 0, TILE, -16, -.8, side, wave=.0, s=4.)
    ground(g, 0, TILE, -.8, 5.6, "track", z=.02, s=6.)
    ground(g, 0, TILE, 5.6, 40, side, wave=.0, s=4.)
    for y in (-.7, 2.4, 5.5):
        box(g, 0, TILE, y - .04, y + .04, 0, .035, "white")
    for y, h in ((-1.3, .55), (6.2, 1.05)):
        for x in range(0, 24, 3):
            box(g, x + 1.42, x + 1.58, y - .07, y + .07, 0, h, "wood")
        box(g, 0, TILE, y - .05, y + .05, h - .13, h, "crimson")
        if h > 1:
            box(g, 0, TILE, y - .04, y + .04, h * .45, h * .45 + .09, "white")
    for x, c in ((4, clan), (12, "white"), (20, "red")):
        banner(g, x, 7.1, 1.5, 2.2, "cloth_" + c, .95)
    put(name, g)


def course():
    track("track_snow", "snow", "crab")
    track("track_green", "grass", "unicorn")
    g = Geometry()                                                         # a straw hurdle across one lane (x along the course)
    lathe(g, [(.02, -1.15), (.24, -1.15), (.24, 1.15), (.02, 1.15)], "straw", 12, (0, 0, .26), "y", 3.)
    for y in (-.75, .75):
        lathe(g, [(.255, y - .07), (.255, y + .07)], "crimson", 12, (0, 0, .26), "y")
    for y in (-1.25, 1.25):
        box(g, -.06, .06, y - .06, y + .06, 0, .95, "white")
        box(g, -.10, .10, y - .10, y + .10, .95, 1.1, "crimson")
    put("hurdle", g)
    g = Geometry()                                                         # the finish: a gate over both lanes
    for y in (-1.6, 6.4):
        lathe(g, [(.20, 0), (.17, 4.3)], "crimson", 12, (0, y, 0))
        box(g, -.3, .3, y - .3, y + .3, 0, .35, "black")
    box(g, -.16, .16, -2.6, 7.4, 4.2, 4.5, "crimson")
    box(g, -.26, .26, -3.0, 7.8, 4.5, 4.72, "black")
    box(g, -.11, .11, -1.6, 6.4, 3.4, 3.58, "crimson")
    for i in range(16):                                                    # the chequered line under it
        for k in range(2):
            y0 = -.8 + i * .4
            g.quad([(-.4 + k * .4, y0, .045), (k * .4, y0, .045), (k * .4, y0 + .4, .045), (-.4 + k * .4, y0 + .4, .045)],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], "white" if (i + k) % 2 else "black")
    put("finish", g)
    g = Geometry()                                                         # the yabusame board: a square on its point
    box(g, -.05, .05, -.05, .05, 0, 1.75, "wood")
    g.quad([(0, -.07, 1.35), (.62, -.07, 1.97), (0, -.07, 2.59), (-.62, -.07, 1.97)], [(0, 0), (1, 0), (1, 1), (0, 1)], "fan")
    g.quad([(0, .0, 1.35), (-.62, .0, 1.97), (0, .0, 2.59), (.62, .0, 1.97)], [(0, 0), (1, 0), (1, 1), (0, 1)], "wood")
    put("board", g)


def targets():
    g = Geometry()
    lathe(g, [(.02, .16), (.60, .16), (.62, .08), (.62, 0), (.60, -.02)], "straw", 20, (0, 0, 0), "y", 4.)
    disc(g, .60, "butt", (0, -.025, 0))
    for x in (-.42, .42):
        box(g, x - .05, x + .05, .10, .20, -1.15, .35, "wood")
    box(g, -.5, .5, .17, .23, -.55, -.45, "wood")
    put("butt", g)
    g = Geometry()                                                         # the straw goblin: a face that begs for an arrow
    box(g, -.05, .05, .0, .1, -1.6, -.4, "wood")
    lathe(g, [(.02, -.60), (.33, -.55), (.38, -.2), (.24, .10), (.02, .12)], "straw", 12, uv=3.)
    lathe(g, [(.02, .10), (.24, .14), (.31, .32), (.25, .52), (.02, .60)], "straw", 12, uv=2.)
    g.quad([(-.27, -.30, .10), (.27, -.30, .10), (.27, -.26, .58), (-.27, -.26, .58)], [(0, 0), (1, 0), (1, 1), (0, 1)], "goblin")
    lathe(g, [(.46, .50), (.30, .60), (.02, .82)], "dark", 12)
    for s in (-1, 1):
        lathe(g, [(.02, 0), (.09, .04), (.07, .55), (.02, .60)], "straw", 8, (s * .30 - (.6 if s < 0 else 0), 0, -.06), "x")
        box(g, s * .92 - .05, s * .92 + .05, -.04, .04, -.14, .02, "crimson", bottom=True)
    put("goblin", g)
    g = Geometry()
    lathe(g, [(.02, -.42), (.20, -.40), (.34, -.18), (.34, .18), (.20, .40), (.02, .42)], "lantern", 16, uv=2.)
    for z in (-.44, .38):
        lathe(g, [(.02, z), (.21, z), (.21, z + .07), (.02, z + .07)], "black", 12)
    box(g, -.012, .012, -.012, .012, .44, 1.4, "black")
    lathe(g, [(.05, -.80), (.03, -.46)], "crimson", 6)
    put("lantern", g)
    g = Geometry()                                                         # the crow flies along +x; the wings flap as their own piece
    lathe(g, [(.01, -.42), (.09, -.30), (.17, 0), (.13, .22), (.02, .30)], "black", 10, axis="x")
    lathe(g, [(.02, .20), (.11, .26), (.11, .36), (.02, .44)], "black", 10, (0, 0, .07), "x")
    lathe(g, [(.045, .42), (.005, .58)], "gold", 6, (0, 0, .06), "x")
    g.quad([(-.75, -.16, .02), (-.35, -.07, .02), (-.35, .07, .02), (-.75, .16, .02)], [(0, 0), (1, 0), (1, 1), (0, 1)], "black")
    g.quad([(-.75, .16, .015), (-.35, .07, .015), (-.35, -.07, .015), (-.75, -.16, .015)], [(0, 0), (1, 0), (1, 1), (0, 1)], "black")
    for s in (-1, 1):
        box(g, .32, .37, s * .10 - .01, s * .10 + .01, .10, .15, "white")
    put("crow", g)
    for n, s in (("crow_wing_l", 1), ("crow_wing_r", -1)):
        g = Geometry()
        q = [(-.22, 0, 0), (.20, 0, 0), (.02, s * .85, 0), (-.34, s * .72, 0)]
        for dz, o in ((.012, s > 0), (-.012, s < 0)):
            p = [(x, y, dz) for x, y, _ in q]
            g.quad(p if o else p[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)], "black")
        put(n, g)
    g = Geometry()                                                         # the arrow flies along +y
    lathe(g, [(.011, -.45), (.011, .42)], "wood", 6, axis="y")
    lathe(g, [(.03, .40), (.002, .54)], "steel", 6, axis="y")
    for a in (0, 1):
        for s in (1, -1):
            q = [(0, -.45, 0), (0, -.24, 0), (0, -.28, .06), (0, -.47, .06)]
            q = [(p[2] * s, p[1], 0.) if a else (0., p[1], p[2] * s) for p in q]
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
            for o in (q, q[::-1]):
                g.quad(o, uv, "crimson" if a else "white")
    put("arrow", g)
    for n, m in (("bit_straw", "straw"), ("bit_paper", "crimson"), ("bit_gold", "gold")):
        g = Geometry()
        box(g, -.09, .09, -.02, .02, -.02, .02, m, bottom=True)
        put(n, g)


def tabletop():
    g = Geometry()                                                         # a bright tatami room, open to a garden at the back
    for i in range(-3, 4):
        for j in range(-2, 4):
            ground(g, i * 2 - 1, i * 2 + 1, j * 1. - .5, j * 1. + .5, "tatami", s=2., cell=2.)
            box(g, i * 2 - 1, i * 2 + 1, j - .5, j - .46, -.02, .004, "dark")
    ground(g, -30, 30, 3.5, 34, "grass", z=-.35, s=4.)
    box(g, -7, 7, 3.5, 4.4, -.35, -.02, "wood", s=1.5)
    for x in (-7, -3.6, 3.6, 7):
        box(g, x - .10, x + .10, 3.36, 3.56, 0, 3.2, "dark")
    box(g, -7.2, 7.2, 3.34, 3.58, 2.7, 2.95, "dark")
    for x0, x1 in ((-7, -3.6), (3.6, 7)):                                  # paper screens
        box(g, x0, x1, 3.42, 3.50, .0, 2.7, "paper", s=2.)
        for k in range(5):
            x = x0 + (x1 - x0) * k / 4
            box(g, x - .025, x + .025, 3.38, 3.42, 0, 2.7, "dark")
        for z in (.06, .7, 1.35, 2.0):
            box(g, x0, x1, 3.38, 3.42, z, z + .04, "dark")
    box(g, -26, 26, 20, 20.6, -.35, 2.0, "plaster", s=3.)
    roof(g, -26, 26, 20, 20.6, 2.05, .5, .4, inset=.01)
    put("room", g)
    g = Geometry()                                                         # a low lacquer table, .42 high
    box(g, -1.05, 1.05, -.62, .62, .36, .42, "lacquer", s=1., bottom=True)
    for x in (-.95, .95):
        for y in (-.52, .52):
            box(g, x - .05, x + .05, y - .05, y + .05, 0, .36, "black")
    box(g, -1.07, 1.07, -.64, -.62, .355, .425, "gold")
    box(g, -1.07, 1.07, .62, .64, .355, .425, "gold")
    put("table", g)
    g = Geometry()                                                         # the go board: nine lines, one every .1 (centre 0,0; top at .30)
    box(g, -.5, .5, -.5, .5, .10, .30, "wood", "board_", s=1.)
    g.materials = ["board" if m == "board_" else m for m in g.materials]
    for x in (-.4, .4):
        for y in (-.4, .4):
            lathe(g, [(.03, 0), (.06, .05), (.05, .10)], "dark", 8, (x, y, 0))
    put("goban", g)
    for n, m in (("stone_black", "black"), ("stone_white", "white")):
        g = Geometry()
        lathe(g, [(.002, 0), (.030, .002), (.044, .013), (.030, .024), (.002, .027)], m, 16)
        put(n, g)
    g = Geometry()                                                         # a playing card, face up on top (z), its back below
    w, h, t = .30, .36, .012
    box(g, -w / 2, w / 2, -h / 2, h / 2, -t / 2, t / 2, "card_edge")
    g.quad([(-w / 2 + .008, -h / 2 + .008, t / 2 + .001), (w / 2 - .008, -h / 2 + .008, t / 2 + .001), (w / 2 - .008, h / 2 - .008, t / 2 + .001), (-w / 2 + .008, h / 2 - .008, t / 2 + .001)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], "paper")
    g.quad([(w / 2, -h / 2, -t / 2 - .001), (-w / 2, -h / 2, -t / 2 - .001), (-w / 2, h / 2, -t / 2 - .001), (w / 2, h / 2, -t / 2 - .001)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], "card_back")
    put("card", g)
    g = Geometry()                                                         # a brush, tip at the origin, leaning back
    lathe(g, [(.001, 0), (.022, .07), (.020, .12)], "ink", 10)
    lathe(g, [(.021, .12), (.021, .15)], "gold", 10)
    lathe(g, [(.017, .15), (.015, .62), (.004, .64)], "crimson", 10)
    put("brush", g)
    g = Geometry()                                                         # the skin (or paper) the design goes on
    ground(g, -.9, .9, -.55, .55, "skin", z=.02, s=1.8, cell=2.)
    box(g, -.95, .95, -.60, .60, 0, .018, "wood")
    put("canvas", g)
    g = Geometry()
    lathe(g, [(.05, 0), (.052, .003), (.001, .004)], "ink", 12)
    put("dot", g)


def rings():
    for k in ELEMENTS:                                                     # five standing rings of coloured stone
        g = Geometry()
        n, m, r, q = 24, 8, .62, .13
        for i in range(n):
            for j in range(m):
                def P(a, b):
                    return ((r + q * cos(b)) * cos(a), q * sin(b), .95 + (r + q * cos(b)) * sin(a))
                a0, a1, b0, b1 = 2 * pi * i / n, 2 * pi * (i + 1) / n, 2 * pi * j / m, 2 * pi * (j + 1) / m
                g.quad([P(a0, b0), P(a1, b0), P(a1, b1), P(a0, b1)][::-1], [(i / n * 3, j / m), ((i + 1) / n * 3, j / m), ((i + 1) / n * 3, (j + 1) / m), (i / n * 3, (j + 1) / m)][::-1], "ring_" + k)
        put("ring_" + k, g)
    g = Geometry()                                                         # (the foot stays when its ring tips over)
    lathe(g, [(.42, 0), (.40, .16), (.26, .22), (.20, .30), (.01, .31)], "stone", 14, uv=3.)
    put("ring_foot", g)
    g = Geometry()                                                         # the shrine floor they stand on
    ground(g, -26, 26, -8, 30, "grass", z=-.02, s=4.)
    lathe(g, [(5.2, 0), (5.2, .14), (.01, .15)], "stone", 40, (0, 1.2, 0), uv=12.)
    lathe(g, [(3.3, .15), (3.3, .17), (.01, .175)], "white", 40, (0, 1.2, 0), uv=8.)
    put("circle", g)


def clues():
    """the Kitsuki table: one object a clue, about .3 across (RokuganTable3D.sk: ev_<case><choice>)"""
    G = Geometry
    B, L = box, lathe

    def ev(k, *parts):
        g = G()
        for f in parts:
            f(g)
        put("ev_" + k, g)
    b = lambda x0, x1, y0, y1, z0, z1, m, t=None: (lambda g: B(g, x0, x1, y0, y1, z0, z1, m, t, bottom=True))
    l = lambda pr, m, at=(0, 0, 0), ax="z", n=14: (lambda g: L(g, pr, m, n, at, ax))
    sandal = lambda x, snow=None: [b(x - .05, x + .05, -.14, .14, 0, .025, "straw"), b(x - .055, x + .055, .02, .045, .025, .06, "crimson")] + (
        [l([(.055, 0), (.045, .03), (.002, .045)], snow, (x, -.05, .025)), b(x - .09, x + .09, -.19, .19, .0, .006, "cloth_white")] if snow else [])
    scroll = lambda m, y=0.: [l([(.03, -.17), (.03, .17)], m, (0, y, .035), "x"), l([(.018, -.2), (.018, .2)], "dark", (0, y, .035), "x")]
    # the sake-seller: ledger, wet umbrella, dry sandals, cold brazier
    ev("00", b(-.13, .13, -.17, .17, 0, .05, "paper", "cloth_crab"), b(-.13, -.11, -.17, .17, .05, .056, "crimson"), b(-.03, .07, -.05, .10, .05, .056, "paper"))
    ev("01", l([(.24, 0), (.17, .08), (.09, .14), (.01, .18)], "crimson", (0, 0, .04)), l([(.012, .0), (.012, .30)], "dark"), l([(.20, 0), (.001, .004)], "ring_water", (.14, -.12, 0)))
    ev("02", *(sandal(-.08) + sandal(.08)))
    ev("03", l([(.10, 0), (.19, .06), (.20, .16), (.17, .17)], "stone"), l([(.165, .15), (.001, .152)], "black"))
    # the groom: trough, bridle, muddy hoof, hay
    ev("10", b(-.24, .24, -.11, .11, 0, .13, "wood"), b(-.21, .21, -.085, .085, .13, .134, "ring_water"))
    ev("11", b(-.03, .03, .05, .09, 0, .36, "wood"), b(-.02, .02, -.04, .06, .28, .32, "dark"), l([(.10, -.012), (.12, 0), (.10, .012), (.10, -.012)], "crimson", (0, -.03, .20), "y"), b(-.10, .10, -.045, -.03, .1, .12, "gold"))
    ev("12", l([(.14, 0), (.12, .10), (.07, .15), (.06, .30), (.001, .31)], "dark"), l([(.17, 0), (.15, .035), (.13, .05)], "crimson"), l([(.22, 0), (.001, .008)], "track"))
    ev("13", b(-.18, .18, -.11, .11, 0, .20, "straw"), b(-.09, -.06, -.113, .113, 0, .205, "crimson"), b(.06, .09, -.113, .113, 0, .205, "crimson"))
    # the lady-in-waiting: plain seal, fan, poem, brush with blue ink
    ev("20", b(-.17, .17, -.11, .11, 0, .012, "paper"), l([(.04, 0), (.035, .012), (.001, .014)], "straw", (0, 0, .012)))
    ev("21", b(-.03, .03, -.17, .17, 0, .035, "crimson"), b(-.032, .032, -.17, -.12, -.001, .04, "gold"))
    ev("22", b(-.10, .10, .0, .012, .02, .36, "paper"), b(-.12, .12, -.004, .016, .35, .37, "dark"), b(-.05, -.035, -.006, .0, .1, .32, "ink"), b(0., .015, -.006, .0, .14, .32, "ink"), b(.05, .065, -.006, .0, .08, .32, "ink"))
    ev("23", b(-.10, .10, -.07, .07, 0, .03, "black"), b(-.07, .03, -.045, .045, .03, .034, "ring_water"), l([(.004, -.18), (.02, -.12), (.018, -.09)], "ring_water", (0, .02, .06), "x"), l([(.013, -.09), (.012, .2)], "wood", (0, .02, .06), "x"))
    # the gate guard: bar, footprints in the frost, spear, cup
    ev("30", b(-.26, .26, -.035, .035, .05, .12, "wood"), b(-.2, -.15, -.06, .06, 0, .15, "black"), b(.15, .2, -.06, .06, 0, .15, "black"))
    ev("31", b(-.22, .22, -.16, .16, 0, .012, "snow"), *[b(x - .025, x + .025, y - .045, y + .045, .012, .014, "stone") for x, y in ((-.14, -.06), (-.04, .05), (.06, -.05), (.16, .06))])
    ev("32", l([(.012, -.27), (.012, .18)], "dark", (0, 0, .03), "x"), l([(.03, .17), (.002, .30)], "steel", (0, 0, .03), "x"), l([(.02, .15), (.02, .18)], "crimson", (0, 0, .03), "x"))
    ev("33", l([(.045, 0), (.07, .05), (.075, .10), (.066, .10), (.05, .03), (.001, .02)], "jade"))
    # the monk: mat, ash, snowy sandals, sutra
    ev("40", l([(.20, 0), (.205, .03), (.19, .06), (.001, .065)], "cloth_lion"))
    ev("41", l([(.07, 0), (.11, .05), (.10, .10), (.09, .09)], "gold"), l([(.09, .085), (.001, .10)], "snow"), l([(.004, .09), (.004, .13)], "crimson"))
    ev("42", *(sandal(-.08, "snow") + sandal(.08, "snow")))
    ev("43", *(scroll("paper") + [b(-.15, .15, -.16, -.02, 0, .006, "paper"), b(-.1, .1, -.12, -.11, .006, .008, "ink"), b(-.1, .1, -.08, -.07, .006, .008, "ink")]))
    # the jade merchant: bill, box, chop, the light stone on the scales
    ev("50", b(-.11, .11, -.16, .16, 0, .008, "paper"), b(-.07, .07, .08, .09, .008, .01, "ink"), b(-.07, .07, .03, .04, .008, .01, "ink"), b(.02, .07, -.11, -.06, .008, .012, "crimson"))
    ev("51", b(-.14, .14, -.10, .10, 0, .12, "lacquer"), b(-.145, .145, -.105, .105, .12, .15, "black"), b(-.03, .03, -.112, -.10, .08, .14, "gold"))
    ev("52", b(-.035, .035, -.035, .035, 0, .14, "jade"), b(-.037, .037, -.037, .037, 0, .015, "crimson"), l([(.035, .14), (.03, .18), (.001, .20)], "jade"))
    ev("53", b(-.05, .05, -.04, .04, 0, .02, "dark"), l([(.012, 0), (.012, .30)], "gold"), b(-.20, .20, -.008, .008, .28, .295, "gold"),
       l([(.07, 0), (.08, .02), (.001, .02)], "gold", (-.19, 0, .17)), l([(.07, 0), (.08, .02), (.001, .02)], "gold", (.19, 0, .08)),
       l([(.001, 0), (.045, .02), (.04, .06), (.001, .08)], "jade", (-.19, 0, .19)), b(.155, .225, -.03, .03, .10, .16, "black"))


def light():
    """rt_mini_bright in renderset.json: clear sun, no lens blur, hardly any haze"""
    p = R / "_tools/rpgcobo-tool/project/resource/renderset.json"
    raw = p.read_text(encoding="utf8")
    d = json.loads(raw)
    s = copy.deepcopy(next(r for r in d["rendersets"] if r["id"] == "rt_crab_ch1_coast_sunlit"))
    s.update(id="rt_mini_bright", name={"en": "Mini-games: bright", "ja": "Mini-games: bright"})
    rgba = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    s["envlights"][0].update(color=rgba(0xfff3dcff), scolor=rgba(0xfff3dcff), power=2300, head=-38, pitch=52)
    s["envlights"][0]["shadow"].update(shadowdens=.45, shadowsoft=.3)
    s["ibl"].update(iblcolor=rgba(0xf2f6ffff), ibldiff=640)
    s["fog"]["density"] = .0006
    s["postfx"].update(dofblur=0., bloompow=.12, bloomthrs=.95)
    d["rendersets"] = [r for r in d["rendersets"] if r["id"] != s["id"]] + [s]
    p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="")


if __name__ == "__main__":
    light()
    pictures()
    clues()
    range_yard()
    course()
    targets()
    tabletop()
    rings()
    (ENV / "tex").mkdir(exist_ok=True)
    total = 0
    used = set()
    for n in MADE:
        for ext in (".pm", ".mdl"):
            shutil.copyfile(WORK / ("mini_%s%s" % (n, ext)), ENV / ("mini_%s%s" % (n, ext)))
            total += (ENV / ("mini_%s%s" % (n, ext))).stat().st_size
    for p in sorted((WORK / "tex").glob("mini_*.png")):
        shutil.copyfile(p, ENV / "tex" / p.name)
        total += p.stat().st_size
    print("%d models, %.1f MB" % (len(MADE), total / 1e6))
