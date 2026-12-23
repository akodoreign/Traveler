"""Build Shiro Hiruma, the standing Crab castle (user 2026-12-22): maps M461 M462 M463 M184 M185 M186.

    ../venv/Scripts/python -X utf8 -E tools/build_shiro_hiruma.py [art]        (art = meshes and rows only)

Collision and events come from tools/gen_maps.py (hiruma_* builders; heights and the barrier only, no voxel art).
Everything seen is built here from m.kind: a stone and timber mesh per map, existing props, gates tied to flags.
The .bw worlds go through the engine; map.json keeps every old event of M461-M463 (only positions change).
M808 (the battle map) is not touched. Safe to run again.
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import time
from math import cos, pi, sin
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / "tools"), str(R / "_art/sources/environment3d")]
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import engine_lock
import export_coast
import gen_maps as gm
from export_coast import Geometry, export

TOOL = Path(gm.BUILD_TOOL)
LIVE = R / "_tools/rpgcobo-tool/project"
ENV = LIVE / "resource/native_environment"
SURF = R / "_art/sources/environment3d/surface_sources"
WORK = R / "_art/preview/hiruma/build"
STAGE = WORK / "stage"
(STAGE / "tex").mkdir(parents=True, exist_ok=True)
export_coast.STAGE = STAGE
MAPS = gm.HIRUMA_CASTLE
P = "hiruma2_"


# ------------------------------------------------------------------ textures (bright, never washed out)
def noise(seed, size=1024, cells=16):
    rng = np.random.default_rng(seed)
    a = rng.random((cells, cells))
    a = np.tile(a, (3, 3))
    im = Image.fromarray(np.uint8(a * 255)).resize((size * 3, size * 3), Image.BICUBIC)
    return np.asarray(im, float)[size:2 * size, size:2 * size] / 255.


def grain(name, size=1024):
    a = np.asarray(Image.open(SURF / name).convert("L").resize((size, size)), float)
    return np.clip((a - np.median(a)) / max(a.std(), 1.), -2, 2)


def save(name, rgb):
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(STAGE / "tex" / (P + name + ".png"))


def blocks(name, colours, mortar, rows, per_row, seed, jitter=.3, moss=None, bevel=9, scan="rock_01_diff_1k.jpg"):
    """Irregular ashlar / flagstones / planks / tiles that wrap at the edges."""
    S = 1024
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (S, S), mortar)
    d = ImageDraw.Draw(im)
    hl = Image.new("L", (S, S), 128)
    h = ImageDraw.Draw(hl)
    y = 0
    heights = rng.uniform(1 - jitter, 1 + jitter, rows)
    heights = heights / heights.sum() * S
    for r in range(rows):
        y1 = y + heights[r]
        w = rng.uniform(1 - jitter, 1 + jitter, per_row)
        w = w / w.sum() * S
        x = rng.uniform(0, S)
        for k in range(per_row):
            c = np.array(colours[rng.integers(len(colours))], float) * rng.uniform(.9, 1.08)
            g = 7
            for off in (-S, 0):
                box = (x + off + g / 2, y + g / 2, x + off + w[k] - g / 2, y1 - g / 2)
                d.rounded_rectangle(box, radius=14, fill=tuple(int(v) for v in np.clip(c, 0, 255)))
                h.line((box[0] + 8, box[1] + bevel / 2, box[2] - 8, box[1] + bevel / 2), fill=176, width=bevel)
                h.line((box[0] + 8, box[3] - bevel / 2, box[2] - 8, box[3] - bevel / 2), fill=84, width=bevel)
            x = (x + w[k]) % S
        y = y1
    rgb = np.asarray(im, float)
    light = (np.asarray(hl.filter(ImageFilter.GaussianBlur(3)), float) - 128) / 128
    rgb *= (1 + .55 * light)[..., None]
    rgb *= (1 + .09 * grain(scan) + .16 * (noise(seed + 1, S, 9) - .5))[..., None]
    if moss:
        m = np.clip((noise(seed + 2, S, 7) * .7 + noise(seed + 3, S, 40) * .3 - .57) * 9, 0, 1)[..., None]
        rgb = rgb * (1 - .75 * m) + np.array(moss, float) * .75 * m * (1 + .12 * grain(scan))[..., None]
    save(name, rgb)


def textures():
    blocks("ishi", [(124, 140, 170), (146, 148, 164), (108, 124, 160), (160, 142, 138), (132, 138, 152)],
           (40, 38, 62), 6, 4, 11, .28, moss=(132, 150, 48), bevel=16)
    blocks("cap", [(226, 204, 164), (204, 182, 150), (232, 214, 178)], (112, 86, 62), 4, 3, 12, .2)
    blocks("paving", [(214, 164, 104), (196, 152, 108), (224, 184, 120), (176, 136, 112), (190, 144, 96)],
           (112, 74, 52), 5, 5, 13, .3, moss=(146, 142, 52), bevel=7)
    blocks("walk", [(202, 186, 160), (184, 170, 154), (214, 196, 162)], (104, 82, 66), 5, 4, 14, .25, bevel=7)
    blocks("cellar", [(150, 122, 122), (170, 132, 108), (134, 116, 126), (176, 146, 116)], (72, 46, 52), 5, 4, 15, .3,
           moss=(70, 142, 120), bevel=10)
    blocks("plank", [(172, 98, 50), (188, 112, 56), (156, 86, 46), (196, 124, 62)], (64, 28, 16), 8, 2, 16, .15,
           bevel=5, scan="castle_cedar_board_scan.png")
    blocks("timber", [(132, 56, 38), (146, 64, 40), (118, 48, 36)], (60, 22, 18), 4, 1, 17, .1, bevel=6,
           scan="castle_cedar_board_scan.png")
    blocks("roof", [(46, 96, 148), (38, 82, 134), (60, 112, 160), (44, 90, 128)], (18, 30, 66), 7, 8, 18, .06,
           bevel=20, scan="rock_01_diff_1k.jpg")
    blocks("rock", [(176, 96, 66), (156, 82, 68), (194, 112, 72), (142, 78, 80)], (96, 44, 44), 4, 3, 19, .5,
           bevel=26)
    blocks("tile_floor", [(96, 122, 150), (112, 134, 156), (86, 108, 140)], (44, 50, 70), 4, 4, 20, .02, bevel=8)
    blocks("iron", [(62, 70, 96), (72, 78, 100)], (30, 30, 46), 8, 6, 21, .02, bevel=14)
    # plaster: warm white, rain streaks and a few cracks to the wattle
    S = 1024
    rgb = np.array((246, 232, 202), float) * (1 + .05 * grain("cakon_plaster_scan.png"))[..., None]
    streak = np.asarray(Image.fromarray(np.uint8(noise(31, S, 48) * 255)).crop((0, 0, S, 24)).resize((S, S)), float) / 255
    fall = np.clip(1 - np.linspace(0, 1.25, S), 0, 1)[:, None]
    stain = np.clip((streak - .48) * 3, 0, 1) * (.35 + .65 * fall)
    rgb = rgb * (1 - .42 * stain[..., None]) + np.array((150, 118, 80), float) * .42 * stain[..., None]
    patch = np.clip((noise(32, S, 6) * .75 + noise(33, S, 30) * .25 - .68) * 14, 0, 1)[..., None]
    rgb = rgb * (1 - patch) + np.array((190, 130, 76), float) * patch * (1 + .2 * grain("rock_01_diff_1k.jpg"))[..., None]
    save("plaster", rgb)
    # Taint: deep violet with glowing magenta veins
    a, b = noise(41, S, 14), noise(42, S, 30)
    vein = np.clip(1 - np.abs(a - .5) * 14, 0, 1) + .6 * np.clip(1 - np.abs(b - .5) * 14, 0, 1)
    rgb = np.array((78, 30, 92), float) + 60 * (noise(43, S, 8) - .5)[..., None]
    rgb = rgb + np.clip(vein, 0, 1)[..., None] * (np.array((250, 70, 190), float) - rgb)
    save("taint", rgb)
    for name, col in (("ivy", (150, 112, 44)), ("ivy2", (112, 100, 40)), ("dark", (34, 18, 34)),
                      ("straw", (222, 178, 84)), ("red", (188, 42, 40)), ("gold", (232, 178, 66)),
                      ("sky", (170, 214, 244))):
        save(name, np.array(col, float) * (1 + .14 * grain("rock_01_diff_1k.jpg", 256))[..., None])
    blocks("tatami", [(206, 190, 98), (196, 178, 90)], (60, 74, 48), 2, 1, 22, .02, bevel=4,
           scan="castle_cedar_board_scan.png")
    # the banner: deep Crab blue, a red crab of our own drawing, torn at the foot
    w, h = 384, 1024
    im = Image.new("RGB", (w, h), (34, 70, 140))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 90), fill=(22, 36, 84))
    d.rectangle((24, 112, w - 25, h - 60), outline=(232, 178, 66), width=8)
    cx, cy, s = w // 2, 400, 135
    red, dk = (214, 52, 40), (120, 20, 26)
    d.ellipse((cx - s * .72, cy - s * .48, cx + s * .72, cy + s * .48), fill=red, outline=dk, width=6)
    for side in (-1, 1):
        for k in range(3):
            y = cy - s * .1 + k * s * .26
            d.line((cx + side * s * .6, y, cx + side * s * 1.02, y + s * .04, cx + side * s * 1.1, y + s * .34),
                   fill=red, width=18, joint="curve")
        d.line((cx + side * s * .5, cy - s * .3, cx + side * s * .92, cy - s * .62, cx + side * s * .8, cy - s * .92),
               fill=red, width=30, joint="curve")
        x = cx + side * s * .7
        d.pieslice((x - s * .34, cy - s * 1.45, x + s * .34, cy - s * .77), 300 if side < 0 else -30,
                   210 if side < 0 else 240, fill=red)
        d.ellipse((cx + side * s * .2 - 12, cy - s * .38, cx + side * s * .2 + 12, cy - s * .38 + 24), fill=dk)
    arr = np.asarray(im, float) * (1 + .06 * grain("cakon_plaster_scan.png", 1024)[:h, :w])[..., None]
    Image.fromarray(np.uint8(np.clip(arr, 0, 255))).save(STAGE / "tex" / (P + "banner.png"))


ROUGH = {"iron": .5, "gold": .4, "roof": .7}
SPREAD = {"ishi": 3.2, "cap": 1.6, "paving": 3.0, "walk": 2.6, "cellar": 2.8, "plank": 2.4, "timber": 1.6,
          "roof": 1.8, "rock": 4.0, "plaster": 4.0, "taint": 2.5, "tatami": 1.8, "tile_floor": 2.0, "iron": 1.2}


# ------------------------------------------------------------------ geometry: points are (x, z north, y up), metres
class Art:
    def __init__(self, m, seed):
        self.m, self.g = m, Geometry()
        self.rng = np.random.default_rng(seed)
        self.props, self.lights, self.fires, self.gates = [], [], [], []

    def quad(self, pts, mat, hint=None, uv=None):
        pts = [tuple(map(float, p)) for p in pts]
        for k in range(4):                        # the exporter takes its normal from the first three corners
            q = pts[k:] + pts[:k]
            n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
            if np.linalg.norm(n) > 1e-7:
                pts = q
                if uv is not None:
                    uv = uv[k:] + uv[:k]
                break
        else:
            return
        flip = hint is not None and float(np.dot(n, hint)) < 0
        if uv is None:
            s = SPREAD.get(mat, 2.)
            a = np.abs(n)
            i, j = (0, 1) if a[2] >= a[0] and a[2] >= a[1] else (0, 2) if a[1] >= a[0] else (1, 2)
            uv = [(p[i] / s, p[j] / s) for p in pts]
        if flip:
            pts, uv = pts[::-1], uv[::-1]
        self.g.quad(pts, uv, P + mat)

    def solid(self, c, mat, top=None):
        """A box from 8 corners: bottom (0..3 anticlockwise from x0z0) then top."""
        centre = np.mean(c, 0)
        for ix, m in (((0, 1, 2, 3), mat), ((4, 5, 6, 7), top or mat), ((0, 1, 5, 4), mat), ((1, 2, 6, 5), mat),
                      ((2, 3, 7, 6), mat), ((3, 0, 4, 7), mat)):
            pts = [c[i] for i in ix]
            self.quad(pts, m, hint=np.mean(pts, 0) - centre)

    def box(self, x0, z0, y0, x1, z1, y1, mat, top=None):
        self.solid([(x0, z0, y0), (x1, z0, y0), (x1, z1, y0), (x0, z1, y0),
                    (x0, z0, y1), (x1, z0, y1), (x1, z1, y1), (x0, z1, y1)], mat, top)

    def stick(self, a, b, w, mat, h=None):
        """A beam from a to b (any direction)."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        d /= np.linalg.norm(d)
        s = np.cross(d, (0, 0, 1.) if abs(d[2]) < .9 else (1., 0, 0))
        s /= np.linalg.norm(s)
        u = np.cross(s, d)
        s, u = s * w / 2, u * (h or w) / 2
        self.solid([a - s - u, a + s - u, b + s - u, b - s - u, a - s + u, a + s + u, b + s + u, b - s + u], mat)

    # ---- the set pieces --------------------------------------------------------------
    def rubble(self, x, z, y, rx, rz, n, big=.45, mats=("ishi", "cap", "rock")):
        for _ in range(n):
            px, pz = x + self.rng.uniform(-rx, rx), z + self.rng.uniform(-rz, rz)
            s = self.rng.uniform(.14, big)
            a = self.rng.uniform(0, pi)
            dx, dz = cos(a) * s / 2, sin(a) * s / 2
            ex, ez = -dz * self.rng.uniform(.6, 1.1), dx * self.rng.uniform(.6, 1.1)
            h = s * self.rng.uniform(.4, .8)
            tilt = self.rng.uniform(-.12, .12)
            base = [(px - dx - ex, pz - dz - ez, y - .05), (px + dx - ex, pz + dz - ez, y - .05),
                    (px + dx + ex, pz + dz + ez, y - .05), (px - dx + ex, pz - dz + ez, y - .05)]
            top = [(p[0] * .96 + px * .04, p[1] * .96 + pz * .04, y + h + (tilt if i in (1, 2) else -tilt))
                   for i, p in enumerate(base)]
            self.solid(base + top, mats[self.rng.integers(len(mats))])

    def roof(self, x0, z0, x1, z1, y, rise=1.3, eave=.55, mat="roof", holes=()):
        """Hip-and-gable tiled roof over the rectangle, eaves lifted at the corners. holes: (side, t0, t1) bites."""
        x0, x1, z0, z1 = x0 - eave, x1 + eave, z0 - eave, z1 + eave
        run = min(z1 - z0, x1 - x0) / 2
        cz = (z0 + z1) / 2
        r0, r1 = x0 + run * .85, x1 - run * .85
        if r1 < r0:
            r0 = r1 = (x0 + x1) / 2
        ridge = y + rise
        lift = .16

        def slope(e0, e1, t0, t1, side):
            n = max(3, int(np.linalg.norm(np.subtract(e1[:2], e0[:2])) / .5))
            for i in range(n):
                a, b = i / n, (i + 1) / n
                for j in range(3):
                    v0, v1 = j / 3, (j + 1) / 3

                    def at(u, v):
                        low = np.array(e0, float) * (1 - u) + np.array(e1, float) * u
                        low[2] += lift * abs(u - .5) ** 3 * 8
                        high = np.array(t0, float) * (1 - u) + np.array(t1, float) * u
                        p = low * (1 - v) + high * v
                        p[2] -= .10 * sin(pi * v)                                 # the sag of a tiled slope
                        return p
                    if any(s == side and h0 <= (a + b) / 2 <= h1 and j < 2 for s, h0, h1 in holes):
                        if j == 0:
                            self.stick(at((a + b) / 2, 0), at((a + b) / 2, .72), .09, "timber")
                        continue
                    q = [at(a, v0), at(b, v0), at(b, v1), at(a, v1)]
                    along = np.linalg.norm(np.subtract(e1[:2], e0[:2]))
                    self.quad(q, mat, hint=(0, 0, 1),
                              uv=[(a * along / 1.8, v0), (b * along / 1.8, v0), (b * along / 1.8, v1), (a * along / 1.8, v1)])
                    self.quad([p - (0, 0, .05) for p in q], "timber", hint=(0, 0, -1))
                self.stick((*(np.array(e0[:2]) * (1 - a) + np.array(e1[:2]) * a), e0[2] + lift * abs(a - .5) ** 3 * 8),
                           (*(np.array(e0[:2]) * (1 - b) + np.array(e1[:2]) * b), e0[2] + lift * abs(b - .5) ** 3 * 8),
                           .12, "iron")
        slope((x0, z0, y), (x1, z0, y), (r0, cz, ridge), (r1, cz, ridge), "s")
        slope((x1, z1, y), (x0, z1, y), (r1, cz, ridge), (r0, cz, ridge), "n")
        slope((x0, z1, y), (x0, z0, y), (r0, cz, ridge), (r0, cz, ridge), "w")
        slope((x1, z0, y), (x1, z1, y), (r1, cz, ridge), (r1, cz, ridge), "e")
        self.stick((r0 - .15, cz, ridge + .08), (r1 + .15, cz, ridge + .08), .24, "iron")
        for x in (r0 - .15, r1 + .15):
            self.box(x - .14, cz - .14, ridge + .12, x + .14, cz + .14, ridge + .48, "gold")

    def front(self, x0, x1, z, y0, y1, windows=True, step=1.5):
        """Timber framing and lattice windows on a south-facing plaster face at z."""
        for y in (y0 + .08, (y0 + y1) / 2 + .15, y1 - .08):
            self.box(x0, z - .07, y - .07, x1, z + .02, y + .07, "timber")
        n = max(1, int(round((x1 - x0) / step)))
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            self.box(x - .08, z - .09, y0, x + .08, z + .02, y1, "timber")
        if windows:
            for i in range(n):
                if (x1 - x0) / n < 1.0:
                    continue
                cx = x0 + (x1 - x0) * (i + .5) / n
                wy = y0 + (y1 - y0) * .2
                self.box(cx - .36, z - .035, wy, cx + .36, z + .02, wy + .55, "dark")
                for k in range(-2, 3):
                    self.box(cx + k * .14 - .025, z - .065, wy, cx + k * .14 + .025, z - .03, wy + .55, "timber")
                self.box(cx - .42, z - .09, wy - .07, cx + .42, z, wy, "cap")

    def yagura(self, x0, z0, x1, z1, y, storeys=2, height=1.7, holes=()):
        for s in range(storeys):
            self.box(x0, z0, y, x1, z1, y + height, "plaster")
            self.front(x0, x1, z0, y, y + height)
            for x, out in ((x0, -1), (x1, 1)):
                for zz in np.arange(z0, z1 + .01, max(.9, (z1 - z0) / 3)):
                    self.box(x - .06 + out * .03, zz - .07, y, x + .06 + out * .03, zz + .07, y + height, "timber")
                self.box(x - .08, z0, y + height - .18, x + .08, z1, y + height, "timber")
            y += height
            last = s == storeys - 1
            self.roof(x0, z0, x1, z1, y, rise=1.35 if last else .6, eave=.55, holes=holes if last else ())
            if not last:
                y += .42
                x0, x1, z0, z1 = x0 + .45, x1 - .45, z0 + .3, z1 - .3

    def dobei(self, a0, a1, at, y, axis="x", h=1.15, gaps=()):
        """A roofed plaster parapet wall with loopholes, along x (or z), its foot at y."""
        def bx(u0, u1, t0, t1, y0, y1, mat):
            if axis == "x":
                self.box(u0, at + t0, y0, u1, at + t1, y1, mat)
            else:
                self.box(at + t0, u0, y0, at + t1, u1, y1, mat)
        u = a0
        while u < a1 - .01:
            e = min(a1, u + 1.0)
            if not any(g0 < e and u < g1 for g0, g1 in gaps):
                bx(u, e, -.17, .17, y, y + .22, "ishi")
                bx(u, e, -.13, .13, y + .22, y + h, "plaster")
                bx(u, e, -.30, .30, y + h, y + h + .09, "roof")
                bx(u, e, -.18, .18, y + h + .09, y + h + .19, "roof")
                bx(u, e, -.07, .07, y + h + .19, y + h + .27, "iron")
                mid = (u + e) / 2
                if int(mid * 2) % 2 == 0:
                    bx(mid - .09, mid + .09, -.145, -.12, y + .52, y + .74, "dark")
                else:
                    bx(mid - .12, mid + .12, -.145, -.12, y + .55, y + .66, "dark")
                bx(u, u + .09, -.15, .15, y + .22, y + h, "timber")
            else:
                self.rubble(*((u + .5, at) if axis == "x" else (at, u + .5)), y, .45, .2, 6, .34)
            u = e

    def banner(self, x, z, y, w=.9, h=2.4, torn=True):
        """Hung flat on a south face at z, its top at y."""
        n = 6
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            drop = h * (1 - (self.rng.uniform(0, .28) if torn else 0))
            x0, x1 = x - w / 2 + u0 * w, x - w / 2 + u1 * w
            self.quad([(x0, z - .06, y - drop), (x1, z - .06, y - drop), (x1, z - .06, y), (x0, z - .06, y)],
                      "banner", hint=(0, -1, 0), uv=[(u0, 1 - drop / h), (u1, 1 - drop / h), (u1, 1), (u0, 1)])
        self.stick((x - w / 2 - .15, z - .08, y + .04), (x + w / 2 + .15, z - .08, y + .04), .09, "timber")

    def ivy(self, x0, x1, z, y0, y1, n=160, axis="x"):
        """Dead ivy creeping up a south face (leaves as small quads, a few stems)."""
        for _ in range(max(2, n // 40)):
            x = self.rng.uniform(x0, x1)
            y = y0
            while y < y1 - .1:
                nx = x + self.rng.uniform(-.25, .25)
                ny = y + self.rng.uniform(.2, .45)
                self.stick((x, z - .03, y), (nx, z - .03, min(ny, y1)), .035, "timber")
                for _k in range(max(3, n // 25)):
                    px = nx + self.rng.normal(0, .22)
                    py = min(y1 - .06, ny + self.rng.normal(0, .18))
                    s = self.rng.uniform(.05, .1)
                    self.quad([(px - s, z - .05, py), (px, z - .06, py - s), (px + s, z - .05, py),
                               (px, z - .06, py + s)], "ivy" if self.rng.random() < .65 else "ivy2", hint=(0, -1, 0))
                x, y = nx, ny

    def pillar(self, x, z, y, h, broken=False, w=.62):
        self.box(x - w / 2 - .12, z - w / 2 - .12, y, x + w / 2 + .12, z + w / 2 + .12, y + .22, "cap")
        self.box(x - w / 2, z - w / 2, y + .22, x + w / 2, z + w / 2, y + h, "timber")
        for k in (.55, h - .35):
            self.box(x - w / 2 - .03, z - w / 2 - .03, y + k, x + w / 2 + .03, z + w / 2 + .03, y + k + .1, "iron")
        if not broken:
            self.box(x - .55, z - w / 2, y + h, x + .55, z + w / 2, y + h + .18, "timber")

    def beam_pile(self, x, z, y, r=1.3):
        for i in range(5):
            a = self.rng.uniform(0, pi)
            p = (x - cos(a) * r, z - sin(a) * r * .6, y + .12 + self.rng.uniform(0, .25))
            q = (x + cos(a) * r, z + sin(a) * r * .6, y + .15 + self.rng.uniform(.1, 1.0))
            self.stick(p, q, .22, "timber")
        self.rubble(x, z, y, r, r * .7, 40, .5, ("roof", "roof", "plaster", "ishi"))

    def brazier(self, x, z, y, col=0xffffb050, lit=True):
        self.props.append(["court_brazier", x, y, z, 1.05, 0.])
        if lit:
            self.fires.append([x, round(y + .55, 3), z, .9])
            self.lights.append([x, round(y + 1.3, 3), z, 5.0, 1.5, col])

    def prop(self, name, x, z, y, s=1.0, yaw=0.):
        self.props.append([name, round(x, 3), round(y, 3), round(z, 3), s, round(yaw, 3)])


# ------------------------------------------------------------------ the ground, walls and floors from m.kind
TOPS = {"court": "paving", "path": "paving", "walk": "walk", "rail": "walk", "wall": "cap", "base": "walk",
        "rock": "rock", "rubble": "cellar", "stair": "cap", "floor": "plank", "dais": "plank", "cellar": "cellar",
        "hole": "cellar"}


def surface(a, indoor=False, floor_y=0.):
    m = a.m
    H = (m.hgt + 1) * .5
    D, W = m.hgt.shape

    def height(x, z):
        if 0 <= x < W and 0 <= z < D and m.kind[z, x] != "void":
            return float(H[z, x])
        return 0.
    for z in range(D):
        for x in range(W):
            k = m.kind[z, x]
            if k == "void":
                continue
            y = height(x, z)
            x0, x1, z0, z1 = x * .5, x * .5 + .5, z * .5, z * .5 + .5
            top = TOPS[k]
            if m.blk[z, x] == gm.TARSTAIN:
                top = "taint"
            if indoor and k == "wall":
                top = "timber"
            a.quad([(x0, z0, y), (x1, z0, y), (x1, z1, y), (x0, z1, y)], top, hint=(0, 0, 1))
            for dx, dz, e0, e1 in ((0, -1, (x0, z0), (x1, z0)), (1, 0, (x1, z0), (x1, z1)),
                                   (0, 1, (x1, z1), (x0, z1)), (-1, 0, (x0, z1), (x0, z0))):
                low = height(x + dx, z + dz)
                if low >= y - .01:
                    continue
                side = "rock" if k == "rock" else "ishi"
                if indoor and k == "wall" and y - floor_y > 1.6:
                    split = max(low, floor_y + 1.0)
                    a.quad([(*e0, split), (*e1, split), (*e1, y), (*e0, y)], "plaster", hint=(dx, dz, 0))
                    if split > low:
                        a.quad([(*e0, low), (*e1, low), (*e1, split), (*e0, split)], "ishi", hint=(dx, dz, 0))
                        ex = .06
                        b0 = (e0[0] + dx * ex, e0[1] + dz * ex)
                        b1 = (e1[0] + dx * ex, e1[1] + dz * ex)
                        a.quad([(*b0, split), (*b1, split), (*b1, split + .12), (*b0, split + .12)], "timber",
                               hint=(dx, dz, 0))
                        a.quad([(*e0, split + .12), (*e1, split + .12), (*b1, split + .12), (*b0, split + .12)],
                               "timber", hint=(0, 0, 1))
                    continue
                if k == "stair" and y - low <= .51:
                    side = "walk"
                a.quad([(*e0, low), (*e1, low), (*e1, y), (*e0, y)], side, hint=(dx, dz, 0))
                if k in ("wall", "walk", "rail", "base", "court") and y - low >= 1.4:
                    # the battered stone foot, and a proud capping course along the lip
                    bat = min(.34, (y - low) * .09) if dz == -1 else 0
                    if bat:
                        a.quad([(e0[0], e0[1] - bat, low), (e1[0], e1[1] - bat, low), (e1[0], e1[1], y - .2),
                                (e0[0], e0[1], y - .2)], "ishi", hint=(0, -1, .2))
                        for e, s in ((e0, -1), (e1, 1)):
                            a.quad([(e[0], e[1], low), (e[0], e[1] - bat, low), (e[0], e[1], y - .2), (e[0], e[1], low)],
                                   "ishi", hint=(s, 0, 0))
                    ox, oz = dx * .08, dz * .08
                    a.solid([(e0[0], e0[1], y - .16), (e1[0], e1[1], y - .16), (e1[0] + ox, e1[1] + oz, y - .16),
                             (e0[0] + ox, e0[1] + oz, y - .16), (e0[0], e0[1], y + .015), (e1[0], e1[1], y + .015),
                             (e1[0] + ox, e1[1] + oz, y + .015), (e0[0] + ox, e0[1] + oz, y + .015)], "cap")
                elif k == "stair" and .4 <= y - low <= .6:
                    ox, oz = dx * .05, dz * .05                       # a dark nosing so every step reads
                    a.quad([(e0[0] + ox, e0[1] + oz, y - .09), (e1[0] + ox, e1[1] + oz, y - .09),
                            (e1[0] + ox, e1[1] + oz, y + .012), (e0[0] + ox, e0[1] + oz, y + .012)], "timber",
                           hint=(dx, dz, 0))


def rail(a, x0, x1, z, y):
    """An open timber railing (never hides anyone)."""
    n = max(1, int(round((x1 - x0) / 1.2)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        a.box(x - .07, z - .07, y, x + .07, z + .07, y + .78, "timber")
        a.box(x - .09, z - .09, y + .78, x + .09, z + .09, y + .86, "gold")
    for h in (.38, .68):
        broken = a.rng.integers(n)
        for i in range(n):
            if i == broken and h < .5:
                continue
            a.stick((x0 + (x1 - x0) * i / n, z, y + h), (x0 + (x1 - x0) * (i + 1) / n, z, y + h), .08, "timber")


def b(v):
    return v * .5                                                  # block -> metres


def Y(h):
    return (h + 1) * .5                                            # surface height of a cell of hgt h


def gate_model(name, width, height=2.3):
    """A heavy barred gate, lying along z (north), origin at the middle of its foot. Deep and capped in red and gold:
    the camera looks along it, so it has to read from above."""
    a = Art(None, 7)
    half = width / 2
    n = int(width / .42)
    for i in range(n + 1):
        z = -half + i * width / n
        a.box(-.16, z - .09, .12, .16, z + .09, height, "timber")
        a.box(-.1, z - .07, 0, .1, z + .07, .14, "iron")
        a.box(-.19, z - .11, height, .19, z + .11, height + .14, "gold")
        a.box(-.05, z - .04, height + .14, .05, z + .04, height + .42, "iron")
    for y in (.35, height * .55, height - .22):
        a.box(-.27, -half, y, .27, half, y + .2, "red")
        for i in range(n + 1):
            z = -half + i * width / n
            a.box(-.31, z - .04, y + .06, -.26, z + .04, y + .14, "gold")
            a.box(.26, z - .04, y + .06, .31, z + .04, y + .14, "gold")
    write(name, a.g)


def write(name, geom):
    used = dict.fromkeys(geom.materials)
    export(name, geom, {k: (k + ".png", ROUGH.get(k[len(P):], .9)) for k in used})


# ------------------------------------------------------------------ the six maps
def art_M461(a, ev):
    surface(a)
    rail(a, b(10), b(38), b(40.5), Y(16))
    rail(a, b(42), b(48), b(40.5), Y(16))
    rail(a, b(66), b(86), b(40.5), Y(16))
    rail(a, b(90), b(100), b(40.5), Y(16))
    # the curtain's back parapet, broken at the breach
    a.dobei(b(8), b(48), b(46.6), Y(16))
    a.dobei(b(64), b(90), b(46.6), Y(16))
    a.rubble(b(50), b(46), Y(12), .9, .5, 24, .6)
    a.rubble(b(56), b(47), Y(9), 1.9, .4, 70, .8)
    a.rubble(b(62), b(44), Y(11), 1.0, 1.6, 60, .75)
    for x, h in ((48.0, 15), (60.4, 14), (63.2, 13)):                       # jagged teeth of the broken wall
        a.box(b(x), b(46), Y(9), b(x + 1), b(47.6), Y(h), "ishi", "cap")
    for x in (53, 57):
        a.stick((b(x), b(48), Y(8)), (b(x + 3), b(42), Y(10.4)), .26, "timber")
    a.rubble(b(55.5), b(36.3), Y(8), 1.9, .35, 20, .3)
    # west curtain, its gate, and the south parapet (low, we look over it)
    for z0, z1 in ((14, 21), (29, 40)):
        a.dobei(b(z0), b(z1), b(8), Y(11 if z0 < 20 else 17), axis="z", h=.7 if z0 < 20 else 1.0)
    a.dobei(b(10), b(122), b(11.4), Y(10), h=.42, gaps=((b(40), b(46)), (b(90), b(93))))
    a.prop("scorp2_m_hiruma_gate_ruin", b(7.6), b(25), Y(8), 1.06, pi / 2)
    # towers on the west wall and behind the walk
    a.yagura(b(3), b(30), b(9.6), b(38), Y(17), 2, 1.5, holes=(("s", .55, .9),))
    a.yagura(b(9), b(48), b(21), b(55), Y(16) - .2, 2, 1.7)
    a.box(b(9), b(46), Y(3), b(21), b(55), Y(16) - .2, "ishi")
    a.box(b(10.6), b(47.2), Y(16), b(13.2), b(48.2), Y(19.6), "dark")             # its fallen-in door
    a.stick((b(10), b(46.9), Y(16)), (b(14), b(47.4), Y(19)), .2, "timber")
    a.box(b(92), b(46), Y(3), b(101), b(54), Y(16) - .2, "ishi")                  # the east tower (to M184)
    a.yagura(b(92), b(46.6), b(101), b(54), Y(16) - .2, 2, 1.7)
    a.box(b(97), b(46.3), Y(16), b(100), b(46.8), Y(20.4), "dark")
    a.front(b(96.6), b(100.4), b(46.5), Y(16), Y(20.6), windows=False, step=2.0)
    # the north face of the court: stair shadow, banners, ivy, buttresses
    for x in (13.5, 44.5):
        a.banner(b(x), b(40) - .34, Y(16) - .25, 1.0, 2.9)
    a.banner(b(84), b(40) - .34, Y(16) - .25, 1.0, 2.7)
    for x0, x1 in ((17, 21), (46, 48), (94, 100)):
        a.ivy(b(x0), b(x1), b(40) - .36, Y(8), Y(15.5), 170)
    a.ivy(b(70), b(81), b(36) - .2, Y(8), Y(11), 110)
    a.ivy(b(100), b(112), b(11.4) - .2, Y(2), Y(9), 100)
    # the keep: gatehouse over its door, the great tower behind and above
    a.prop("scorp2_crane_gatehouse", b(104), b(39.2), Y(14), 1.0, pi)
    a.box(b(90), b(46), Y(8), b(122), b(56), Y(18), "ishi", "walk")
    a.yagura(b(93), b(47), b(119), b(55), Y(18), 3, 1.75, holes=(("s", .12, .3),))
    a.dobei(b(90), b(95), b(36.6), Y(18))
    a.dobei(b(113), b(122), b(36.6), Y(18))
    a.banner(b(93), b(36) - .34, Y(18) - .2, 1.0, 1.9)
    a.banner(b(116), b(36) - .34, Y(18) - .2, 1.0, 1.9)
    a.dobei(b(14), b(36), b(122.6), Y(17), axis="z")
    # the retaining wall of the terrace and the great stair's newels
    for z0, z1 in ((14, 21), (30, 36)):
        a.dobei(b(z0), b(z1), b(82.8), Y(17), axis="z", h=.45)
    for x, h in ((70, 9), (81.4, 14)):
        for z in (21.4, 30.6):
            base = Y(8) if x < 75 else Y(14)
            a.pillar(b(x), b(z), base - .02, 1.5 if x < 75 else 1.9, broken=True, w=.34)
    for z in (21.4, 30.6):
        a.pillar(b(83), b(z), Y(14), 4.3, w=.55)
    a.stick((b(83), b(21), Y(14) + 4.55), (b(83), b(31), Y(14) + 4.55), .24, "timber")
    # the windlass
    wx, wz = b(86), b(19)
    for dz in (-.45, .45):
        a.box(wx - .12, wz + dz - .1, Y(14), wx + .12, wz + dz + .1, Y(14) + 1.0, "timber")
    a.stick((wx, wz - .6, Y(14) + .75), (wx, wz + .6, Y(14) + .75), .3, "timber")
    a.stick((wx, wz - .66, Y(14) + .35), (wx, wz - .66, Y(14) + 1.15), .09, "iron")
    a.stick((wx - .4, wz - .66, Y(14) + .75), (wx + .4, wz - .66, Y(14) + .75), .09, "iron")
    # the hole in the court: broken joists over the dark
    for x, z, ex, ez in ((28, 17, 31, 18.2), (34, 19.6, 30.6, 20.4), (29, 21, 29.6, 18)):
        a.stick((b(x), b(z), Y(8) - .06), (b(ex), b(ez), Y(5)), .2, "timber")
    a.rubble(b(31), b(18.5), Y(2), 1.2, 1.0, 40, .5)
    a.rubble(b(31), b(21.6), Y(8), 1.5, .25, 14, .25)
    # fallen masonry in the courts (on the closed cells), dead trees, the old carts and standards
    for x, z, rx, rz in ((18.5, 28.5, .7, .7), (57, 23.5, 1.0, .7), (94.5, 29, .7, .5)):
        a.rubble(b(x), b(z), Y(8 if x < 70 else 14), rx, rz, 30, .7)
    a.prop("scorp2_m_ojatara_collapsed_timber", b(18.5), b(28.5), Y(8) + .2, 1.3, .7)
    a.prop("smooth_shadowlands_cart", b(57), b(23.5), Y(8), 1.1, -.5)
    a.prop("shadowlands_broken_wall", b(62), b(12.2), Y(10) - .5, .7, 0.)
    for x, z, h, s, yaw in ((12.5, 15.5, 8, 1.5, .5), (68, 14.6, 8, 1.2, 2.1), (119, 33, 14, 1.4, -.6),
                            (3, 44, 6, 2.0, 1.0), (30, 52, 3, 2.2, 0.), (78, 53, 3, 2.6, 2.6), (52, 5, 2, 1.8, .9)):
        a.prop("scorp2_m_shadowlands_dead_cedar", b(x), b(z), Y(h), s, yaw)
    for x, z, h in ((47, 16, 8), (50, 17.4, 8), (13, 33.4, 8), (100, 15.4, 14), (57, 52, 3), (108, 5, 2)):
        a.prop("scorp2_m_shadowlands_thorns", b(x), b(z), Y(h) - .15, 1.0 if h > 3 else 1.7, x * .7)
        a.lights.append([b(x), Y(h) + .7, b(z), 3.0, 1.1, 0xffc050ff])
    a.prop("scorp2_m_hiruma_fallen_standard", b(20), b(15.6), Y(8), 1.0, -.4)
    a.prop("scorp2_m_hiruma_fallen_standard", b(92), b(16), Y(14), 1.1, .35)
    a.prop("shinomen_watch_drum", b(17), b(44.6), Y(16), 1.1, pi)
    a.prop("watchtower_signal", b(91), b(45.2), Y(16), 1.2, pi)
    a.prop("cakon_staved_barrel", b(43), b(35), Y(8), 1.0)
    a.prop("cakon_staved_barrel", b(44.6), b(38.6), Y(8), 1.0, 1.)
    for x in (98.6, 109.4):
        a.brazier(b(x), b(34), Y(14), lit=False)
    # outside: rocks on the slope below and behind
    for x in range(2, 124, 9):
        a.rubble(b(x), b(6 + x % 3), Y(2), 1.6, .9, 14, 1.3, ("rock",))
        a.rubble(b(x + 4), b(58), Y(3), 1.8, 1.0, 10, 1.6, ("rock",))
    for e in ev.ev.values():
        if e["name"] == "*gate-G1298":
            n = int(e["name_id"])
            a.gates.append({"model": P + "gate_wide", "x": b(82.8), "y": Y(14), "z": b(26), "axis": "z",
                            "blockX": 82, "blockZ": 22, "width": 8, "lift": 2.6, "event": n})


def interior_shell(a, x0, x1, z0, z1, floor, top, posts=8, window_every=2, banners=(), breach=None):
    """Timber posts, a head beam and lattice windows on the back wall of a cut-away room; z1 is its inner face."""
    z, y, t = b(z1), Y(floor), Y(top)
    xs = np.arange(b(x0), b(x1) + .1, b(posts))
    for i, x in enumerate(xs):
        if breach and breach[0] - .2 <= x <= breach[1] + .2:
            continue
        a.box(x - .15, z - .18, y, x + .15, z + .02, t, "timber")
    for i in range(len(xs) - 1):
        cx = (xs[i] + xs[i + 1]) / 2
        if breach and breach[0] - 1 <= cx <= breach[1] + 1:
            continue
        if i % window_every == 0:
            a.box(cx - .8, z - .05, y + 2.2, cx + .8, z + .02, y + 3.3, "sky")
            for k in range(-3, 4):
                a.box(cx + k * .23 - .04, z - .09, y + 2.2, cx + k * .23 + .04, z - .04, y + 3.3, "timber")
            a.box(cx - .92, z - .12, y + 2.08, cx + .92, z, y + 2.2, "cap")
            a.box(cx - .92, z - .12, y + 3.3, cx + .92, z, y + 3.44, "timber")
    for yy in (y + 1.55, t - .3):
        for x in np.arange(b(x0), b(x1), .5):
            if breach and breach[0] <= x + .25 <= breach[1]:
                continue
            a.box(x, z - .12, yy, x + .5, z + .02, yy + .2, "timber")
    for x in banners:
        a.banner(b(x), z - .16, t - .35, 1.0, 2.6)
    if breach:                                                            # a great hole in the back wall: the sky
        m0, m1 = breach
        for x in np.arange(m0, m1, .5):
            u = (x - m0) / max(.5, m1 - m0)
            drop = sin(pi * u) * 2.5 + a.rng.uniform(.1, .5)
            a.box(x, z - .03, t - drop, x + .5, z + .01, t, "sky")
            a.box(x, z - .14, t - drop - .24, x + .5, z, t - drop, "ishi")
            a.rubble(x + .25, z - .5, y, .3, .35, 4, .5)
        a.stick((m0 - .2, z - .3, t - 1.0), (m1 - .6, z - .8, y + .2), .26, "timber")
    a.ivy(b(x0) + .3, b(x0) + 2.0, z - .02, y, t - .3, 120)
    a.ivy(b(x1) - 2.2, b(x1) - .3, z - .02, y + .4, t, 90)


def doorway(a, x, z, y, w=2.0, h=2.6, curtain=True):
    """A framed dark doorway on a south face."""
    a.box(x - w / 2, z - .06, y, x + w / 2, z + .02, y + h, "dark")
    for s in (-1, 1):
        a.box(x + s * w / 2 - .16, z - .2, y, x + s * w / 2 + .16, z, y + h + .1, "timber")
    a.box(x - w / 2 - .34, z - .24, y + h, x + w / 2 + .34, z, y + h + .34, "timber")
    a.roof(x - w / 2 - .1, z - .3, x + w / 2 + .1, z - .05, y + h + .36, rise=.28, eave=.25)
    for s in (-.3, .3):
        a.box(x + s - .06, z - .27, y + h + .11, x + s + .06, z - .23, y + h + .23, "gold")


def sunlight(a, x, z, y, col=0xffd8f0ff, r=7.0, p=1.3):
    a.lights.append([x, y + 3.0, z, r, p, col])


def art_M462(a, ev):
    surface(a, indoor=True, floor_y=Y(8))
    interior_shell(a, 6, 90, 6, 36, 8, 18, posts=9, banners=(20, 62))
    a.box(b(45), b(5.2), Y(8), b(45.6), b(8), Y(8) + 1.2, "timber")
    a.box(b(50.4), b(5.2), Y(8), b(51), b(8), Y(8) + 1.2, "timber")
    for x, z in ((26, 15), (37, 15), (63, 15), (26, 26), (37, 26), (63, 26)):
        a.pillar(b(x + 1), b(z + 1), Y(8), 3.6 if z > 20 else 2.0, broken=z < 20)
    a.stick((b(27), b(16), Y(8) + 2.0), (b(34), b(13), Y(8) + .2), .28, "timber")
    # the ancestors' dais
    a.prop("hiruma_ancestor_altar", b(48), b(35), Y(9), 1.25)
    a.prop("scorp2_m_hiruma_ancestor_tablets", b(48), b(34.8), Y(9) + .29, 1.12, pi)
    for x in (43, 53.6):
        a.prop("hoshi_andon", b(x), b(33.6), Y(9), 1.4)
        a.lights.append([b(x), Y(9) + 1.1, b(33), 4.0, 1.3, 0xffffa850])
    for x in (41, 55):
        a.pillar(b(x), b(31), Y(9), 3.0, w=.36)
    # the stair up, its rail, and the stairwell down
    rail(a, b(68), b(90), b(30.5), Y(8))
    rail(a, b(8), b(24), b(27.5), Y(8))
    doorway(a, b(87.5), b(36), Y(16), 1.9, 2.0)
    doorway(a, b(10.5), b(36), Y(5), 1.6, 2.1)
    # the roof has come in: a heap, and the daylight with it
    a.beam_pile(b(60), b(21.5), Y(8), 1.5)
    sunlight(a, b(60), b(19), Y(8), r=8.0, p=1.6)
    for x, z in ((20, 12), (74, 24), (34, 33), (81, 14)):
        a.rubble(b(x), b(z), Y(8), .8, .6, 12, .22, ("roof", "plaster"))
    # waystone
    wx, wz = b(74.5), b(21.4)
    a.box(wx - .75, wz - .45, Y(8), wx + .75, wz + .45, Y(8) + .2, "cap")
    a.solid([(wx - .52, wz - .26, Y(8) + .2), (wx + .52, wz - .26, Y(8) + .2), (wx + .52, wz + .26, Y(8) + .2),
             (wx - .52, wz + .26, Y(8) + .2), (wx - .36, wz - .18, Y(8) + 2.0), (wx + .36, wz - .18, Y(8) + 2.0),
             (wx + .36, wz + .18, Y(8) + 2.0), (wx - .36, wz + .18, Y(8) + 2.0)], "ishi", "cap")
    a.box(wx - .52, wz - .3, Y(8) + 2.0, wx + .52, wz + .3, Y(8) + 2.18, "cap")
    a.box(wx - .2, wz - .29, Y(8) + 1.0, wx + .2, wz - .2, Y(8) + 1.34, "red")
    for s in (-1, 1):
        for k in range(3):
            a.stick((wx + s * .18, wz - .26, Y(8) + 1.05 + k * .1), (wx + s * .34, wz - .24, Y(8) + .98 + k * .12), .05, "red")
    a.lights.append([wx, Y(8) + 1.6, wz - .7, 3.5, 1.4, 0xff60ffb0])
    for x, z, s, yaw in ((9, 24, 1.0, pi / 2), (86.5, 24, 1.0, -pi / 2)):
        a.prop("hoshi_storehouse_rack", b(x), b(z), Y(8), s, yaw)
    a.prop("kaiu_garrison_armor_tree", b(15), b(34), Y(8), 1.15, pi)
    a.prop("kaiu_garrison_armor_tree", b(31), b(34), Y(8), 1.15, pi)
    a.prop("cakon_staved_barrel", b(84), b(27), Y(8), 1.1)
    for x, z in ((17, 12), (73, 15)):
        a.prop("scorp2_m_shadowlands_thorns", b(x), b(z), Y(8) - .2, .8, x)
        a.lights.append([b(x), Y(8) + .8, b(z), 3.5, 1.2, 0xffc050ff])
    a.brazier(b(32), b(31.5), Y(8))
    a.brazier(b(61), b(31.5), Y(8))


def art_M463(a, ev):
    surface(a, indoor=True, floor_y=Y(8))
    interior_shell(a, 6, 74, 6, 36, 8, 20, posts=8, window_every=2, banners=(24, 56), breach=(b(62), b(72)))
    for x, z in ((18, 15), (60, 15), (18, 26), (60, 26)):
        a.pillar(b(x + 1), b(z + 1), Y(8), 4.8 if z > 20 else 2.4, broken=z < 20, w=.8)
    # a tatami aisle up to the dais, and the lord's screen and throne
    for z in range(9, 27, 4):
        for x in (36, 40):
            a.box(b(x) + .02, b(z) + .02, Y(8), b(x + 4) - .02, b(z + 4) - .02, Y(8) + .025, "tatami")
    a.box(b(34), b(35.4), Y(10), b(46), b(35.8), Y(10) + 3.0, "gold")
    a.box(b(34), b(35.3), Y(10) + 3.0, b(46), b(35.8), Y(10) + 3.25, "timber")
    for x in (34, 37, 40, 43, 46):
        a.box(b(x) - .06, b(35.2), Y(10), b(x) + .06, b(35.5), Y(10) + 3.0, "timber")
    a.banner(b(40), b(35.2), Y(10) + 2.9, 1.5, 2.3)
    a.box(b(37.8), b(32.6), Y(10), b(42.2), b(34.6), Y(10) + .42, "red", "gold")
    a.box(b(38), b(34.2), Y(10) + .42, b(42), b(34.7), Y(10) + 1.5, "red")
    for x in (37.6, 42.4):
        a.box(b(x) - .1, b(32.6), Y(10) + .42, b(x) + .1, b(34.4), Y(10) + .72, "gold")
    for x in (33, 47):
        a.brazier(b(x), b(31), Y(10), 0xffa860ff)
    for x in (30, 50):
        a.brazier(b(x), b(20), Y(8))
    a.beam_pile(b(11), b(29), Y(8), 1.3)
    a.beam_pile(b(67), b(13), Y(8), 1.3)
    sunlight(a, b(64), b(28), Y(8), r=9.0, p=1.8)
    sunlight(a, b(14), b(18), Y(8), r=7.0, p=1.3)
    for x, z in ((8, 12), (26, 33), (54, 33), (71, 22)):
        a.prop("scorp2_m_shadowlands_thorns", b(x), b(z), Y(8) - .2, .85, x)
        a.lights.append([b(x), Y(8) + .8, b(z), 3.5, 1.2, 0xffc050ff])
    a.prop("shadowlands_oni_bones", b(58), b(32), Y(8), 1.2, .5)
    a.prop("scorp2_m_hiruma_fallen_standard", b(27), b(25), Y(9) - .5, 1.0, -.46)
    for x in (12, 52):
        a.prop("kaiu_garrison_armor_tree", b(x + 8), b(34.6), Y(8), 1.2, pi)
    a.box(b(36), b(5.4), Y(8), b(36.8), b(8), Y(8) + 1.1, "timber")
    a.box(b(43.2), b(5.4), Y(8), b(44), b(8), Y(8) + 1.1, "timber")


def art_M184(a, ev):
    surface(a)
    # walls behind and rails in front of every walk
    rail(a, b(6), b(24), b(18.6), Y(12))
    rail(a, b(40), b(55), b(19.4), Y(12))
    rail(a, b(72), b(93), b(18.6), Y(12))
    a.dobei(b(6), b(24), b(26.8), Y(14))
    a.dobei(b(40), b(47), b(25.6), Y(13))
    a.dobei(b(51), b(56), b(25.6), Y(13))
    a.rubble(b(49), b(26), Y(13), .9, .6, 22, .5)
    a.dobei(b(24), b(40), b(8.6), Y(9), h=.3, gaps=((b(29), b(31)),))
    a.dobei(b(40), b(72), b(8.6), Y(9), h=.3, gaps=((b(60), b(63)),))
    # the two towers, open to the south so the floor shows; their upper storeys stand behind
    for x0, x1 in ((24, 40), (56, 72)):
        a.box(b(x0), b(36), Y(12), b(x1), b(40), Y(22), "plaster")
        a.front(b(x0), b(x1), b(36), Y(12), Y(22), windows=True, step=2.4)
        for x in (x0 + .5, x1 - .5):
            a.pillar(b(x), b(28.4), Y(12), 3.3, w=.4)
            a.pillar(b(x), b(17.6), Y(12), 1.1, broken=True, w=.34)
        a.box(b(x0), b(28), Y(12) + 3.3, b(x1), b(28.8), Y(12) + 3.62, "timber")
        a.box(b(x0), b(34), Y(22), b(x1), b(40), Y(22) + .3, "timber")
        a.roof(b(x0), b(32), b(x1), b(40), Y(22) + .3, rise=1.8, eave=.7, holes=(("s", .6, .85),) if x0 > 40 else ())
    a.banner(b(28), b(36) - .2, Y(22) - .3, 1.0, 2.6)
    a.banner(b(68), b(36) - .2, Y(22) - .3, 1.0, 2.6)
    # the winch, the gate posts
    for z in (19.4, 25.6):
        a.pillar(b(54.8), b(z), Y(12), 4.2, w=.42)
    a.stick((b(54.8), b(19), Y(12) + 4.45), (b(54.8), b(26), Y(12) + 4.45), .22, "timber")
    wx, wz = b(60), b(21)
    for dz in (-.4, .4):
        a.box(wx - .1, wz + dz - .08, Y(12), wx + .1, wz + dz + .08, Y(12) + .9, "timber")
    a.stick((wx, wz - .52, Y(12) + .68), (wx, wz + .52, Y(12) + .68), .26, "timber")
    a.stick((wx - .36, wz - .57, Y(12) + .68), (wx + .36, wz - .57, Y(12) + .68), .08, "iron")
    # the lower gallery, the platform, the covered bridge
    a.rubble(b(47.5), b(11), Y(8), .9, .5, 20, .45)
    a.ivy(b(41), b(55), b(17) - .2, Y(8), Y(12), 220)
    a.stick((b(40), b(11), Y(8) + .2), (b(47), b(15), Y(8) + .15), .2, "timber")
    a.banner(b(44), b(17) - .25, Y(12) - .1, .8, 1.6)
    a.banner(b(52), b(17) - .25, Y(12) - .1, .8, 1.6)
    a.dobei(b(84), b(93), b(35.8), Y(18), h=.9)
    a.dobei(b(29), b(36), b(92.6), Y(18), axis="z", h=.9)
    rail(a, b(84), b(93), b(28.6), Y(18))
    a.prop("watchtower_signal", b(91), b(34), Y(18), 1.3, pi)
    a.prop("shinomen_watch_drum", b(85), b(34.4), Y(18), 1.0, pi)
    for x in (75, 81, 87, 92.6):
        for z in (19, 25.4):
            a.box(b(x) - .1, b(z) - .1, Y(12), b(x) + .1, b(z) + .1, Y(12) + (2.5 if z > 20 else 1.0), "timber")
    a.roof(b(73), b(24), b(93), b(27), Y(12) + 2.5, rise=.7, eave=.35, holes=(("s", .3, .55),))
    doorway(a, b(90.5), b(26.6), Y(12), 1.6, 2.1)
    a.prop("hoshi_storehouse_rack", b(27), b(34.4), Y(12), .9, pi)
    a.prop("cakon_staved_barrel", b(37), b(27), Y(12), 1.0)
    a.prop("scorp2_m_ojatara_field_sacks", b(58), b(34), Y(12), 1.0, pi)
    a.prop("cakon_staved_barrel", b(70), b(34), Y(12), 1.0)
    a.prop("castle_lacquer_supply_chest", b(69), b(27), Y(12), 1.0, pi)
    for x in (30, 65):
        a.brazier(b(x), b(27.2), Y(12), lit=False)
    # the hill and the courts below
    for x in range(2, 100, 8):
        a.rubble(b(x), b(3 + x % 3), Y(0), 1.6, .8, 14, 1.4, ("rock",))
        a.rubble(b(x + 4), b(44), Y(3), 1.8, .8, 10, 1.6, ("rock",))
    for x, z in ((8, 9), (44, 3), (80, 8), (14, 45), (48, 45), (86, 44)):
        a.prop("scorp2_m_shadowlands_dead_cedar", b(x), b(z), Y(0 if z < 20 else 3), 2.0, x * .3)
    for e in ev.ev.values():
        if e["name"] == "*gate-G1299":
            a.gates.append({"model": P + "gate_narrow", "x": b(54.8), "y": Y(12), "z": b(22.5), "axis": "z",
                            "blockX": 54, "blockZ": 20, "width": 5, "lift": 2.6, "event": int(e["name_id"])})


def art_M185(a, ev):
    surface(a, indoor=True, floor_y=Y(8))
    interior_shell(a, 6, 86, 6, 36, 8, 18, posts=8, banners=(16, 68), breach=(b(22), b(34)))
    doorway(a, b(48), b(36) - .05, Y(9), 2.6, 3.0)
    for x, z in ((18, 14), (64, 14), (18, 26), (64, 26)):
        a.pillar(b(x + 1), b(z + 1), Y(8), 3.8 if z > 20 else 1.8, broken=z < 20)
    # the war table and its painted map
    a.box(b(48.4), b(19.4), Y(8), b(49.6), b(20.4), Y(8) + .5, "timber")
    a.box(b(56.4), b(19.4), Y(8), b(57.6), b(20.4), Y(8) + .5, "timber")
    a.box(b(48.4), b(22.4), Y(8), b(49.6), b(23.4), Y(8) + .5, "timber")
    a.box(b(56.4), b(22.4), Y(8), b(57.6), b(23.4), Y(8) + .5, "timber")
    a.box(b(48), b(19), Y(8) + .5, b(58), b(24), Y(8) + .72, "timber")
    a.box(b(48.6), b(19.6), Y(8) + .72, b(57.4), b(23.4), Y(8) + .74, "straw")
    a.box(b(49), b(21.6), Y(8) + .74, b(57), b(22.3), Y(8) + .755, "ishi")
    for x, z, mat in ((50, 20.6, "red"), (52.4, 22.8, "red"), (54, 20.4, "iron"), (56, 22.8, "red"), (51, 22.9, "iron")):
        a.box(b(x) - .09, b(z) - .09, Y(8) + .74, b(x) + .09, b(z) + .09, Y(8) + .98, mat)
    for x in (46.4, 59.6):
        a.prop("hoshi_andon", b(x), b(21), Y(8), 1.5)
        a.lights.append([b(x), Y(8) + 1.2, b(20.4), 4.5, 1.4, 0xffffa850])
    # the broken floor: splintered boards over the drop to the ground floor
    for x in np.arange(22.5, 35.5, 1.6):
        a.stick((b(x), b(25.8), Y(8) - .05), (b(x + a.rng.uniform(-.5, .5)), b(25.8 - a.rng.uniform(1, 3)), Y(8) - .1),
                .18, "plank")
        a.stick((b(x), b(15.2), Y(8) - .05), (b(x + a.rng.uniform(-.5, .5)), b(15.2 + a.rng.uniform(1, 2.6)), Y(8) - .1),
                .18, "plank")
    a.stick((b(23), b(19), Y(8) - .2), (b(35), b(20), Y(8) - .35), .3, "timber")
    a.beam_pile(b(29), b(20), Y(1), 1.6)
    sunlight(a, b(28), b(28), Y(8), r=9.0, p=1.8)
    sunlight(a, b(29), b(20), Y(2), col=0xffa8e8ff, r=6.0, p=1.4)
    rail(a, b(70), b(86), b(28.5), Y(8))
    a.box(b(3.6), b(18), Y(8), b(4.05), b(26), Y(8) + 2.6, "dark")
    for z in (17.6, 26.4):
        a.pillar(b(5.4), b(z), Y(8), 2.6, w=.4)
    for x in (8.5, 12, 15.5):
        a.prop("hoshi_storehouse_rack", b(x), b(10) - .1, Y(8), .85)
    a.prop("kaiu_garrison_armor_tree", b(10), b(34), Y(8), 1.15, pi)
    a.prop("castle_scroll_stack", b(62), b(33.6), Y(8), 1.6, pi)
    a.prop("castle_lacquer_supply_chest", b(61), b(34.4), Y(8), 1.1, pi)
    a.prop("scorp2_m_hiruma_fallen_standard", b(39), b(30), Y(8), 1.0, .5)
    for x, z in ((8, 30), (78, 12)):
        a.prop("scorp2_m_shadowlands_thorns", b(x), b(z), Y(8) - .2, .8, x)
        a.lights.append([b(x), Y(8) + .8, b(z), 3.5, 1.2, 0xffc050ff])
    a.brazier(b(40), b(33.4), Y(9))
    a.brazier(b(56), b(33.4), Y(9))


def art_M186(a, ev):
    surface(a, indoor=True, floor_y=Y(4))
    for x in range(6, 83, 12):                                             # vault ribs on the back wall
        xx = b(x)
        a.box(xx - .25, b(33.4), Y(4), xx + .25, b(34.05), Y(14), "ishi")
        if x + 12 <= 82:
            for k in range(8):
                u0, u1 = k / 8, (k + 1) / 8
                h = lambda u: Y(4) + 2.6 + sin(pi * u) * 1.2
                a.stick((xx + u0 * 6, b(33.8), h(u0)), (xx + u1 * 6, b(33.8), h(u1)), .34, "cap")
    # the well
    cx, cz = b(45), b(21)
    for k in range(12):
        t0, t1 = k / 12 * 2 * pi, (k + 1) / 12 * 2 * pi
        p = [(cx + cos(t) * r, cz + sin(t) * r) for t, r in ((t0, .75), (t1, .75), (t1, 1.05), (t0, 1.05))]
        a.solid([(*q, Y(4)) for q in p] + [(*q, Y(4) + .75) for q in p], "ishi", "cap")
        a.quad([(cx, cz, Y(4) + .25), (*p[0], Y(4) + .25), (*p[1], Y(4) + .25), (cx, cz, Y(4) + .25)], "sky",
               hint=(0, 0, 1))
    for s in (-1, 1):
        a.box(cx + s * 1.0 - .08, cz - .08, Y(4), cx + s * 1.0 + .08, cz + .08, Y(4) + 2.0, "timber")
    a.roof(cx - 1.1, cz - .6, cx + 1.1, cz + .6, Y(4) + 2.0, rise=.6, eave=.3)
    # stores
    for x in (29, 31.5):
        for z in (26, 29, 31.8):
            a.prop("hoshi_storage_jar" if z > 30 else "scorp2_m_ojatara_field_sacks", b(x), b(z), Y(4), 1.25, x + z)
    for x in (35, 37.6):
        a.prop("cakon_staved_barrel", b(x), b(31.5), Y(4), 1.3, x)
        a.prop("cakon_staved_barrel", b(x + .4), b(33), Y(4), 1.3, x)
    for x in (26, 50, 55):
        a.prop("hoshi_storehouse_rack", b(x), b(32.8), Y(4), 1.0, pi)
    a.prop("kaiu_garrison_armor_tree", b(16), b(14), Y(4), 1.2, pi)
    a.prop("kaiu_garrison_armor_tree", b(21), b(14), Y(4), 1.2, pi)
    for x in (10, 30, 48):
        a.prop("hoshi_storehouse_rack", b(x), b(9.6), Y(4), 1.0)
    a.prop("castle_lacquer_supply_chest", b(38), b(10), Y(4), 1.1)
    a.prop("hoshi_storehouse_chest", b(21), b(10), Y(4), 1.1)
    # under the broken court: the fallen floor, open sky above
    a.rubble(b(60), b(17.5), Y(5), 2.4, 1.8, 50, .34)
    a.rubble(b(66), b(20), Y(4), .8, 1.6, 30, .7)
    a.stick((b(57), b(33), Y(14)), (b(63), b(20), Y(5) + .3), .3, "timber")
    a.stick((b(65), b(32), Y(12)), (b(59), b(23), Y(4) + .2), .26, "timber")
    sunlight(a, b(60), b(17), Y(5), r=7.0, p=2.0, col=0xffc0e0ff)
    a.rubble(b(75.5), b(27.5), Y(4), 2.8, 2.6, 90, 1.1)
    a.beam_pile(b(75), b(26), Y(4) + .5, 2.0)
    for x, z in ((68, 30), (72, 20), (78, 16), (66, 27)):
        a.prop("scorp2_m_shadowlands_thorns", b(x), b(z), Y(4) - .15, 1.0, x)
        a.lights.append([b(x), Y(4) + .9, b(z), 4.0, 1.4, 0xffc050ff])
    rail(a, b(8), b(24), b(26.5), Y(4))
    doorway(a, b(10.5), b(34), Y(8), 1.6, 2.0)
    for x, z in ((8, 16), (40, 33), (66, 8.6), (27, 8.6)):
        a.brazier(b(x), b(z), Y(4))


ART = {"M461": art_M461, "M462": art_M462, "M463": art_M463, "M184": art_M184, "M185": art_M185, "M186": art_M186}


# ------------------------------------------------------------------ worlds, rows, map.json
def made():
    out = {}
    for mid in MAPS:
        m, ev = gm.make(mid)
        for k, e in ev.ev.items():
            e["name_id"] = k.strip("#")
        out[mid] = (m, ev)
    return out


def build_worlds(worlds):
    jobs = [worlds[mid][0].write() for mid in MAPS]
    for row in jobs:
        row["out"] = "tmp/rt_mapgen/%s.bw" % row["id"]
    job = TOOL / "tmp/rt_mapgen/job.json"
    log = WORK / "mapgen.log"
    engine_lock.wait_free()
    job.write_text(json.dumps({"maps": jobs}), encoding="utf8")
    try:
        proc = engine_lock.launch([str(TOOL / "rpgcobo.exe"), "-testplay", "-map", "M001", "[25,2,10,0]"],
                                  cwd=str(TOOL), log=str(log))
        t0 = time.time()
        while proc.poll() is None and time.time() - t0 < 150 and "RTMAPGEN done" not in log.read_text(errors="replace"):
            time.sleep(.3)
        engine_lock.stop(proc)
    finally:
        job.unlink(missing_ok=True)
    txt = log.read_text(errors="replace")
    assert "RTMAPGEN done" in txt and "RTMAPGEN error" not in txt, txt[-2000:]
    for mid in MAPS:
        shutil.copyfile(TOOL / "tmp/rt_mapgen" / (mid + ".bw"), LIVE / "data/mapdata" / (mid + ".bw"))


def packed_names():
    a = json.loads((LIVE / "rtpacks/active.json").read_text(encoding="utf-8"))
    return {k for k in a["entries"] if k.startswith("resource/native_environment/")}


def build_art(worlds):
    textures()
    rows = {}
    gate_model(P + "gate_wide", 3.95)
    gate_model(P + "gate_narrow", 2.45)
    files = [P + "gate_wide", P + "gate_narrow"]
    for n, mid in enumerate(MAPS):
        m, ev = worlds[mid]
        a = Art(m, 1000 + n)
        ART[mid](a, ev)
        name = "%s_%sground" % (mid.lower(), P)
        write(name, a.g)
        files.append(name)
        row = {"terrain": name, "placements": a.props, "hideStockScenery": True,
               "poolLights": [[round(float(v), 3) for v in p[:5]] + [p[5]] for p in a.lights],
               "watchfires": a.fires}
        if a.gates:
            row["portcullises"] = a.gates
        rows[mid] = row
        print(mid, name, len(a.g.faces), "quads", len(a.props), "props", len(a.lights), "lights")
    packed = packed_names()
    textures_used = set()
    for name in files:
        for ext in (".pm", ".mdl"):
            assert "resource/native_environment/%s%s" % (name, ext) not in packed, name
            shutil.copyfile(STAGE / (name + ext), ENV / (name + ext))
        textures_used.update(re.findall(r'"(tex/[^"]+)"', (STAGE / (name + ".pm")).read_text(encoding="utf-8")))
    (ENV / "tex").mkdir(exist_ok=True)
    for t in sorted(textures_used):
        assert "resource/native_environment/" + t not in packed and Path(t).name.startswith(P), t
        shutil.copyfile(STAGE / t, ENV / t)
    have = {k.split("/")[-1][:-3] for k in packed if k.endswith(".pm")} | {p.stem for p in ENV.glob("*.pm")}
    missing = {p[0] for r in rows.values() for p in r["placements"]} - have
    assert not missing, missing
    patch_index(rows)


def patch_index(rows):
    path = ENV / "index.json"
    raw = path.read_bytes()
    index = json.loads(raw)

    def dump(o):
        fmt = {"separators": (",", ":")} if b'\n  "' not in raw else {"indent": 2}
        out = json.dumps(o, ensure_ascii=b"\\u" in raw, **fmt).encode("utf-8")
        if b"\r\n" in raw:
            out = out.replace(b"\n", b"\r\n")
        return out + (b"\n" if raw.endswith(b"\n") else b"")
    if dump(index) != raw:
        print("   (index.json: rewriting changes spacing)")
    index.update(rows)
    path.write_bytes(dump(index))


def patch_map(worlds):
    path = LIVE / "data/map.json"
    raw = path.read_bytes()
    mj = json.loads(raw)

    def dump(o):
        out = json.dumps(o, indent=2, ensure_ascii=b"\\u" in raw).encode("utf-8")
        if b"\r\n" in raw:
            out = out.replace(b"\n", b"\r\n")
        return out + (b"\n" if raw.endswith(b"\n") else b"")
    assert dump(mj) == raw, "map.json format differs"
    names = {"M184": "Shiro Hiruma - the wall towers", "M185": "Shiro Hiruma - the war room",
             "M186": "Shiro Hiruma - the undercroft"}
    for mid in MAPS:
        m, ev = worlds[mid]
        new = {}
        for k, e in ev.ev.items():
            e = dict(e)
            e.pop("name_id", None)
            new[k] = e
        if mid not in mj:
            row = json.loads(json.dumps(mj["M463" if mid != "M184" else "M461"]))
            row.update({"name": names[mid], "event": {}, "encount": [], "encntrate": 0.0})
            row.pop("rt_taint", None)
            mj[mid] = row
        row = mj[mid]
        row["size"] = [m.w, 64, m.d]
        row["rsetid"] = "rt_hd2d_field"
        row["camwork"] = dict(row.get("camwork") or {}, viewport=15.0 if mid in ("M461", "M184") else 13.0)
        if mid in ("M462", "M463", "M185", "M186"):
            row["weather"] = {"type": None}
        if mid == "M186":
            row["rt_taint"] = {"blocks": [int(gm.TARSTAIN)], "pct": 6}
        old = row["event"]
        if mid in names:                                   # a new map: all of its events are ours
            row["event"] = new
            continue
        kept = {}
        for k, e in new.items():
            if k not in old:
                kept[k] = e                                # added by the castle rebuild
                continue
            o = old[k]
            assert (o.get("role"), o.get("mdlid")) == (e.get("role"), e.get("mdlid")) or \
                (mid, k) == ("M462", "#4#"), (mid, k, o.get("role"), e.get("role"))
            # the old event keeps its words (they carry the dialogue passes' directions); position, trigger box and
            # where a way leads come from the builder
            o["pos"] = e["pos"]
            if (mid, k) == ("M462", "#4#"):                # it was the hall's door; the hall is two floors up now
                o["page"] = e["page"]
            if "mdl" in e:
                o["mdl"] = e["mdl"]
            swap_moves(o, e)
            kept[k] = o
        assert set(old) <= set(kept), (mid, set(old) - set(kept))
        row["event"] = kept
    # the road in: the Shadowlands trail's two ways onto the hill
    n = 0

    def arrive(x):
        nonlocal n
        if isinstance(x, dict):
            if x.get("cmd") == "cmd_mapmove" and (x.get("dest") or {}).get("mapid") == "M461":
                x["dest"]["pos"] = [6 / 2.0, None, 24 / 2.0, 0.0]
                n += 1
            for v in x.values():
                arrive(v)
        elif isinstance(x, list):
            for v in x:
                arrive(v)
    arrive(mj["M460"]["event"])
    print("M460 ways onto the hill:", n)
    path.write_bytes(dump(mj))


def moves(x, out):
    if isinstance(x, dict):
        if x.get("cmd") == "cmd_mapmove":
            out.append(x)
        for v in x.values():
            moves(v, out)
    elif isinstance(x, list):
        for v in x:
            moves(v, out)
    return out


def swap_moves(old, new):
    """The destinations of an old event's map moves, taken from the builder's event."""
    a, z = moves(old.get("page") or [], []), moves(new.get("page") or [], [])
    if not a and not z:
        return
    assert len(a) == len(z), old.get("name")
    for o, n in zip(a, z):
        o["dest"] = n["dest"]


def patch_gvars():
    path = LIVE / "data/gvar.json"
    raw = path.read_bytes()
    gv = json.loads(raw)
    for name, what in (("G1298", "Shiro Hiruma: the great stair unbarred"),
                       ("G1299", "Shiro Hiruma: the wall-walk gate raised")):
        gv.setdefault(name, {"defval": False, "name": what, "type": 1})
    out = json.dumps(gv, indent=2, ensure_ascii=b"\\u" in raw).encode("utf-8")
    if b"\r\n" in raw:
        out = out.replace(b"\n", b"\r\n")
    path.write_bytes(out + (b"\n" if raw.endswith(b"\n") else b""))


def main():
    worlds = made()
    if "art" not in sys.argv:
        build_worlds(worlds)
        patch_gvars()
        patch_map(worlds)
    build_art(worlds)


if __name__ == "__main__":
    main()
