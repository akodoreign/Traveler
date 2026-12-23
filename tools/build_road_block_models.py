"""The closed roads' barricades (user 2026-12-23: "give them different logical designs, big crates, barrels, lion patrols ...
the encampment sprawled across the edge of that border"): thirteen kinds of 3 m modules and the pieces of a Lion camp.
Writes resource/native_environment/rb_*.mdl/.pm and tex/rb_*.png. tools/road_blocks.py lays them along the map edges.

../venv/Scripts/python -X utf8 -E tools/build_road_block_models.py [environment3d folder]"""
from math import cos, pi, sin
from pathlib import Path
import random
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

R = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else R / "_art/sources/environment3d"
sys.path.insert(0, str(SRC))
import export_coast                                                        # noqa: E402
from export_coast import Geometry, export                                  # noqa: E402

ENV = R / "_tools/rpgcobo-tool/project/resource/native_environment"
WORK = R / "_art/preview/road_blocks"
export_coast.STAGE = WORK
#   cloth, crest, trim
CLANS = {"lion": ((232, 164, 34), (120, 58, 18), (255, 232, 160)), "crane": ((92, 164, 226), (248, 250, 255), (214, 236, 255)),
         "scorpion": ((182, 26, 36), (28, 18, 22), (240, 196, 96)), "crab": ((44, 78, 142), (206, 214, 226), (150, 160, 184)),
         "dragon": ((34, 142, 84), (244, 206, 92), (190, 236, 176)), "unicorn": ((126, 62, 168), (244, 214, 120), (222, 190, 246)),
         "phoenix": ((236, 98, 30), (255, 224, 120), (255, 196, 120)), "imperial": ((30, 134, 76), (250, 214, 90), (250, 236, 180)),
         "mantis": ((20, 134, 138), (250, 206, 84), (170, 236, 226))}


# ------------------------------------------------------------------------------------------------ textures
def textures():
    T = WORK / "tex"
    T.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(11)
    S = SRC / "surface_sources"

    def scan(name, out, size=512, col=1.25, bri=1.05, tint=None):
        im = Image.open(S / (name + ".png")).convert("RGB").resize((size, size), Image.LANCZOS)
        im = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(col)).enhance(bri)
        if tint:
            im = Image.fromarray(np.clip(np.asarray(im, float) * np.array(tint), 0, 255).astype("uint8"))
        im.save(T / out)
        return im
    deck = scan("cakon_cedar_deck_scan", "rb_plank.png", tint=(1.02, .93, .8))
    scan("cakon_cedar_deck_scan", "rb_plankdark.png", tint=(.66, .52, .42), bri=1.0)
    scan("cakon_cedar_deck_scan", "rb_plankred.png", tint=(.86, .44, .32), bri=1.0)
    scan("cliff_scan", "rb_rock.png", col=1.3, bri=1.0, tint=(.98, .92, .86))
    scan("cliff_scan", "rb_rockgrey.png", col=.7, bri=.95, tint=(.86, .9, 1.0))
    # a crate's side: planks inside a frame with a diagonal, and iron corners
    im = deck.copy()
    d = ImageDraw.Draw(im)
    fr = scan("castle_cedar_board_scan", "rb_board.png", tint=(.98, .84, .66))
    m = Image.new("L", im.size, 0)
    dm = ImageDraw.Draw(m)
    dm.line((40, 472, 472, 40), fill=255, width=56)
    for r in ((0, 0, 512, 62), (0, 450, 512, 512), (0, 0, 62, 512), (450, 0, 512, 512)):
        dm.rectangle(r, fill=255)
    sh = m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .55))
    im = Image.composite(Image.new("RGB", im.size, (70, 40, 20)), im, sh)
    im.paste(fr, (0, 0), m)
    d = ImageDraw.Draw(im)
    for x in (0, 1):
        for y in (0, 1):
            a, b = x * 512, y * 512
            sx, sy = (1 if x == 0 else -1), (1 if y == 0 else -1)
            d.polygon([(a, b), (a + sx * 104, b), (a + sx * 62, b + sy * 62), (a, b + sy * 104)], fill=(62, 58, 62))
            for q in ((26, 26), (72, 22), (22, 72)):
                cx, cy = a + sx * q[0], b + sy * q[1]
                d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(154, 150, 148))
    im.save(T / "rb_crate.png")
    # barrel: staves with two bands of plaited bamboo
    a = np.asarray(deck.rotate(90), float).copy()
    a *= np.array((1.02, .86, .66))
    for x in range(0, 512, 43):
        a[:, x:x + 4] *= .5
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    for y in (58, 150, 362, 454):
        d.rectangle((0, y - 17, 512, y + 17), fill=(196, 158, 70))
        for x in range(-20, 512, 22):
            d.line((x, y + 17, x + 22, y - 17), fill=(134, 98, 36), width=5)
        d.line((0, y + 18, 512, y + 18), fill=(74, 46, 20), width=3)
    im.save(T / "rb_barrel.png")
    lid = Image.new("RGB", (256, 256), (178, 132, 78))
    d = ImageDraw.Draw(lid)
    for y in range(0, 256, 42):
        d.line((0, y, 256, y), fill=(110, 74, 38), width=5)
    d.ellipse((8, 8, 248, 248), outline=(120, 82, 42), width=16)
    lid.save(T / "rb_lid.png")
    # sake cask in white straw matting with a red-and-black brand
    im = np.zeros((512, 512, 3), float)
    yy, xx = np.mgrid[0:512, 0:512]
    im[:] = np.array((246, 236, 210)) * (.9 + .12 * np.sin(yy * .5 + np.sin(xx * .09) * 2))[..., None]
    im = Image.fromarray(np.clip(im, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    for y in (30, 482):
        d.rectangle((0, y - 20, 512, y + 20), fill=(188, 148, 70))
    for cx in (128, 384):
        d.ellipse((cx - 92, 164, cx + 92, 348), fill=(206, 34, 38))
        d.rectangle((cx - 13, 196, cx + 13, 318), fill=(250, 244, 226))
        d.rectangle((cx - 50, 226, cx + 50, 250), fill=(250, 244, 226))
        d.rectangle((cx - 38, 280, cx + 38, 302), fill=(250, 244, 226))
    im.save(T / "rb_sake.png")
    # straw, rope, bark, snow, canvas, net, bamboo
    strand = .5 + .5 * np.sin((xx * .3 + yy * .9) * .42 + rng.normal(0, .5, (512, 1)))
    im = np.array((226, 184, 96)) * (.7 + .4 * strand[..., None]) + rng.normal(0, 7, (512, 512, 1))
    im[:, (xx[0] % 170) < 14] = (150, 98, 42)
    Image.fromarray(np.clip(im, 0, 255).astype("uint8")).save(T / "rb_straw.png")
    im = np.array((214, 184, 124)) * (.66 + .42 * (.5 + .5 * np.sin((xx + yy) * .2)))[..., None]
    Image.fromarray(np.clip(im, 0, 255).astype("uint8")).resize((128, 128)).save(T / "rb_rope.png")
    n = np.asarray(Image.fromarray((rng.random((64, 10)) * 255).astype("uint8")).resize((512, 512), Image.BICUBIC), float) / 255
    fine = rng.normal(0, .06, (512, 512))
    im = np.array((142, 96, 60)) * (.55 + .8 * n + fine)[..., None]
    Image.fromarray(np.clip(im, 0, 255).astype("uint8")).save(T / "rb_bark.png")
    im = Image.fromarray(np.clip(im * np.array((.42, .38, .38)), 0, 255).astype("uint8"))
    im.save(T / "rb_char.png")
    im = Image.new("RGB", (256, 256), (214, 164, 100))
    d = ImageDraw.Draw(im)
    for r in range(120, 6, -13):
        d.ellipse((128 - r, 128 - r * .96, 128 + r, 128 + r * .96), outline=(150 + r // 6, 100, 52), width=4)
    d.ellipse((2, 2, 254, 254), outline=(104, 68, 40), width=14)
    im.save(T / "rb_logend.png")
    soft = np.asarray(Image.fromarray((rng.random((9, 9)) * 255).astype("uint8")).resize((256, 256), Image.BICUBIC), float) / 255
    im = np.array((226, 238, 252)) + (soft[..., None] - .5) * np.array((44, 28, 10)) + rng.normal(0, 2, (256, 256, 1))
    Image.fromarray(np.clip(im, 0, 255).astype("uint8")).save(T / "rb_snow.png")
    y2, x2 = np.mgrid[0:256, 0:256]
    weave = 1 + .05 * np.sin(x2 * 1.6) * np.sin(y2 * 1.6)
    Image.fromarray(np.clip(np.array((240, 226, 190)) * weave[..., None], 0, 255).astype("uint8")).save(T / "rb_canvas.png")
    im = Image.new("RGB", (256, 256), (58, 104, 116))
    d = ImageDraw.Draw(im)
    for q in range(-256, 512, 26):
        d.line((q, 0, q + 256, 256), fill=(206, 190, 144), width=5)
        d.line((q + 256, 0, q, 256), fill=(206, 190, 144), width=5)
    im.save(T / "rb_net.png")
    im = np.array((150, 186, 74)) * (.72 + .4 * np.sin(np.linspace(0, pi, 128)))[None, :, None] * np.ones((512, 1, 1))
    for y in range(40, 512, 128):
        im[y:y + 8] *= .55
        im[y + 8:y + 14] = (214, 226, 160)
    Image.fromarray(np.clip(im, 0, 255).astype("uint8")).save(T / "rb_bamboo.png")
    for nm, c in (("iron", (74, 74, 84)), ("white", (252, 250, 244)), ("lacquer", (178, 40, 30)), ("gold", (244, 196, 72)),
                  ("ember", (255, 150, 40)), ("fish", (150, 190, 214)), ("leaf", (92, 158, 52)), ("hide", (196, 120, 60))):
        Image.new("RGB", (16, 16), c).save(T / ("rb_%s.png" % nm))
    # the garden path seen through a gate: hedges either side, light at the end
    im = Image.new("RGB", (256, 256), (46, 92, 44))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (256, 0), (150, 104), (106, 104)], fill=(150, 206, 236))
    d.rectangle((106, 84, 150, 116), fill=(236, 226, 160))
    d.polygon([(106, 116), (150, 116), (236, 256), (20, 256)], fill=(206, 178, 126))
    rnd = random.Random(9)
    for _ in range(1500):
        x, y = rnd.randrange(256), rnd.randrange(256)
        k = abs(x - 128) / 128
        edge = 22 + max(0, y - 116) * .62 if y > 104 else 22 + (104 - y) * 1.02
        if abs(x - 128) > edge:
            c = rnd.choice(((58, 122, 50), (76, 146, 58), (40, 92, 42), (98, 164, 66)))
            q = 2 + 5 * k
            d.ellipse((x - q, y - q, x + q, y + q), fill=c)
    im.save(T / "rb_path.png")
    # a notice: columns of brush strokes and a red seal
    im = Image.new("RGB", (256, 320), (250, 242, 218))
    d = ImageDraw.Draw(im)
    rnd = random.Random(4)
    for x in (206, 160, 114, 68):
        y = 34
        while y < 250:
            for _ in range(3):
                dx, dy = rnd.randint(-14, 14), rnd.randint(-10, 10)
                d.line((x + dx, y + dy, x + rnd.randint(-15, 15), y + rnd.randint(-9, 11)), fill=(34, 26, 30), width=6)
            y += 34
    d.rectangle((26, 262, 72, 306), fill=(202, 34, 34))
    d.rectangle((0, 0, 255, 319), outline=(150, 112, 62), width=7)
    im.save(T / "rb_notice.png")
    for clan, (c, crest, trim) in CLANS.items():
        for kind, (w, h) in (("maku", (768, 256)), ("flag", (128, 512))):
            sh = np.asarray(Image.fromarray((rng.random((2, w // 40)) * 255).astype("uint8")).resize((w, h), Image.BICUBIC), float) / 255
            im = Image.fromarray(np.clip(np.array(c) * (.84 + .3 * sh)[..., None], 0, 255).astype("uint8"))
            d = ImageDraw.Draw(im)
            for cx, cy, r in (((128, 136, 62), (384, 136, 62), (640, 136, 62)) if kind == "maku" else ((64, 92, 46), (64, 440, 30))):
                mon(d, clan, cx, cy, r, crest, c)
            if kind == "maku":
                d.rectangle((0, 0, w, 30), fill=trim)
                d.rectangle((0, h - 18, w, h), fill=trim)
            else:
                d.rectangle((0, 0, w - 1, h - 1), outline=trim, width=9)
                for y in range(176, 380, 44):
                    d.rectangle((38, y, 90, y + 18), fill=crest)
            im.save(T / ("rb_%s_%s.png" % (kind, clan)))


def mon(d, clan, x, y, r, a, b):
    """a simple round crest, different for each clan"""
    d.ellipse((x - r, y - r, x + r, y + r), fill=a)
    q = r * .8
    d.ellipse((x - q, y - q, x + q, y + q), fill=b)
    P = lambda t, k: (x + cos(t) * r * k, y + sin(t) * r * k)
    if clan == "lion":
        for i in range(10):
            t = i * pi / 5
            d.polygon([P(t - .24, .36), P(t, .74), P(t + .24, .36)], fill=a)
        d.ellipse((x - r * .4, y - r * .4, x + r * .4, y + r * .4), fill=a)
        d.ellipse((x - r * .2, y - r * .2, x + r * .2, y + r * .2), fill=b)
    elif clan == "crane":
        d.pieslice((x - q * .92, y - q * .8, x + q * .92, y + q), 180, 360, fill=a)
        d.polygon([P(pi / 2, .7), P(pi * .85, .3), P(pi * .15, .3)], fill=a)
        d.ellipse((x - r * .12, y - r * .3, x + r * .12, y - r * .06), fill=b)
    elif clan == "scorpion":
        d.arc((x - q * .7, y - q * .7, x + q * .7, y + q * .7), 120, 400, fill=a, width=max(5, int(r * .2)))
        d.polygon([P(.7, .75), P(.2, .5), P(1.2, .4)], fill=a)
    elif clan == "crab":
        d.ellipse((x - r * .42, y - r * .22, x + r * .42, y + r * .4), fill=a)
        for s in (-1, 1):
            d.arc((x + s * r * .4 - r * .28, y - r * .62, x + s * r * .4 + r * .28, y), 150, 390, fill=a, width=max(4, int(r * .14)))
    elif clan == "dragon":
        for k in (.66, .42, .2):
            d.arc((x - r * k, y - r * k, x + r * k, y + r * k), 20, 320, fill=a, width=max(4, int(r * .12)))
    elif clan == "unicorn":
        d.polygon([P(pi * 1.5, .76), P(pi * .2, .6), P(pi * .5, .25), P(pi * .8, .6)], fill=a)
    elif clan == "phoenix":
        for i in range(5):
            t = pi * 1.5 + (i - 2) * .5
            d.polygon([P(t - .13, .2), P(t, .78), P(t + .13, .2)], fill=a)
        d.polygon([P(pi / 2, .6), P(pi, .3), P(0, .3)], fill=a)
    elif clan == "mantis":
        for s in (-1, 1):
            d.line([(x, y + r * .5), (x + s * r * .5, y), (x + s * r * .12, y - r * .55)], fill=a, width=max(5, int(r * .17)))
    else:                                                                    # the Emperor's chrysanthemum
        for i in range(16):
            t = i * pi / 8
            c = P(t, .5)
            d.ellipse((c[0] - r * .13, c[1] - r * .13, c[0] + r * .13, c[1] + r * .13), fill=a)
        d.ellipse((x - r * .34, y - r * .34, x + r * .34, y + r * .34), fill=a)


# ------------------------------------------------------------------------------------------------ shapes (x along the road's
# width, y away from the player, z up)
def rot(yaw=0., roll=0., pitch=0.):
    cy, sy, cr, sr, cp, sp = cos(yaw), sin(yaw), cos(roll), sin(roll), cos(pitch), sin(pitch)
    return np.array(((cy, -sy, 0), (sy, cy, 0), (0, 0, 1))) @ np.array(((1, 0, 0), (0, cp, -sp), (0, sp, cp))) @ \
        np.array(((cr, 0, sr), (0, 1, 0), (-sr, 0, cr)))


class G(Geometry):
    def q(self, pts, uv, mat):
        self.quad([tuple(map(float, p)) for p in pts], uv, mat)

    def box(self, c, size, mat, top=None, yaw=0., roll=0., pitch=0., s=1., fit=False):
        """fit: the picture once on every side (a crate), else repeated every s metres"""
        M, c = rot(yaw, roll, pitch), np.array(c, float)
        hx, hy, hz = (v / 2 for v in size)
        for pts, (u, v), k in ((((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), (size[0], size[2]), mat),
                               (((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)), (size[0], size[2]), mat),
                               (((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)), (size[1], size[2]), mat),
                               (((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), (size[1], size[2]), mat),
                               (((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), (size[0], size[1]), top or mat),
                               (((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)), (size[0], size[1]), top or mat)):
            u, v = (1, 1) if fit else (u / s, v / s)
            self.q([c + M @ (np.array(p) * (hx, hy, hz)) for p in pts], [(0, 0), (u, 0), (u, v), (0, v)], k)

    def cyl(self, a, b, r0, r1, mat, end=None, n=10, bulge=0., seg=1, uv=(1, 1)):
        a, b = np.array(a, float), np.array(b, float)
        ax = (b - a) / np.linalg.norm(b - a)
        u = np.cross(ax, (0, 0, 1) if abs(ax[2]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        P = lambda t, k: a + (b - a) * t + (u * cos(k) + w * sin(k)) * (r0 + (r1 - r0) * t + bulge * sin(pi * t))
        for i in range(n):
            k0, k1 = 2 * pi * i / n, 2 * pi * (i + 1) / n
            for j in range(seg):
                t0, t1 = j / seg, (j + 1) / seg
                self.q((P(t0, k0), P(t0, k1), P(t1, k1), P(t1, k0)),
                       [(i / n * uv[0], t0 * uv[1]), ((i + 1) / n * uv[0], t0 * uv[1]), ((i + 1) / n * uv[0], t1 * uv[1]), (i / n * uv[0], t1 * uv[1])], mat)
        for t, f in ((0, -1), (1, 1)):
            r = r0 if t == 0 else r1
            if r < .012:
                continue
            for i in range(0, n, 2):
                k = [2 * pi * (i + e) / n for e in (0, 1, 2)]
                pts = [a + (b - a) * t] + [P(t, v) for v in k]
                tex = [(.5, .5)] + [(.5 + .5 * cos(v), .5 + .5 * sin(v)) for v in k]
                self.q(pts if f > 0 else pts[::-1], tex if f > 0 else tex[::-1], end or mat)

    def blob(self, c, r, mat, seed=0, rough=.18, n=9, m=6, flat=0., s=1., yaw=0.):
        """a lumpy ball: rock, sack, snow"""
        rnd, c, M = np.random.default_rng(seed), np.array(c, float), rot(yaw)
        k = 1 + rnd.uniform(-rough, rough, (m + 1, n))
        k[0], k[m] = k[0, 0], k[m, 0]

        def P(j, i):
            t, f = pi * j / m, 2 * pi * (i % n) / n
            p = np.array((sin(t) * cos(f), sin(t) * sin(f), -cos(t))) * r * k[j, i % n]
            p[2] = max(p[2], -r[2] * (1 - flat))
            return c + M @ p
        r = np.array(r, float)
        for j in range(m):
            for i in range(n):
                uv = [(i * 1. / n * s, j / m * s), ((i + 1) / n * s, j / m * s), ((i + 1) / n * s, (j + 1) / m * s), (i / n * s, (j + 1) / m * s)]
                pts = (P(j, i), P(j, i + 1), P(j + 1, i + 1), P(j + 1, i))
                if j in (0, m - 1):                                          # (a pole: two corners meet, keep the face from being empty)
                    a, b, cc, d = pts
                    pts = (a, b, cc, (cc + a) / 2) if j == 0 else (a, b, (b + d) / 2, d)
                if np.linalg.norm(np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))) < 1e-7:
                    pts, uv = pts[1:] + pts[:1], uv[1:] + uv[:1]
                if np.linalg.norm(np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))) > 1e-7:
                    self.q(pts, uv, mat)

    def cloth(self, x0, x1, y, z0, z1, mat, wave=.06, n=12, phase=0., back=True, along="x"):
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            f = lambda t, z: y + wave * sin(t * 9 + phase) * (1.2 if z == z0 else .5)
            A = [(x0 + (x1 - x0) * t0, z0, t0, 0), (x0 + (x1 - x0) * t1, z0, t1, 0), (x0 + (x1 - x0) * t1, z1, t1, 1), (x0 + (x1 - x0) * t0, z1, t0, 1)]
            pts = [(x, f(t, z), z) if along == "x" else (f(t, z), -x, z) for x, z, t, _ in A]
            uv = [(t, v) for _, _, t, v in A]
            self.q(pts, uv, mat)
            if back:
                off = np.array((0, .012, 0) if along == "x" else (.012, 0, 0))
                self.q([np.array(p) + off for p in pts][::-1], [(1 - a, b) for a, b in uv][::-1], mat)

    def rope(self, pts, r=.028):
        for a, b in zip(pts, pts[1:]):
            self.cyl(a, b, r, r, "rope", n=6, uv=(1, 6))

    def notice(self, x, y, z, w=.46, h=.58, yaw=0.):
        M = rot(yaw)
        for s in (1, -1):
            p = [(-w / 2, -.012 * s, 0), (w / 2, -.012 * s, 0), (w / 2, -.012 * s, h), (-w / 2, -.012 * s, h)]
            p = p if s > 0 else [p[1], p[0], p[3], p[2]]
            self.q([np.array((x, y, z)) + M @ np.array(q) for q in p], [(0, 0), (1, 0), (1, 1), (0, 1)], "notice")


MATS = {k: ("rb_%s.png" % k, r) for k, r in dict(plank=.85, plankdark=.85, plankred=.8, board=.85, crate=.8, barrel=.7, lid=.85, sake=.8, straw=.95,
        rope=.95, bark=.95, char=.95, logend=.9, rock=.95, rockgrey=.95, snow=.75, canvas=.9, net=.95, bamboo=.6, iron=.45, white=.9, lacquer=.45,
        gold=.4, ember=.9, fish=.4, leaf=.9, hide=.9, notice=.9, path=.95).items()}
MATS.update({"%s_%s" % (k, c): ("rb_%s_%s.png" % (k, c), .85) for k in ("maku", "flag") for c in CLANS})
DONE = []


def save(name, g):
    used = dict.fromkeys(g.materials)
    export("rb_" + name, g, {k: MATS[k] for k in used}, smooth_materials=tuple(k for k in used if k in ("barrel", "sake", "snow", "straw", "canvas")))
    p = np.array(g.vertices)
    DONE.append((name, len(g.faces), p.min(0).round(2).tolist(), p.max(0).round(2).tolist()))


# ------------------------------------------------------------------------------------------------ the kinds (each 3 m wide)
def crates():
    for v in range(3):
        g, rnd = G(), random.Random(v + 1)
        row = (((-1.02, 1.0), (.02, 1.05), (1.04, .95)), ((-.86, 1.25), (.55, 1.4)), ((-1.0, .9), (-.06, .92), (.96, 1.12)))[v]
        for i, (x, s) in enumerate(row):
            g.box((x, rnd.uniform(-.1, .1), s / 2), (s, s, s), "crate", yaw=rnd.uniform(-.09, .09), fit=True)
        up = (((-.55, .84, 1.02), (.62, .8, 1.0)), ((-.8, .92, 1.25), (.5, .74, 1.4)), ((-.52, .95, .92), (.95, .7, 1.12)))[v]
        for x, s, z in up:
            g.box((x, rnd.uniform(-.08, .08), z + s / 2), (s, s, s), "crate", yaw=rnd.uniform(-.25, .25), fit=True)
        g.box((rnd.uniform(-.4, .4), -.78, .27), (.62, .5, .54), "crate", yaw=rnd.uniform(-.4, .4), fit=True)
        if v == 1:
            g.notice(.55, -.76, .42, .56, .7)
            g.rope([(-1.5, -.66, .9), (-.86, -.72, .84), (.0, -.74, .95), (1.3, -.72, .88), (1.5, -.7, .9)])
        save("crates_" + "abc"[v], g)


def barrels():
    for v in range(3):
        g, rnd = G(), random.Random(v + 7)
        brl = lambda x, y, z, r=.42, h=.98, m="barrel": g.cyl((x, y, z), (x, y, z + h), r * .86, r * .86, m, "lid", 14, r * .16, 4, (2 if m == "sake" else 1, 1))
        for i, x in enumerate((-1.06, -.18, .7)):
            brl(x + .18, .34, 0, m="sake" if (i + v) % 3 == 0 else "barrel")
        for i, x in enumerate((-1.1, -.24, .62, 1.18)):
            brl(x, -.36 - .04 * (i % 2), 0, .4)
        for i, x in enumerate((-.62, .28, .95)[:3 - (v == 2)]):
            brl(x, .02, .98, .4, .92, "sake" if (i + v) % 2 else "barrel")
        if v == 2:                                                             # one on its side
            g.cyl((.35, -.98, .38), (1.28, -.88, .38), .32, .32, "barrel", "lid", 14, .07, 4)
        if v == 1:
            g.notice(-.24, -.84, .3, .44, .54)
        save("barrels_" + "abc"[v], g)


def carts():
    for v in range(3):
        g, rnd = G(), random.Random(v + 21)
        if v != 1:                                                             # a handcart on its side, wheels to the road
            g.box((0, .12, .62), (2.2, .12, 1.1), "plank", pitch=-.12)
            for z in (.12, 1.12):
                g.box((0, -.02, z), (2.3, .16, .09), "plankdark", pitch=-.12)
            for x in (-.55, .55):
                wheel(g, x, -.2, .64, .56)
            g.box((1.42, .0, .72), (.9, .07, .08), "plankdark", roll=.2)
            for x in (-1.2, 1.24):
                g.blob((x, -.42, .3), (.36, .3, .33), "canvas", v * 5 + int(x > 0), .08, flat=.1, s=2)
            g.blob((.2, -.62, .26), (.4, .28, .28), "canvas", v + 3, .08, flat=.1, s=2)
        else:                                                                  # rice bales, piled
            for z, xs in ((.27, (-1.12, -.38, .36, 1.1)), (.74, (-.76, 0, .74)), (1.2, (-.36, .36))):
                for x in xs:
                    y = rnd.uniform(-.05, .05)
                    g.cyl((x, -.55 + y, z), (x, .5 + y, z), .27, .27, "straw", "straw", 10, .03, 3, (1, 2))
            g.notice(0, -.62, .5, .5, .62)
        save("carts_" + "abc"[v], g)


def wheel(g, x, y, z, r):
    n = 14
    for i in range(n):
        a = 2 * pi * i / n
        g.box((x + cos(a) * r, y, z + sin(a) * r), (.1, .1, 2 * pi * r / n * 1.12), "plankdark", roll=-a)
    for i in range(4):
        g.box((x, y, z), (2 * r, .06, .07), "plank", roll=i * pi / 4)
    g.cyl((x, y - .12, z), (x, y + .12, z), .11, .11, "iron", n=8)


def fence():
    for v in range(3):                                                         # a bamboo lattice tied with black rope
        g, rnd = G(), random.Random(v + 31)
        for i in range(11):
            x = -1.45 + i * .29
            h = 1.45 + rnd.uniform(-.08, .1)
            g.cyl((x, 0, 0), (x, 0, h), .042, .038, "bamboo", "white", 7, uv=(1, 2))
        for z in (.38, .84, 1.26):
            g.cyl((-1.5, -.06, z), (1.5, -.06, z), .04, .04, "bamboo", n=7, uv=(1, 4))
        for x in (-1.38, 1.38):
            g.box((x, .1, .8), (.13, .13, 1.6), "plankdark")
            g.box((x, .42, .42), (.09, .1, 1.05), "plankdark", pitch=.75)
        for i in range(0, 11, 2):
            g.box((-1.45 + i * .29, -.07, .84), (.1, .12, .1), "iron", roll=.7)
        if v == 1:
            g.notice(0, -.13, .5, .6, .76)
        elif v == 2:
            g.box((.0, -.3, 1.0), (2.9, .12, .12), "lacquer", roll=.03)
            for x in (-1.2, 1.2):
                g.box((x - .16, -.3, .5), (.09, .09, 1.15), "plankdark", roll=.32)
                g.box((x + .16, -.3, .5), (.09, .09, 1.15), "plankdark", roll=-.32)
        else:
            for x in (-.8, .1, .9):
                shide(g, x, -.13, 1.2)
        save("fence_" + "abc"[v], g)


def shide(g, x, y, z, s=.13):
    """a folded paper streamer"""
    for i in range(3):
        a = x + (s * .5 if i % 2 else 0)
        p = [(a - s / 2, y, z - (i + 1) * s), (a + s / 2, y, z - (i + 1) * s), (a + s / 2, y, z - i * s), (a - s / 2, y, z - i * s)]
        g.q(p, [(0, 0), (1, 0), (1, 1), (0, 1)], "white")
        g.q([(q[0], y + .008, q[2]) for q in (p[1], p[0], p[3], p[2])], [(0, 0), (1, 0), (1, 1), (0, 1)], "white")


def logs(kind="logs", bark="bark"):
    for v in range(3):
        g, rnd = G(), random.Random(v + 41)
        for y, z, r in ((-.42, .24, .24), (.1, .26, .26), (.6, .23, .23), (-.16, .68, .23), (.36, .67, .22), (.1, 1.06, .2))[:6 - (v == 2)]:
            a, b = -1.56 - rnd.uniform(0, .2), 1.56 + rnd.uniform(0, .2)
            t = rnd.uniform(-.07, .07)
            g.cyl((a, y - t, z), (b, y + t, z), r, r * rnd.uniform(.82, 1), bark, "logend" if bark == "bark" else bark, 10, uv=(1, 2))
        for x in (-1.0, 1.0):                                                  # stakes that hold the pile
            g.cyl((x, -.76, 0), (x + rnd.uniform(-.06, .06), -.7, 1.25), .07, .05, bark, "logend", 7)
        for i in range(5):                                                     # stumps of branches
            x, y = rnd.uniform(-1.3, 1.3), rnd.uniform(-.45, .3)
            g.cyl((x, y, .7), (x + rnd.uniform(-.25, .25), y - .32, .7 + rnd.uniform(.3, .75)), .05, .015, bark, n=5)
        if kind == "logs":
            for i in range(6):
                g.blob((rnd.uniform(-1.4, 1.4), rnd.uniform(-.7, .3), rnd.uniform(.3, 1.1)), (.2, .16, .13), "leaf", v * 9 + i, .4, 6, 4)
        if v == 1:
            g.box((0, -.86, 1.0), (.9, .05, .5), "plank", s=.8)
            g.notice(0, -.9, .78, .4, .44)
            g.box((0, -.82, .5), (.08, .06, 1.1), "plankdark")
        save(kind + "_" + "abc"[v], g)


def rocks(kind="rocks", mat="rock", snow=False):
    for v in range(3):
        g, rnd = G(), random.Random(v + 51)
        big = ((-.9, .1, .82, .78, .8), (.62, .12, .98, .8, 1.02), (-.05, .4, .7, .6, 1.2))[:3 - (v == 2)]
        for i, (x, y, rx, ry, rz) in enumerate(big):
            x += rnd.uniform(-.12, .12)
            g.blob((x, y, rz * .55), (rx, ry, rz), mat, v * 10 + i, .2, 8, 5, .1, 1.6, rnd.uniform(0, 3))
            if snow:
                g.blob((x, y, rz * 1.12), (rx * .72, ry * .7, rz * .42), "snow", v * 10 + i + 80, .1, 9, 5, .3)
        for i in range(8):
            r = rnd.uniform(.14, .34)
            g.blob((rnd.uniform(-1.4, 1.4), rnd.uniform(-.95, -.3), r * .5), (r * 1.1, r, r * .8), mat, v * 10 + i + 5, .22, 7, 4, .1, .8, i)
        if v == 1:                                                             # a danger post
            g.box((-.15, -.86, .8), (.1, .1, 1.6), "plankdark", roll=.06)
            g.box((-.1, -.92, 1.32), (.86, .05, .44), "plank", roll=.06, s=.8)
            g.notice(-.1, -.96, 1.14, .34, .38)
        if v == 2:                                                             # shoring timbers across the gap
            for a in (.55, -.5):
                g.box((-.1, -.5, .85), (2.6, .2, .2), "plankdark", roll=a)
        save(kind + "_" + "abc"[v], g)


def snow():
    for v in range(3):                                                         # a drift over crates and a bamboo pole with a flag
        g, rnd = G(), random.Random(v + 61)
        for i, x in enumerate((-1.1, -.2, .8)):
            g.blob((x, .16, .3), (.95, .8, (.72, .95, .8)[(i + v) % 3]), "snow", v * 7 + i, .07, 12, 7, .3)
        g.blob((.2, -.42, .12), (1.5, .55, .42), "snow", v + 40, .08, 14, 6, .2)
        if v == 0:
            g.box((-.55, -.5, .52), (.8, .7, .8), "crate", yaw=.3, roll=.12, fit=True)
            g.blob((-.5, -.5, .93), (.44, .4, .13), "snow", 77, .05, 10, 4)
        elif v == 1:
            for x, t in ((-.9, .1), (.95, -.08)):
                g.cyl((x, -.7, 0), (x + t, -.7, 1.9), .05, .04, "bamboo", n=7, uv=(1, 3))
            g.rope([(-.82, -.7, 1.5), (-.3, -.72, 1.28), (.3, -.72, 1.26), (.9, -.7, 1.5)])
            for x in (-.45, .05, .5):
                shide(g, x, -.74, 1.3)
        else:
            g.cyl((-.3, -.72, .4), (1.05, -.5, .5), .28, .28, "barrel", "lid", 12, .06, 3)
            g.blob((.4, -.62, .74), (.6, .24, .12), "snow", 79, .05, 10, 4)
            g.box((-1.0, -.62, .7), (.09, .09, 1.5), "plankdark", roll=-.07)
            g.notice(-1.0, -.7, .9, .42, .5)
        save("snow_" + "abc"[v], g)


def boats():
    for v in range(3):
        g, rnd = G(), random.Random(v + 71)
        if v < 2:                                                              # a fishing boat, keel up
            n, w, h = 12, .62, .72
            def ring(t):
                k = sin(pi * min(max(t, .04), .96)) ** .55
                return -1.62 + 3.24 * t, k
            for i in range(n):
                (xa, ka), (xb, kb) = ring(i / n), ring((i + 1) / n)
                for j in range(6):
                    a0, a1 = pi * j / 6, pi * (j + 1) / 6
                    P = lambda x, k, a: (x, .1 - cos(a) * w * k, .12 + sin(a) ** .8 * h * (.45 + .55 * k))
                    g.q((P(xa, ka, a0), P(xb, kb, a0), P(xb, kb, a1), P(xa, ka, a1)), [(i / 4, j / 3), ((i + 1) / 4, j / 3), ((i + 1) / 4, (j + 1) / 3), (i / 4, (j + 1) / 3)],
                        "plankred" if j in (1, 4) else "plank")
            g.box((0, .1, .87), (2.7, .1, .12), "plankdark")
            for x in (-.9, .9):
                g.box((x, .1, .1), (.2, 1.3, .2), "plankdark")
        if v == 0:                                                             # a net over it, with floats
            for i in range(6):
                x = -.9 + i * .3
                g.q(((x, -.66, .1), (x + .3, -.66, .1), (x + .3, -.05, .9), (x, -.05, .9)), [(0, 0), (.5, 0), (.5, 1.4), (0, 1.4)], "net")
                g.blob((x, -.68, .12), (.09, .09, .09), "lacquer" if i % 2 else "gold", i, 0, 7, 5)
        elif v == 1:
            g.notice(.2, -.62, .3, .42, .5)
            g.box((-1.0, -.8, .2), (.7, .45, .4), "crate", yaw=.2, fit=True)
            for i in range(6):
                g.blob((-1.2 + (i % 3) * .2, -.86 + (i // 3) * .16, .44), (.15, .05, .05), "fish", i, .05, 7, 4, yaw=.5)
        else:                                                                  # drying racks, oars and pots
            for x in (-1.2, .1, 1.3):
                g.box((x, 0, .8), (.09, .09, 1.6), "plankdark")
            for z in (.75, 1.45):
                g.cyl((-1.45, 0, z), (1.5, 0, z), .04, .04, "bamboo", n=7, uv=(1, 4))
            g.cloth(-1.2, .1, -.05, .35, 1.42, "net", .05)
            g.cloth(.12, 1.3, -.05, .5, 1.42, "net", .05, phase=2)
            for i, x in enumerate((-.9, -.2, .7)):
                g.cyl((x, -.6, 0), (x, -.6, .5), .24, .2, "barrel", "lid", 10, .05, 3)
            g.cyl((.95, -.75, .06), (1.45, -.2, 1.5), .04, .05, "plank", n=6)
        save("boats_" + "abc"[v], g)


def spikes(kind="spikes", clan=None):
    for v in range(3):                                                         # sharpened stakes on a trestle
        g, rnd = G(), random.Random(v + 81)
        for z, y in ((.62, .0), (.3, .34)):
            g.cyl((-1.55, y, z), (1.55, y, z), .085, .085, "bark", "logend", 8, uv=(1, 3))
        for i in range(9):
            x = -1.36 + i * .34 + rnd.uniform(-.03, .03)
            a = (x, .56, 0)
            b = (x + rnd.uniform(-.06, .06), -.62, 1.22 + rnd.uniform(-.08, .1))
            c = np.array(a) + (np.array(b) - a) * .82
            g.cyl(a, c, .07, .065, "bark", "logend", 7, uv=(1, 2))
            g.cyl(c, b, .065, .006, "logend", n=7)
            if i % 2:
                g.cyl((x + .12, -.5, 0), (x + .1, .5, 1.05), .06, .02, "bark", "logend", 6)
        for x in (-1.1, 0, 1.1):
            g.box((x, 0, .62), (.12, .24, .24), "rope", s=.2)
        if v == 1 and clan:
            shield(g, -.55, -.74, clan)
            shield(g, .55, -.74, clan)
        elif v == 1:
            g.notice(0, -.7, .3, .46, .58)
        save(kind + "_" + "abc"[v], g)


def shield(g, x, y, clan):
    """a standing wooden shield (tate) with the clan's crest"""
    g.box((x, y, .62), (.56, .06, 1.16), "plank", pitch=-.14, s=.9)
    for z in (.24, 1.0):
        g.box((x, y - .01 + (z - .62) * .14, z), (.6, .09, .07), "plankdark", pitch=-.14)
    w = .22
    f = lambda dx, z: (x + dx, y - .038 + (z - .62) * .14, z)
    g.q((f(-w, .4), f(w, .4), f(w, .84), f(-w, .84)), [(.005, .25), (.33, .25), (.33, .82), (.005, .82)], "maku_" + clan)


def curtain(clan):
    for v in range(2):                                                         # the camp curtain of a noble house
        g = G()
        for x in (-1.46, 0, 1.46):
            g.cyl((x, .03, 0), (x, .03, 1.72), .05, .05, "lacquer", "gold", 8)
            g.blob((x, .03, 1.76), (.08, .08, .08), "gold", 1, 0, 8, 6)
        g.cloth(-1.48, 1.48, -.02, .1, 1.62, "maku_" + clan, .07, 16, v * 2.)
        g.rope([(-1.48, -.02, 1.64), (-.74, -.02, 1.58), (0, -.02, 1.64), (.74, -.02, 1.58), (1.48, -.02, 1.64)], .022)
        if v:
            for x in (-.98, .98):                                              # paper lanterns on stands
                g.box((x, -.52, .5), (.07, .07, 1.0), "plankdark")
                g.box((x, -.52, .04), (.4, .4, .08), "plankdark")
                g.cyl((x, -.52, 1.0), (x, -.52, 1.36), .13, .13, "white", "lacquer", 10, .06, 3)
        save("curtain_%s_%s" % (clan, "ab"[v]), g)


def rope():
    for v in range(3):                                                         # a shrine's rope: closed to everyone, politely
        g = G()
        for x in (-1.3, 1.3):
            g.box((x, 0, .82), (.16, .16, 1.64), "lacquer")
            g.box((x, 0, 1.68), (.26, .26, .08), "plankdark")
            g.box((x, 0, .07), (.36, .36, .14), "rockgrey")
        n = 10
        for z, sag in ((1.42, .22), (.78, .1)):
            pts = [(-1.5 + 3. * i / n, -.02, z - sag * sin(pi * i / n)) for i in range(n + 1)]
            for a, b in zip(pts, pts[1:]):
                g.cyl(a, b, .062, .062, "straw", n=8, uv=(1, 1))
        for i in range(5):
            x = -.96 + i * .48
            shide(g, x, -.1, 1.34 - .22 * sin(pi * (x + 1.5) / 3), .14)
        if v == 1:                                                             # an offering stand with salt
            g.box((0, -.55, .32), (.7, .4, .06), "lacquer")
            for x in (-.28, .28):
                g.box((x, -.55, .15), (.07, .32, .3), "lacquer")
            for x in (-.18, .18):
                g.cyl((x, -.55, .35), (x, -.55, .58), .11, .005, "white", n=9)
        elif v == 2:
            for x, h in ((-.6, .7), (.55, .55)):
                g.blob((x, -.35, h * .4), (.42, .36, h * .75), "rockgrey", int(h * 10), .14, 8, 5, .1, .8)
            g.notice(0, -.3, .45, .42, .54)
        save("rope_" + "abc"[v], g)


def garden_gate():
    """a roofed gate in a hedge, its doors open on a green path (y=0 is the hedge's face)"""
    g = G()
    for x in (-1.5, 1.5):
        g.box((x, -.2, 1.25), (.22, .22, 2.5), "plankdark")
    g.box((0, -.2, 2.42), (3.7, .24, .22), "plankdark")
    g.box((0, -.2, 2.08), (3.3, .14, .12), "plankdark")
    for s in (-1, 1):
        g.box((0, -.2 + s * .36, 2.72), (4.1, .86, .1), "plankred", pitch=-s * .5, s=.6)
        g.box((s * 1.2, -.62, 1.02), (.07, .86, 1.96), "plank", yaw=s * .35, s=1.)
    g.box((0, -.2, 2.96), (4.2, .2, .14), "plankdark")
    g.q([(-1.4, -.03, 0), (1.4, -.03, 0), (1.4, -.03, 2.05), (-1.4, -.03, 2.05)], [(0, 0), (1, 0), (1, 1), (0, 1)], "path")
    save("garden_gate", g)


def kaiu():
    for v in range(3):                                                         # Crab work: squared timbers, iron and stone
        g, rnd = G(), random.Random(v + 91)
        for i in range(4):
            g.box((rnd.uniform(-.05, .05), .1, .2 + i * .36), (3.04, .42, .34), "plankdark", s=1.2)
        for x in (-1.15, 1.15):
            g.box((x, .1, .92), (.3, .56, 1.84), "plank", s=1.)
            for z in (.3, 1.0, 1.6):
                g.box((x, .1, z), (.34, .6, .08), "iron")
            g.box((x, .78, .6), (.2, .2, 1.7), "plankdark", pitch=.7)
        for i in range(5):
            r = rnd.uniform(.22, .36)
            g.blob((-1.2 + i * .6, -.42 + rnd.uniform(-.1, .1), r * .5), (r * 1.15, r, r * .85), "rockgrey", v * 6 + i, .16, 7, 4, .1, .8, i)
        if v == 0:
            for i in range(5):
                x = -.8 + i * .4
                g.cyl((x, .0, 1.4), (x, -.5, 2.0), .06, .005, "iron", n=6)
        elif v == 1:
            shield(g, -.4, -.72, "crab")
            shield(g, .4, -.72, "crab")
        else:
            g.notice(0, -.13, .6, .56, .7)
        save("kaiu_" + "abc"[v], g)


# ------------------------------------------------------------------------------------------------ the Lion camp
def camp():
    for v, big in enumerate((False, True)):                                    # A-frame tent, or the officer's round-topped one
        g = G()
        w, d, h = ((1.35, 1.5, 1.75), (1.8, 1.8, 2.15))[big]
        n = 8
        for s in (-1, 1):
            for i in range(n):
                y0, y1 = -d + 2 * d * i / n, -d + 2 * d * (i + 1) / n
                sag = lambda y: .07 * sin((y + d) * 4)
                p = [(s * w, y0, 0), (s * w, y1, 0), (s * .03, y1, h + sag(y1)), (s * .03, y0, h + sag(y0))]
                uv = [(i / n * 2, 0), ((i + 1) / n * 2, 0), ((i + 1) / n * 2, 1), (i / n * 2, 1)]
                m = "maku_lion" if big and i in (0, 7) else ("hide" if not big and i % 4 == 3 else "canvas")
                uv = [(.02, .3), (.1, .3), (.1, .4), (.02, .4)] if m == "maku_lion" else uv
                g.q(p if s > 0 else p[::-1], uv if s > 0 else uv[::-1], m)
                q = [(x - s * .03, y, z - .02) for x, y, z in p]
                g.q(q[::-1] if s > 0 else q, uv[::-1] if s > 0 else uv, "canvas")
        for y, f in ((-d, 1), (d, -1)):                                        # the front stands open, the back is closed
            for s in (-1, 1):
                a, b, c = (s * w, y, 0), (s * (.42 if f > 0 else .0), y, 0), (0, y, h)
                mid = tuple((np.array(a) + c) / 2)
                p = (a, b, c, mid) if (s < 0) == (f > 0) else (mid, c, b, a)
                g.q(p, [(0, 0), (.6, 0), (.5, 1), (.2, .5)] if (s < 0) == (f > 0) else [(.2, .5), (.5, 1), (.6, 0), (0, 0)], "canvas")
                p2 = [tuple(np.array(t) + (0, .02 * f, 0)) for t in p][::-1]
                g.q(p2, [(0, 0), (.5, 0), (.5, .5), (0, .5)], "canvas")
            g.cyl((0, y, 0), (0, y, h + .22), .05, .04, "plankdark", "gold", 7)
        g.cyl((0, -d - .1, h), (0, d + .1, h), .045, .045, "plankdark", n=7)
        for s in (-1, 1):
            for y in (-d, 0, d):
                g.rope([(s * w * .8, y, h * .22), (s * (w + .35), y * 1.08, .02)], .014)
                g.cyl((s * (w + .35), y * 1.08, 0), (s * (w + .4), y * 1.08, .16), .03, .02, "plankdark", n=5)
        g.box((0, .2, .06), (w * 1.1, d * 1.1, .1), "straw", s=.7)
        save("camp_tent_" + "ab"[v], g)
    g = G()                                                                    # the tall banner
    g.cyl((0, 0, 0), (0, 0, 3.6), .055, .045, "lacquer", "gold", 8)
    g.cyl((-.04, 0, 3.45), (.78, 0, 3.45), .03, .03, "lacquer", n=6)
    g.cloth(.05, .75, 0, .95, 3.42, "flag_lion", .05, 5)
    for i in range(5):
        a = i * 2 * pi / 5
        g.blob((cos(a) * .22, sin(a) * .22, .08), (.16, .14, .12), "rock", i, .15, 7, 4)
    save("camp_banner", g)
    g = G()                                                                    # spear rack
    for x in (-.8, .8):
        g.box((x, 0, .55), (.08, .5, 1.1), "plankdark")
    for z in (.42, 1.02):
        g.box((0, 0, z), (1.8, .08, .08), "plankdark")
    for i in range(7):
        x = -.66 + i * .22
        g.cyl((x, -.22, .03), (x + .02, .1, 2.05), .022, .022, "lacquer", n=6)
        g.cyl((x + .02, .1, 2.05), (x + .025, .13, 2.32), .04, .003, "iron", n=5)
    save("camp_rack", g)
    g = G()                                                                    # the war drum
    g.cyl((0, -.42, .95), (0, .42, .95), .5, .5, "lacquer", "canvas", 16, .08, 4)
    for y in (-.4, .4):
        for i in range(12):
            a = 2 * pi * i / 12
            g.blob((cos(a) * .5, y, .95 + sin(a) * .5), (.035, .035, .035), "gold", i, 0, 6, 4)
    for x in (-.5, .5):
        g.box((x, 0, .5), (.12, .7, 1.0), "plankdark")
    g.box((0, 0, .2), (1.2, .5, .1), "plankdark")
    save("camp_drum", g)
    g = G()                                                                    # fire pit with a pot (the flame is kaiu_brazier_flame)
    for i in range(9):
        a = 2 * pi * i / 9
        g.blob((cos(a) * .5, sin(a) * .5, .09), (.17, .15, .14), "rockgrey", i, .15, 7, 4, yaw=a)
    for a in (0.2, 1.3, 2.4):
        g.cyl((-cos(a) * .4, -sin(a) * .4, .08), (cos(a) * .4, sin(a) * .4, .15), .07, .06, "char", "ember", 7)
    for a in (.5, 2.6, 4.7):
        g.cyl((cos(a) * .72, sin(a) * .72, 0), (0, 0, 1.5), .03, .03, "bark", n=6)
    g.cyl((0, 0, 1.42), (0, 0, .98), .012, .012, "iron", n=5)
    g.cyl((0, 0, .62), (0, 0, .96), .17, .24, "iron", "iron", 12, .05, 3)
    save("camp_fire", g)
    g = G()                                                                    # stores under a lion cloth
    g.box((-.5, .1, .4), (.8, .8, .8), "crate", yaw=.1, fit=True)
    g.box((.42, .16, .34), (.68, .68, .68), "crate", yaw=-.2, fit=True)
    g.box((-.1, .2, 1.04), (.62, .5, .5), "crate", yaw=.3, fit=True)
    for i, x in enumerate((-.7, .0, .62)):
        g.blob((x, -.56, .22), (.32, .26, .25), "canvas", i, .08, flat=.1, s=2)
    g.cyl((1.02, -.2, 0), (1.02, -.2, .82), .27, .27, "barrel", "lid", 12, .05, 4)
    save("camp_stores", g)
    g = G()                                                                    # straw practice man and logs to sit on
    g.cyl((0, 0, 0), (0, 0, 1.7), .06, .05, "plankdark", n=7)
    g.cyl((-.55, 0, 1.2), (.55, 0, 1.2), .07, .07, "straw", n=8)
    g.cyl((0, 0, .7), (0, 0, 1.4), .2, .22, "straw", "straw", 10, .04, 3)
    g.blob((0, 0, 1.62), (.16, .16, .19), "straw", 3, .05, 9, 6)
    save("camp_dummy", g)
    g = G()
    g.cyl((-.8, 0, .2), (.8, 0, .2), .2, .18, "bark", "logend", 10)
    save("camp_log", g)


def main():
    textures()
    crates(), barrels(), carts(), fence(), logs(), logs("burnt", "char"), rocks(), rocks("snowrocks", "rockgrey", True), snow(), boats()
    spikes(), spikes("spikeslion", "lion"), spikes("spikescrane", "crane"), rope(), kaiu(), camp(), garden_gate()
    for c in ("crane", "scorpion", "imperial", "unicorn", "dragon", "phoenix"):
        curtain(c)
    (ENV / "tex").mkdir(exist_ok=True)
    keep = set()
    for p in sorted(WORK.glob("rb_*.*")):
        if p.stem[3:] in {n for n, *_ in DONE}:
            shutil.copyfile(p, ENV / p.name)
            keep |= {t for t in MATS.values() if p.suffix == ".pm" and '"tex/%s"' % t[0] in p.read_text()}
    for t, _ in keep:
        im = Image.open(WORK / "tex" / t)
        im.save(ENV / "tex" / t, optimize=True)
    for n, f, a, b in DONE:
        print("%-22s %5d quads  %s %s" % (n, f, a, b))
    print(len(DONE), "models,", len(keep), "textures")


if __name__ == "__main__":
    main()
