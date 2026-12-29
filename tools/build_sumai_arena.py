"""The tournament ground of the Ikoma Grand Sumai (user 2026-12-23: "way up the quality of the new wrestling game").
Lion castle behind, stands on three sides, a clay mound under a hanging shrine roof, big drums, a desk for the two
commentators, cushions and confetti. RokuganSumai.sk places the people. Writes resource/native_environment/sumai_*.

../venv/Scripts/python -X utf8 -E tools/build_sumai_arena.py      (needs _art/sources/environment3d, like build_mini3d.py)
Units: x east, y north (away from the camera), z up; the middle of the ring is 0, 0."""
from math import cos, pi, sin
import shutil

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import build_mini3d as m
from build_mini3d import CLOTHS, ENV, Geometry, WORK, banner, box, castle, cloth, cloud, disc, export, ground, lathe, roof, save, straw, tint

TOP, RAD, HALF = .55, 2.3, 2.95                      # RokuganSumai.sk: TOP
TIERS = [(5.3, .35), (6.45, .85), (7.6, 1.35), (8.75, 1.85)]       # (front edge, height) of each step of the stands
OUT = []


def pictures():
    m.light(); m.pictures()
    save("s_clay", tint(41, (206, 158, 104), (236, 196, 140), 9, 512, 5))
    save("s_side", tint(42, (150, 98, 60), (190, 132, 84), 7, 512, 6))
    im = np.array((226, 184, 84), float)[None, None] * np.ones((128, 256, 3))
    yy, xx = np.mgrid[0:128, 0:256]
    im *= (.74 + .34 * (.5 + .5 * np.sin((xx + yy * .8) * .55)))[..., None]
    im[:, (xx[0] % 64) < 8] = (206, 36, 36)
    save("s_rope", im)
    save("s_plank", m.wood(43, (206, 146, 84)))
    # the crest of the hall: a lion's face on gold
    b = Image.new("RGB", (512, 512), (232, 164, 30))
    d = ImageDraw.Draw(b)
    for i in range(24):
        a, k = 2 * pi * i / 24, 2 * pi * (i + .5) / 24
        r = 232 if i % 2 else 206
        d.polygon([(256 + 130 * cos(a - .13), 256 + 130 * sin(a - .13)), (256 + r * cos(k - .13), 256 + r * sin(k - .13)),
                   (256 + 130 * cos(a + .26), 256 + 130 * sin(a + .26))], fill=(196, 38, 40))
    d.ellipse((116, 116, 396, 396), fill=(255, 232, 150)); d.ellipse((132, 132, 380, 380), fill=(250, 196, 52))
    for s in (-1, 1):
        d.ellipse((256 + s * 62 - 24, 200, 256 + s * 62 + 24, 240), fill=(52, 24, 20))
        d.ellipse((256 + s * 62 - 8, 208, 256 + s * 62 + 8, 226), fill=(255, 250, 230))
        d.line((256 + s * 24, 176, 256 + s * 100, 190), fill=(120, 40, 24), width=14)
    d.polygon([(222, 262), (290, 262), (256, 300)], fill=(120, 40, 24))
    d.arc((196, 262, 256, 340), 10, 170, fill=(120, 40, 24), width=10); d.arc((256, 262, 316, 340), 10, 170, fill=(120, 40, 24), width=10)
    save("s_crest", b)
    # a drum skin with the crest's comma swirl
    b = Image.new("RGB", (256, 256), (250, 240, 214)); d = ImageDraw.Draw(b)
    for i in range(3):
        a = 2 * pi * i / 3
        x, y = 128 + 44 * cos(a), 128 + 44 * sin(a)
        d.ellipse((x - 32, y - 32, x + 32, y + 32), fill=(196, 38, 40))
        d.arc((44, 44, 212, 212), a * 57.3 - 20, a * 57.3 + 76, fill=(196, 38, 40), width=18)
    d.ellipse((4, 4, 252, 252), outline=(60, 36, 28), width=10)
    save("s_skin", b)
    for k, c in {"s_blue": (52, 118, 206), "s_green": (62, 160, 84), "s_violet": (142, 70, 186)}.items():
        save(k, tint(len(k) + 50, tuple(int(v * .88) for v in c), c, 5, 128, 2))
    save("s_blossom", tint(47, (246, 150, 186), (255, 214, 228), 20, 256, 10))
    w = Image.new("RGB", (512, 128), (255, 250, 236)); d = ImageDraw.Draw(w)          # bunting: a row of pennants on a cord
    for i in range(8):
        d.rectangle((i * 64, 0, i * 64 + 64, 128), fill=((206, 36, 36), (250, 196, 52), (250, 246, 236), (52, 118, 206))[i % 4])
    save("s_bunting", w)


MATS = {"gold": .35, "lacquer": .35, "black": .4}


def put(name, g):
    export("sumai_" + name, g, {k: ("mini_%s.png" % k, MATS.get(k, .9)) for k in dict.fromkeys(g.materials)})
    OUT.append("sumai_" + name)


def ring():
    g = Geometry()
    b = HALF + .5                                    # a clay mound: sloping sides, a wooden step in front
    P = [(-b, -b, 0), (b, -b, 0), (b, b, 0), (-b, b, 0)]
    Q = [(-HALF, -HALF, TOP), (HALF, -HALF, TOP), (HALF, HALF, TOP), (-HALF, HALF, TOP)]
    for i in range(4):
        j = (i + 1) % 4
        g.quad([P[i], P[j], Q[j], Q[i]], [(0, 0), (3, 0), (2.7, .4), (.3, .4)], "s_side")
    ground(g, -HALF, HALF, -HALF, HALF, "s_clay", z=TOP, s=3., cell=1.)
    for q in range(4):                               # the straw line along the edge of the mound
        for i in range(12):
            t0, t1 = -HALF + 2 * HALF * (i + .04) / 12, -HALF + 2 * HALF * (i + .96) / 12
            e = HALF - .10
            x0, x1, y0, y1 = [(t0, t1, -e - .08, -e + .08), (t0, t1, e - .08, e + .08), (-e - .08, -e + .08, t0, t1), (e - .08, e + .08, t0, t1)][q]
            box(g, x0, x1, y0, y1, TOP, TOP + .07, "s_rope")
    n, r = 32, .095
    for i in range(n):                               # the ring: 32 straw bolsters with red ties
        a0, a1 = 2 * pi * (i + .03) / n, 2 * pi * (i + .97) / n
        for j in range(8):
            b0, b1 = 2 * pi * j / 8, 2 * pi * (j + 1) / 8
            p = lambda a, b: ((RAD + r * cos(b)) * cos(a), (RAD + r * cos(b)) * sin(a), TOP + .035 + r * sin(b))
            g.quad([p(a0, b0), p(a0, b1), p(a1, b1), p(a1, b0)][::-1], [(0, j / 8), (0, (j + 1) / 8), (1, (j + 1) / 8), (1, j / 8)][::-1], "s_rope")
    for x in (-.55, .55):
        box(g, x - .035, x + .035, -.45, .45, TOP, TOP + .008, "white")
    for x in (-1, 1):                                # steps up to the ring, east and west
        for i in range(2):
            box(g, *sorted((x * (b + .55 - i * .3), x * (b - .5))), -.7, .7, 0, TOP * (i + 1) / 3, "s_plank")
    put("dohyo", g)


def canopy():
    """the hanging roof with its four great tassels: white, blue, red and black, a corner each"""
    g = Geometry()
    z = 4.7
    roof(g, -2.7, 2.7, -2.7, 2.7, z, 1.5, .55)
    for a, b, c, d in ((-3.1, 3.1, -3.12, -3.0), (-3.1, 3.1, 3.0, 3.12), (-3.12, -3.0, -3.1, 3.1), (3.0, 3.12, -3.1, 3.1)):
        box(g, a, b, c, d, z - .5, z - .12, "cloth_red", bottom=True)
        box(g, a, b, c, d, z - .16, z - .08, "gold", bottom=True)
    for (x, y), k in zip(((-3., -3.), (3., -3.), (3., 3.), (-3., 3.)), ("crimson", "white", "s_blue", "black")):
        lathe(g, [(.05, .0), (.05, .55)], "gold", 8, (x, y, z - 1.05))
        lathe(g, [(.17, -.95), (.20, -.55), (.17, -.1), (.08, .06), (.03, .12)], k, 12, (x, y, z - 1.0))
    put("roof", g)


def stands():
    g = Geometry()
    ground(g, -40, 40, -14, 24, "track", s=6., cell=8.)
    ground(g, -4.9, 4.9, -4.9, 4.9, "cloth_red", z=.02, s=9.8, cell=9.8)
    depth, cols = 1.15, ("crimson", "s_blue", "s_violet", "s_green")
    for i, (y, z) in enumerate(TIERS):
        w = 10.6
        box(g, -w, w, y, y + depth + .02, 0, z, "s_plank", s=2.)                     # the north stand
        box(g, -w, w, y - .03, y, z - .14, z - .02, "gold")
        for k in range(17):
            x = -9.6 + k * 1.2
            box(g, x - .30, x + .30, y + .30, y + .90, z, z + .07, cols[(k + i) % 4])
        if i < 3:
            for s in (-1, 1):                                                       # the side stands, turned to the ring
                x0, x1 = sorted((s * (y + 1.5), s * (y + 1.5 + depth + .02)))
                box(g, x0, x1, -3.6, 4.6, 0, z, "s_plank", s=2.)
                for k in range(6):
                    c = -2.9 + k * 1.3
                    a, b = sorted((s * (y + 1.8), s * (y + 2.4)))
                    box(g, a, b, c - .30, c + .30, z, z + .07, cols[(k + i + 1) % 4])
    y = TIERS[-1][0] + depth                                                        # a red gallery behind the last row
    box(g, -11, 11, y, y + .2, 0, 3.4, "plaster", s=3.)
    for x in range(-11, 12, 2):
        box(g, x - .13, x + .13, y - .10, y, 0, 5.3, "lacquer")
        lathe(g, [(.10, 0), (.24, .10), (.29, .30), (.24, .50), (.10, .60)], "lantern", 12, (x + 1., y - .35, 4.05))
        box(g, x + .98, x + 1.02, y - .37, y - .33, 4.6, 5.2, "dark")
        if x % 4 == 1 or x % 4 == -3:
            for s, q in ((-1, 0), (1, 0)):
                pass
    for i in range(10):
        x = -10 + i * 2
        if i % 3 != 1:
            g.quad([(x - .62, y - .02, 1.98), (x + .62, y - .02, 1.98), (x + .62, y - .02, 3.4), (x - .62, y - .02, 3.4)],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], "cloth_lion" if i % 2 else "cloth_red")
    box(g, -11.2, 11.2, y - .15, y + .25, 5.2, 5.45, "lacquer")
    roof(g, -11, 11, y - .6, y + 1.2, 5.45, 1.0, .5, inset=.05)
    box(g, -2.3, 2.3, y - .75, y - .62, 5.9, 7.9, "lacquer")                        # the great crest over the gallery
    disc(g, .92, "s_crest", (0, y - .80, 6.9), 24)
    for s in (-1, 1):
        g.quad([(s * 1.62 - .6, y - .77, 6.1), (s * 1.62 + .6, y - .77, 6.1), (s * 1.62 + .6, y - .77, 7.7), (s * 1.62 - .6, y - .77, 7.7)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], "cloth_lion")
    for k in range(2):                                                             # bunting from the gallery to the side poles
        for s in (-1, 1):
            for i in range(9):
                t0, t1 = i / 9, (i + 1) / 9
                p = lambda t: (s * (2.4 + 9.2 * t), y - .8 - 10. * t * (.55 + .3 * k), 7.4 - 2.2 * t - 1.6 * t * (1 - t) - .8 * k)
                (a, b, c), (d, e, f) = p(t0), p(t1)
                for w in range(3):
                    u0, u1 = w / 3, (w + 1) / 3
                    l = lambda u: (a + (d - a) * u, b + (e - b) * u, c + (f - c) * u)
                    q0, q1, qm = l(u0 + .04), l(u1 - .04), l((u0 + u1) / 2)
                    mat = ("crimson", "gold", "s_blue", "white", "s_green")[(i * 3 + w) % 5]
                    tip = (qm[0], qm[1], qm[2] - .42)
                    for order in (1, -1):
                        q = [q0, (tip[0] - .01, tip[1], tip[2]), (tip[0] + .01, tip[1], tip[2]), q1][::order]
                        g.quad(q, [(0, 0), (.5, 1), (.5, 1), (1, 0)][::order], mat)
    for x in (-12.6, -9.9, 9.9, 12.6):
        banner(g, x - .4, 3.2 if abs(x) > 11 else 11.4, 1.8, 4.4, "cloth_lion" if abs(x) > 11 else "cloth_red", 1.1, "lacquer")
    castle(g, 22, "lion")
    put("grounds", g)


def drum():
    g = Geometry()                                   # an o-daiko on its cradle, skin to the camera
    lathe(g, [(.62, -.62), (.80, -.3), (.86, 0), (.80, .3), (.62, .62)], "lacquer", 20, (0, 0, 1.55), axis="y")
    for y in (-.60, .56):
        lathe(g, [(.66, y), (.66, y + .05)], "gold", 20, (0, 0, 1.55), axis="y")
    disc(g, .63, "s_skin", (0, -.625, 1.55), 24); disc(g, .63, "s_skin", (0, .625, 1.55), 24, "+y")
    for x in (-.62, .62):
        for y in (-.42, .42):
            box(g, x - .07, x + .07, y - .07, y + .07, 0, 1.25, "black")
    box(g, -.8, .8, -.5, -.36, .55, .68, "black"); box(g, -.8, .8, .36, .5, .55, .68, "black")
    put("drum", g)


def desk():
    g = Geometry()                                   # the desk of Ikoma Kenmaro and Matsu Oboro
    box(g, -1.25, 1.25, -.30, .30, 0, .62, "lacquer")
    box(g, -1.32, 1.32, -.36, .36, .62, .68, "gold")
    g.quad([(-1.2, -.31, .05), (1.2, -.31, .05), (1.2, -.31, .60), (-1.2, -.31, .60)], [(0, .3), (4, .3), (4, .7), (0, .7)], "cloth_lion")
    for x in (-.85, .35):                            # two scrolls, a brush pot
        box(g, x, x + .5, -.12, .12, .68, .70, "paper")
    lathe(g, [(.05, 0), (.07, .02), (.07, .16)], "s_blue", 10, (.02, 0, .68))
    put("desk", g)


def grit():
    """A chipped flake of ring clay. Coordinates in millimetres, Y up."""
    from borders.mesh import Mesh, smdl, pm
    rim = [(-14, 0, -3), (-6, 2, -10), (5, 1, -8), (15, -1, 0),
           (7, 0, 8), (-2, 1, 10), (-11, -2, 6)]
    points = np.array(rim + [(-3, 7, -1), (2, -5, 1)], float) / 1000
    faces = []
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        faces.extend([(7, j, i), (8, i, j)])
    mesh = Mesh()
    uv = .5 + points[:, (0, 2)] * 19
    for face in faces:
        tri = list(face)
        a, b, c = points[tri]
        assert np.dot(a, np.cross(b - a, c - a)) > 0
        mesh.tris("s_side", points[tri], [(0, 1, 2)], uv[tri])
    name = "sumai_grit"
    data, lo, hi = smdl(mesh, ["s_side"])
    (WORK / (name + ".mdl")).write_bytes(data)
    (WORK / (name + ".pm")).write_bytes(pm(name, lo, hi, [("s_side", .96, "mini_s_side.png")]).encode())
    OUT.append(name)


def bits():
    for k, c in enumerate(("crimson", "s_blue", "s_violet")):
        g = Geometry(); box(g, -.22, .22, -.22, .22, -.05, .05, c, bottom=True)
        box(g, -.04, .04, -.04, .04, -.055, .055, "gold", bottom=True); put("cushion_%d" % k, g)
    for k, c in enumerate(("crimson", "gold", "s_blossom", "white")):
        g = Geometry(); box(g, -.045, .045, -.028, .028, -.004, .004, c, bottom=True); put("conf_%d" % k, g)
    grit()
    g = Geometry(); box(g, -.014, .014, -.014, .014, -.014, .014, "white", bottom=True); put("salt", g)
    g = Geometry()                                   # the referee's war fan
    box(g, -.02, .02, -.018, .018, -.10, .24, "black", bottom=True)
    lathe(g, [(.03, -.02), (.16, .06), (.19, .16), (.13, .28), (.03, .30)], "gold", 14, (0, 0, .22)); put("fan", g)


if __name__ == "__main__":
    pictures(); ring(); canopy(); stands(); drum(); desk(); bits()
    (ENV / "tex").mkdir(exist_ok=True)
    total, used = 0, set()
    for n in OUT:
        for ext in (".pm", ".mdl"):
            shutil.copyfile(WORK / (n + ext), ENV / (n + ext)); total += (ENV / (n + ext)).stat().st_size
    for p in sorted((WORK / "tex").glob("mini_s_*.png")):
        shutil.copyfile(p, ENV / "tex" / p.name); total += p.stat().st_size
    print("%d models, %.1f MB" % (len(OUT), total / 1e6))
