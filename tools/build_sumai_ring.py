"""The ring of the Ikoma Grand Sumai (RokuganSumai.sk): a clay platform with a rope of straw bales, the two start lines,
four corner posts with banners, and the signs the crowd holds up. Writes resource/native_environment/sumai_*.mdl/.pm/tex.

python -E tools/build_sumai_ring.py ENVIRONMENT3D_SOURCES     (the folder with export_coast.py and surface_sources/)"""
from math import cos, pi, sin
from pathlib import Path
import random
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

SRC = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(SRC))
import export_coast
from export_coast import Geometry, export

R = Path(__file__).resolve().parents[1]
ENV = R / "_tools/rpgcobo-tool/project/resource/native_environment"
WORK = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else R / "_art/preview/sumai_ring"
(WORK / "tex").mkdir(parents=True, exist_ok=True)
export_coast.STAGE = WORK
TOP, RAD, HALF = .30, 2.3, 3.0                       # platform height, rope radius, half width of the platform


def textures():
    rng = np.random.default_rng(7)
    clay = Image.open(SRC / "surface_sources/kensu_path_clay.png").convert("RGB").resize((512, 512), Image.LANCZOS)
    clay = ImageEnhance.Brightness(ImageEnhance.Color(clay).enhance(1.35)).enhance(1.25)
    clay.save(WORK / "tex/sumai_clay.png")
    im = np.zeros((128, 256, 3), float)              # straw: slanting strands with a twine tie every quarter
    yy, xx = np.mgrid[0:128, 0:256]
    strand = .5 + .5 * np.sin((xx + yy * .8) * .55 + rng.normal(0, .5, (128, 1)))
    im[:] = np.array((214, 178, 96)) * (.72 + .36 * strand[..., None]) + rng.normal(0, 7, (128, 256, 1))
    im[:, (xx[0] % 64) < 7] = (142, 96, 44)
    Image.fromarray(np.clip(im, 0, 255).astype("uint8")).save(WORK / "tex/sumai_straw.png")
    Image.new("RGB", (32, 32), (246, 240, 226)).save(WORK / "tex/sumai_white.png")
    wood = Image.new("RGB", (64, 64), (150, 52, 34)); wood.save(WORK / "tex/sumai_lacquer.png")
    for n, col in (("lion", (222, 160, 34)), ("crimson", (190, 36, 34))):
        b = Image.new("RGB", (128, 384), col)
        d = ImageDraw.Draw(b)
        d.rectangle((0, 0, 127, 383), outline=(250, 226, 150), width=8)
        d.ellipse((24, 60, 104, 140), fill=(250, 226, 150))
        d.ellipse((38, 74, 90, 126), fill=col)
        for y in range(190, 350, 40):
            d.rectangle((30, y, 98, y + 14), fill=(250, 226, 150))
        b.save(WORK / ("tex/sumai_banner_%s.png" % n))
    font = lambda s: ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", s)
    for i, text in enumerate(SIGNS):
        b = Image.new("RGB", (512, 256), (248, 240, 220))
        d = ImageDraw.Draw(b)
        d.rectangle((0, 0, 511, 255), outline=(40, 30, 26), width=10)
        size = 96
        while max(d.textlength(l, font=font(size)) for l in text) > 460 or size * 1.15 * len(text) > 220:
            size -= 2
        y = 128 - size * 1.12 * len(text) / 2
        for l in text:
            d.text((256 - d.textlength(l, font=font(size)) / 2, y), l, font=font(size), fill=((170, 24, 24), (24, 36, 120), (30, 80, 40))[i % 3])
            y += size * 1.12
        b.rotate(random.Random(i).uniform(-2, 2), fillcolor=(248, 240, 220)).save(WORK / ("tex/sumai_sign_%d.png" % i))


SIGNS = (("GRANDFATHER", "WAS RIGHT"), ("MOVE", "HIS FOOT!"), ("GO", "SHIZUE"), ("I SOLD MY ROBE", "FOR THIS SEAT"),
         ("HONOR IS", "A BODY SLAM"), ("SIT DOWN,", "I CAN'T SEE"))


def box(g, x0, x1, y0, y1, z0, z1, side, top=None, s=1.):
    """x east, y north, z up"""
    P = lambda x, y, z: (x, y, z)
    fs = (([P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1)], (x1 - x0, z1 - z0), side),
          ([P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1)], (x1 - x0, z1 - z0), side),
          ([P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1)], (y1 - y0, z1 - z0), side),
          ([P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)], (y1 - y0, z1 - z0), side),
          ([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], (x1 - x0, y1 - y0), top or side))
    for pts, (u, v), m in fs:
        g.quad(pts, [(0, 0), (u / s, 0), (u / s, v / s), (0, v / s)], m)


def ring():
    g = Geometry()
    box(g, -HALF, HALF, -HALF, HALF, 0., TOP, "clay", s=2.)
    n, r = 28, .085
    for i in range(n):                               # the straw rope: 28 bales, each an eight-sided bolster
        a0, a1 = 2 * pi * (i + .03) / n, 2 * pi * (i + .97) / n
        k = 8
        for j in range(k):
            b0, b1 = 2 * pi * j / k, 2 * pi * (j + 1) / k
            p = lambda a, b: ((RAD + r * cos(b)) * cos(a), (RAD + r * cos(b)) * sin(a), TOP + .035 + r * sin(b))
            g.quad([p(a0, b0), p(a0, b1), p(a1, b1), p(a1, b0)][::-1], [(0, j / k), (0, (j + 1) / k), (1, (j + 1) / k), (1, j / k)][::-1], "straw")
        for a, flip in ((a0, 0), (a1, 1)):           # the ends
            c = [((RAD + r * cos(b)) * cos(a), (RAD + r * cos(b)) * sin(a), TOP + .035 + r * sin(b)) for b in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)]
            g.quad(c[::-1] if flip else c, [(0, 0), (.1, 0), (.1, .1), (0, .1)], "straw")
    for x in (-.55, .55):                            # the start lines
        box(g, x - .035, x + .035, -.45, .45, TOP, TOP + .006, "white")
    for x, y, b in ((-1, 1, "lion"), (1, 1, "crimson"), (-1, -1, None), (1, -1, None)):
        px, py = x * (HALF - .12), y * (HALF - .12)
        h = 3.3 if b else .62                        # (the two posts by the camera are short: they must not hide the match)
        box(g, px - .06, px + .06, py - .06, py + .06, TOP, TOP + h, "lacquer")
        if b:
            w = .62
            x0, x1 = (px, px + w) if x < 0 else (px - w, px)
            for off, order in ((-.075, 1), (.075, -1)):
                q = [(x0, py + off, TOP + 1.35), (x1, py + off, TOP + 1.35), (x1, py + off, TOP + 3.2), (x0, py + off, TOP + 3.2)]
                uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
                g.quad(q if order > 0 else q[::-1], uv if order > 0 else uv[::-1], "banner_" + b)
    export("sumai_ring", g, {k: ("sumai_%s.png" % k, rough) for k, rough in
           (("clay", .95), ("straw", .9), ("white", .9), ("lacquer", .45), ("banner_lion", .8), ("banner_crimson", .8))})


def signs():
    for i in range(len(SIGNS)):
        g = Geometry()
        box(g, -.022, .022, -.02, .02, 0., 1.0, "straw")
        g.quad([(-.55, -.03, .85), (.55, -.03, .85), (.55, -.03, 1.4), (-.55, -.03, 1.4)], [(0, 0), (1, 0), (1, 1), (0, 1)], "sign")
        g.quad([(.55, .03, .85), (-.55, .03, .85), (-.55, .03, 1.4), (.55, .03, 1.4)], [(0, 0), (1, 0), (1, 1), (0, 1)], "white")
        export("sumai_sign_%d" % i, g, {"straw": ("sumai_straw.png", .9), "sign": ("sumai_sign_%d.png" % i, .9), "white": ("sumai_white.png", .9)})


if __name__ == "__main__":
    textures()
    ring()
    signs()
    (ENV / "tex").mkdir(exist_ok=True)
    for p in sorted(WORK.glob("sumai_*.*")) + sorted((WORK / "tex").glob("sumai_*.png")):
        shutil.copyfile(p, ENV / ("tex" if p.suffix == ".png" else "") / p.name)
        print(p.name, p.stat().st_size)
