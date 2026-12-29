"""The pieces of Sayo's kitchen (user 2026-12-23: "cooking mama inspired"; "oh hell yeah and harder inns later"). RokuganCooking.sk
uses them on the mini-games' 3D stage. Writes resource/native_environment/mini_cook_*.pm/.mdl and tex/mini_cook_*.png.

../venv/Scripts/python -X utf8 -E tools/build_cooking3d.py            (needs _art/sources, like build_mini3d.py)
Units: x east, y north (away from the camera), z up, one unit = one metre in the game."""
from math import cos, pi, sin
import shutil

import numpy as np
from PIL import Image, ImageDraw

import build_mini3d as B

box, disc, ground, G = B.box, B.disc, B.ground, B.Geometry
SM = "_sm"                                                                 # (materials with this ending get smooth normals)


def put(name, g):
    keys = list(dict.fromkeys(g.materials))
    maps = {k: B.mats(k[:-len(SM)])[k[:-len(SM)]] if k.endswith(SM) else B.mats(k)[k] for k in keys}
    B.export("mini_" + name, g, maps, smooth_materials=tuple(k for k in keys if k.endswith(SM)))
    B.MADE.append(name)


def lathe(g, profile, m, n=16, at=(0., 0., 0.), axis="z", uv=1.):
    """B.lathe, rounded: the profile runs in a smooth curve between its sharp corners"""
    q = [np.array((max(r, 1e-3), h), float) for r, h in profile]
    size = max(max(abs(p[0]) for p in q), .02)
    cut = [0]
    for i in range(1, len(q) - 1):
        a, b = q[i] - q[i - 1], q[i + 1] - q[i]
        if np.dot(a, b) < .62 * np.linalg.norm(a) * np.linalg.norm(b) and len(q) < 9 and min(np.linalg.norm(a), np.linalg.norm(b)) < .30 * size:
            cut.append(i)
    cut.append(len(q) - 1)
    n = max(n, 26 if size > .09 else 18 if size > .03 else n)
    for k in range(len(cut) - 1):
        run = q[cut[k]:cut[k + 1] + 1]
        if len(run) > 2:                                                   # Catmull-Rom through the points
            ext, out = [2 * run[0] - run[1]] + run + [2 * run[-1] - run[-2]], []
            for i in range(1, len(ext) - 2):
                p0, p1, p2, p3 = ext[i - 1:i + 3]
                for t in (0, 1 / 3, 2 / 3):
                    out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
            run = out + [run[-1]]
        e = 3e-5 * k                                                       # (so that two runs do not weld at their corner)
        B.lathe(g, [(max(float(r), 1e-3) + e, float(h)) for r, h in run], m + SM, n, at, axis, uv)


flat = lambda c: Image.new("RGB", (32, 32), c)


def pictures():
    S = lambda n, im: B.save("cook_" + n, im)
    S("board", B.wood(31, (232, 190, 128)))
    S("counter", B.wood(33, (164, 88, 48)))
    S("iron", B.tint(32, (58, 60, 74), (92, 96, 114), 6, 256, 2))
    S("daikon", B.tint(34, (244, 246, 234), (255, 255, 250), 5, 128, 1))
    S("leaf", B.tint(35, (60, 152, 56), (128, 206, 84), 6, 128, 3))
    S("carrot", B.tint(36, (240, 118, 30), (255, 154, 54), 5, 128, 2))
    S("ginseng", B.tint(37, (226, 184, 116), (246, 214, 152), 5, 128, 3))
    S("tofu", B.tint(38, (250, 244, 222), (255, 252, 240), 4, 128, 1))
    S("mushroom", B.tint(39, (150, 88, 48), (196, 128, 78), 4, 128, 3))
    S("prawn", B.tint(40, (250, 120, 78), (255, 172, 130), 9, 128, 2))
    S("mochi", B.tint(41, (252, 250, 246), (255, 255, 255), 4, 128, 1))
    S("miso", B.tint(42, (206, 142, 62), (236, 182, 96), 5, 256, 2))
    S("broth", B.tint(43, (240, 178, 74), (255, 214, 120), 5, 256, 2))
    S("water", B.tint(44, (132, 206, 236), (188, 236, 250), 5, 256, 2))
    S("red", B.tint(45, (214, 52, 34), (246, 96, 58), 5, 256, 2))
    S("honey", flat((250, 172, 34)))
    S("ember", B.tint(46, (150, 26, 12), (255, 150, 40), 14, 256, 8))
    S("flame", flat((255, 186, 60)))
    S("flame2", flat((255, 244, 170)))
    S("steam", flat((255, 255, 255)))
    S("rice", B.tint(47, (244, 242, 232), (255, 255, 255), 30, 128, 6))
    S("nori", flat((30, 58, 44)))
    # a fish's side: raw silver-blue, golden with grill lines, black
    yy, xx = np.mgrid[0:128, 0:256]
    scale = (.92 + .08 * np.cos(xx * .55) * np.cos(yy * .55))[..., None]
    k = np.clip((yy - 20) / 88., 0, 1)[..., None]
    raw = (np.array((244, 248, 250)) * (1 - k) + np.array((92, 142, 186)) * k) * scale
    done = (np.array((252, 214, 134)) * (1 - k) + np.array((206, 124, 48)) * k) * scale
    burnt = (np.array((96, 66, 48)) * (1 - k) + np.array((38, 30, 30)) * k) * scale
    bars = ((xx + yy // 2) % 36 < 8)[..., None]
    S("fish_raw", raw)
    S("fish_done", np.where(bars, done * .55, done))
    S("fish_burnt", np.where(bars, burnt * .5, burnt))
    bowl = Image.new("RGB", (256, 64), (28, 74, 158))
    d = ImageDraw.Draw(bowl)
    for x in range(0, 256, 32):
        d.arc((x, 14, x + 32, 46), 180, 360, fill=(250, 250, 246), width=5)
        d.arc((x + 8, 22, x + 24, 38), 180, 360, fill=(250, 250, 246), width=4)
    d.rectangle((0, 0, 256, 6), fill=(250, 250, 246)); d.rectangle((0, 56, 256, 64), fill=(250, 250, 246))
    S("bowl", bowl)


def noren():
    """three cloths across, a picture for each inn: a wave, a five-petalled flower, a rice cake on its leaf, a volcano at dawn"""
    for inn, ground_, ink, wall in (("docks", (26, 86, 168), (250, 250, 246), (236, 240, 240)), ("flowers", (196, 60, 116), (255, 240, 246), (252, 236, 232)),
                                    ("lion", (236, 170, 42), (120, 46, 20), (250, 240, 214)), ("oracle", (176, 34, 36), (255, 214, 110), (246, 226, 212))):
        im = Image.new("RGB", (768, 384), ground_)
        d = ImageDraw.Draw(im)
        if inn == "docks":
            for k in range(6):
                for r in (70, 50, 30):
                    d.arc((k * 140 - 40 - r, 250 - r, k * 140 - 40 + r, 250 + r), 180, 360, fill=ink, width=9)
            d.ellipse((560, 50, 650, 140), fill=(250, 190, 70))
        elif inn == "flowers":
            for cx, cy, r in ((130, 150, 62), (390, 200, 84), (650, 140, 62)):
                for t in range(5):
                    x, y = cx + r * .72 * cos(t * 2 * pi / 5 - pi / 2), cy + r * .72 * sin(t * 2 * pi / 5 - pi / 2)
                    d.ellipse((x - r * .5, y - r * .5, x + r * .5, y + r * .5), fill=ink)
                d.ellipse((cx - r * .28, cy - r * .28, cx + r * .28, cy + r * .28), fill=(250, 200, 70))
        elif inn == "lion":
            for cx in (130, 390, 650):
                d.ellipse((cx - 95, 205, cx + 95, 275), fill=(74, 140, 60))
                d.pieslice((cx - 72, 120, cx + 72, 300), 180, 360, fill=(255, 252, 244), outline=ink, width=8)
        else:
            d.polygon([(150, 384), (330, 130), (440, 130), (620, 384)], fill=(70, 24, 34))
            d.polygon([(330, 130), (350, 210), (385, 170), (415, 230), (440, 130)], fill=ink)
            d.ellipse((335, 30, 435, 130), fill=ink)
        d.rectangle((0, 0, 768, 16), fill=ink)
        B.save("cook_noren_" + inn, im)
        B.save("cook_wall_" + inn, B.tint(60 + len(inn), tuple(int(c * .93) for c in wall), wall, 5, 256, 2))
    B.save("cook_plank", B.wood(35, (188, 118, 66)))


def fish(g, m, s=1., z=0.):
    """a fish on its side along x, s long"""
    m += SM
    n, prof = 20, [(-.5, .02), (-.42, .075), (-.25, .13), (0., .145), (.2, .10), (.34, .045), (.40, .035)]
    for i in range(n):
        a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
        for k in range(len(prof) - 1):
            (x0, r0), (x1, r1) = prof[k], prof[k + 1]
            P = lambda x, r, t: (x * s, r * s * cos(t), z + (.055 + r * .38 * sin(t)) * s)
            V = lambda t: .5 + .46 * cos(t)
            g.quad([P(x0, r0, a), P(x0, r0, b), P(x1, r1, b), P(x1, r1, a)][::-1],
                   [((x0 + .5), V(a)), ((x0 + .5), V(b)), ((x1 + .5), V(b)), ((x1 + .5), V(a))][::-1], m)
    for f in (1, -1):
        q = [(.38 * s, -.01, z + .05 * s), (.52 * s, -.12 * s, z + .05 * s), (.47 * s, 0, z + .05 * s), (.52 * s, .12 * s, z + .05 * s)]
        g.quad(q if f > 0 else q[::-1], [(0, 0), (1, 0), (1, 1), (0, 1)], m)
    lathe(g, [(.016 * s, 0), (.012 * s, .006), (.001, .008)], "black", 8, (-.40 * s, -.02 * s, z + .072 * s))


def stick(g, x0, x1, y, z, m="straw", r=.008):
    lathe(g, [(r, x0), (r, x1), (.001, x1 + .03)], m, 6, (0, y, z), "x")


def one(name, *fs):
    g = G()
    for f in fs:
        f(g)
    put("cook_" + name, g)


b = lambda x0, x1, y0, y1, z0, z1, m, t=None, s=1.: (lambda g: box(g, x0, x1, y0, y1, z0, z1, m, t, s=s, bottom=True))
l = lambda pr, m, at=(0, 0, 0), ax="z", n=18, uv=1.: (lambda g: lathe(g, pr, m, n, at, ax, uv))
C = lambda k: "cook_" + k


def kitchen():
    g = G()                                                                # the long counter, top at .42 (Sayo kneels behind it)
    box(g, -1.7, 1.7, -.52, .52, .36, .42, C("counter"), s=1.2, bottom=True)
    box(g, -1.6, 1.6, -.44, .44, 0, .36, "dark", s=1.2)
    box(g, -1.72, 1.72, -.535, -.515, .355, .425, "gold")
    for x in (-1.05, 0, 1.05):
        box(g, x - .42, x + .42, -.455, -.44, .06, .32, C("board"), s=.8)
    put("cook_counter", g)
    for inn, pots in (("docks", ("ring_water", "gold", "crimson")), ("flowers", ("jade", "crimson", "gold")), ("lion", ("gold", "wood", "jade")), ("oracle", ("crimson", "black", "gold"))):
        g = G()                                                            # the inn's kitchen wall, close behind the cook
        for i in range(-13, 13):                                            # plank floor
            box(g, i * .42, i * .42 + .405, -1.6, 2.25, 0, .012, C("plank"), s=1.4)
        box(g, -5.4, 5.4, 2.25, 2.4, 0, .95, C("counter"), s=1.2)
        box(g, -5.4, 5.4, 2.25, 2.4, .95, 2.75, C("wall_" + inn), s=2.2)
        box(g, -5.5, 5.5, 2.18, 2.42, 2.68, 2.90, "dark")
        box(g, -5.4, 5.4, 2.20, 2.25, .93, 1.0, "dark", bottom=True)
        for x in (-5.3, -4.1, -1.35, 1.35, 4.1, 5.3):
            box(g, x - .09, x + .09, 2.16, 2.42, 0, 2.75, "dark")
        for k in range(3):                                                 # the split curtain
            x0 = -1.16 + k * .78
            q = [(x0, 2.17, 1.42), (x0 + .74, 2.17, 1.42), (x0 + .74, 2.17, 2.55), (x0, 2.17, 2.55)]
            g.quad(q, [(k / 3, 0), ((k + 1) / 3, 0), ((k + 1) / 3, 1), (k / 3, 1)], C("noren_" + inn))
        box(g, -1.3, 1.3, 2.15, 2.18, 2.55, 2.59, "wood")
        for s_ in (-1, 1):
            x = s_ * 2.7
            for z in (1.12, 1.72):
                box(g, x - 1.1, x + 1.1, 1.93, 2.25, z, z + .05, "wood", bottom=True)
            for k in range(6):
                m, X = pots[(k * 2 + (s_ > 0)) % 3], x - .92 + k * .37
                r = .9 + .25 * ((k * 5) % 3)
                lathe(g, [(.05 * r, 0), (.10 * r, .05 * r), (.11 * r, .15 * r), (.06 * r, .21 * r), (.075 * r, .24 * r)], m, 12, (X, 2.08, 1.17))
                if k % 2:
                    for j in range(3):
                        lathe(g, [(.05, 0), (.10, .055), (.095, .055)], C("bowl"), 12, (X, 2.08, 1.77 + j * .035))
                else:
                    lathe(g, [(.09, 0), (.11, .09), (.10, .17), (.001, .18)], C("board"), 12, (X, 2.08, 1.77))
            for k in range(4):                                             # radishes and leeks hung to dry
                X = x - .75 + k * .5
                m = C("daikon") if k % 2 else C("carrot")
                lathe(g, [(.004, 0), (.04, .10), (.055, .28), (.045, .34), (.001, .36)], m, 10, (X, 2.0, 2.10))
                lathe(g, [(.02, 0), (.08, .08), (.04, .18), (.001, .22)], C("leaf"), 8, (X, 2.0, 2.43))
        put("cook_wall_" + inn, g)
    one("board", b(-.42, .42, -.20, .20, 0, .035, C("board"), s=.8), b(-.42, .42, -.205, -.20, .0, .036, "wood"))
    one("knife", b(-.004, .004, -.13, .14, 0, .085, "steel"), b(-.006, .006, -.13, -.11, 0, .085, "steel"), b(-.013, .013, -.30, -.13, .045, .080, "dark"),
        b(-.015, .015, -.15, -.13, .04, .085, "gold"))
    # what is cut: lies along x, .60 long, top about .11
    one("daikon", l([(.02, -.30), (.055, -.26), (.066, 0), (.062, .25), (.02, .28)], C("daikon"), (0, 0, .066), "x"), l([(.03, .27), (.075, .33), (.05, .42), (.01, .46)], C("leaf"), (0, 0, .066), "x", 8))
    one("carrot", l([(.012, -.30), (.03, -.24), (.052, .10), (.058, .24), (.02, .27)], C("carrot"), (0, 0, .058), "x"), l([(.02, .26), (.055, .34), (.01, .44)], C("leaf"), (0, 0, .058), "x", 8))
    one("leek", l([(.034, -.30), (.036, .05)], C("daikon"), (0, 0, .04), "x"), l([(.036, .05), (.045, .22), (.06, .36), (.01, .40)], C("leaf"), (0, 0, .04), "x", 10))
    one("eel", lambda g: [fish(g, C("fish_raw"), .62)])
    one("root", l([(.006, -.30), (.022, -.2), (.045, 0), (.052, .2), (.03, .27)], C("ginseng"), (0, 0, .05), "x"), l([(.004, -.12), (.016, .06)], C("ginseng"), (-.02, .07, .03), "x", 8), l([(.004, -.12), (.016, .06)], C("ginseng"), (-.02, -.07, .03), "x", 8))
    for k, m, r in (("daikon", "daikon", .066), ("carrot", "carrot", .055), ("leek", "leaf", .038), ("eel", "fish_raw", .07), ("root", "ginseng", .048)):
        one("slice_" + k, l([(.001, -.012), (r, -.012), (r, .012), (.001, .012)], C(m), (0, 0, r), "x", 14))
    # the pot on its hearth: rim at .30, the soup's surface is a separate disc (radius .25) the game raises
    one("hearth", b(-.34, .34, -.32, .32, 0, .05, C("iron")), *[b(x0, x1, y0, y1, .05, .11, "stone") for x0, x1, y0, y1 in ((-.34, .34, -.32, -.26), (-.34, .34, .26, .32), (-.34, -.28, -.26, .26), (.28, .34, -.26, .26))],
        l([(.26, 0), (.001, .035)], C("ember"), (0, 0, .05), uv=2.))
    one("pot", l([(.10, 0), (.20, .03), (.27, .10), (.285, .19), (.30, .195), (.30, .21), (.27, .21), (.255, .12), (.18, .05), (.001, .04)], C("iron"), (0, 0, .10), n=24),
        *[l([(.012, -.03), (.012, .03)], C("iron"), (x, 0, .29), "y", 8) for x in (-.31, .31)])
    for k in ("water", "miso", "broth", "red"):
        one("soup_" + k, lambda g, k=k: disc(g, .262, C(k), (0, 0, 0), 24, "z"))
    one("ladle", l([(.001, 0), (.045, .012), (.055, .045), (.05, .045), (.001, .014)], "wood", (0, 0, 0), n=12), l([(.010, .03), (.010, .46), (.016, .50)], "wood", (.05, 0, 0), n=8))
    one("flame", l([(.03, 0), (.05, .03), (.035, .09), (.001, .17)], C("flame"), n=8), l([(.02, .0), (.03, .02), (.018, .06), (.001, .10)], C("flame2"), (0, -.028, .0), n=8))
    one("bubble", l([(.001, 0), (.02, .008), (.024, .02), (.014, .034), (.001, .038)], C("flame2"), n=8))
    one("steam", l([(.001, 0), (.016, .004), (.026, .014), (.026, .026), (.016, .036), (.001, .040)], C("steam"), n=18))
    one("mark", b(-.005, .005, -.105, .105, 0, .004, "crimson"))
    # the grill: bars at .20; a skewer lies along y
    one("grill", b(-.46, .46, -.22, .22, 0, .16, "stone", s=.6), b(-.42, .42, -.18, .18, .16, .165, C("ember"), s=.5), *[b(-.46, .46, y - .006, y + .006, .19, .20, C("iron")) for y in (-.14, -.05, .05, .14)],
        b(-.47, -.45, -.23, .23, 0, .20, C("iron")), b(.45, .47, -.23, .23, 0, .20, C("iron")))
    for k in ("raw", "done", "burnt"):
        g = G()
        fish(g, C("fish_" + k), .40)
        stick(g, -.30, .22, 0, .022)
        put("cook_skewer_" + k, g)
    # mochi: mortar and mallet
    one("mortar", l([(.20, 0), (.17, .06), (.26, .16), (.29, .28), (.23, .28), (.20, .20), (.001, .16)], "wood", n=20, uv=3.))
    one("mallet", l([(.075, -.15), (.085, -.14), (.085, .14), (.075, .15), (.001, .151)], C("board"), (0, 0, .085), "x", 14), l([(.001, -.151), (.075, -.15)], C("board"), (0, 0, .085), "x", 14), l([(.014, 0), (.016, .55)], "wood", (0, -.60, .085), "y", 8))
    one("dough", l([(.001, 0), (.13, .0), (.16, .04), (.13, .085), (.05, .105), (.001, .108)], C("mochi"), n=18))
    one("dough_rough", l([(.001, 0), (.13, .0), (.15, .035), (.12, .075), (.05, .09), (.001, .095)], C("rice"), n=10))
    # the comedy (user 2026-12-23: "oh please impress me on this one... i wanna laugh so much"): faces for the food, soot, a dish that
    # gives up. A face looks south and up (-y, +z) from its own origin.
    def face(kind):
        g = G()
        for s in (-1, 1):
            r = {"calm": .021, "scared": .033, "cross": .021}[kind]
            lathe(g, [(.001, -r), (r * .72, -r * .7), (r, 0), (r * .72, r * .7), (.001, r)], "white", 12, (s * .032, -.012, .02))
            p = r * (.42 if kind == "scared" else .62)
            lathe(g, [(.001, -p), (p * .8, -p * .6), (p, 0), (p * .8, p * .6), (.001, p)], "black", 10, (s * .030, -.012 - r * .62, .02 + r * .55))
            if kind == "cross":
                g.quad([(s * .010, -.045, .044), (s * .058, -.045, .062), (s * .058, -.030, .072), (s * .010, -.030, .054)][::s], [(0, 0), (1, 0), (1, 1), (0, 1)], "black")
        if kind == "scared":
            lathe(g, [(.017, 0), (.001, .006)], "crimson", 12, (0, -.058, .0))
            lathe(g, [(.021, -.001), (.017, .001)], "black", 12, (0, -.058, .0))
        else:
            box(g, -.018, .018, -.056, -.050, .002, .008, "black", bottom=True)
        return g
    for k in ("calm", "scared", "cross"):
        put("cook_face_" + k, face(k))
    one("soot", b(-.02, .02, -.02, .02, -.02, .02, "black"))
    one("splash", l([(.001, -.02), (.016, -.004), (.012, .012), (.001, .024)], C("honey"), n=7))
    one("mess", b(-.24, .24, -.19, .19, 0, .015, "lacquer"), l([(.001, .015), (.15, .015), (.17, .06), (.14, .13), (.09, .19), (.035, .21), (.001, .23)], C("fish_burnt"), n=9, uv=2.),
        l([(.001, 0), (.035, .01), (.04, .03), (.001, .06)], C("ember"), (-.09, -.07, .12), n=7), l([(.012, 0), (.02, .10), (.001, .18)], C("leaf"), (.03, .02, .21), n=6))
    # the mochi rabbit (user 2026-12-23: "oh a mochi game with a rabit and soyo with a hammer?"): straight from the moon, in a work
    # coat and a headband; faces and paws are pieces of their own. Looks south; .72 to the crown, ears to 1.12.
    fur = C("mochi")
    one("rabbit", l([(.001, 0), (.15, .01), (.20, .12), (.19, .26), (.13, .40), (.10, .44)], "ring_water", n=20), l([(.205, .10), (.207, .14)], "white", n=20), l([(.135, .385), (.105, .445)], "white", n=20),
        l([(.001, .40), (.12, .43), (.175, .53), (.17, .62), (.11, .70), (.001, .73)], fur, n=20), l([(.178, .615), (.172, .655)], "crimson", n=20),
        *[l([(.001, .66), (.035, .72), (.052, .86), (.044, 1.00), (.001, 1.10)], fur, (s_ * .075, .01, 0), n=10) for s_ in (-1, 1)],
        *[b(s_ * .075 - .020, s_ * .075 + .020, -.046, -.040, .76, .98, C("noren_flowers"), s=9.) for s_ in (-1, 1)],
        *[l([(.001, 0), (.075, .01), (.085, .05), (.05, .08), (.001, .09)], fur, (s_ * .10, -.10, 0), n=10) for s_ in (-1, 1)],
        l([(.001, -.06), (.05, -.03), (.06, .02), (.001, .06)], fur, (0, .20, .14), n=10), b(.13, .20, .10, .13, .60, .63, "crimson"), b(.16, .19, .12, .15, .50, .62, "crimson"))
    one("paw", l([(.001, -.05), (.04, -.035), (.055, 0), (.045, .035), (.001, .05)], fur, n=12), l([(.05, .02), (.06, .08), (.05, .13)], "ring_water", n=12), l([(.062, .02), (.062, .035)], "white", n=12))
    one("bump", l([(.001, 0), (.05, .0), (.045, .05), (.001, .075)], C("prawn"), n=10))
    # seasoning: a jar that tips, the measuring cup (glass of the height .22)
    one("jar", l([(.05, 0), (.075, .05), (.075, .13), (.04, .17), (.05, .20), (.04, .20), (.03, .17), (.001, .1)], "ring_water", n=14), l([(.077, .07), (.077, .10)], "gold", n=14))
    one("cup", l([(.07, 0), (.09, .22), (.095, .22), (.085, .20)], C("bowl"), n=18, uv=2.))
    one("stream", l([(.007, -.34), (.009, 0)], C("honey"), n=6))
    # what comes out: eight dishes
    tray = b(-.24, .24, -.19, .19, 0, .015, "lacquer")
    rim = [b(-.25, .25, -.20, -.19, 0, .03, "gold"), b(-.25, .25, .19, .20, 0, .03, "gold"), b(-.25, -.24, -.19, .19, 0, .03, "gold"), b(.24, .25, -.19, .19, 0, .03, "gold")]
    leaf = l([(.17, 0), (.001, .006)], C("leaf"), (0, 0, .016), n=16)

    bowl = [l([(.06, .015), (.09, .02), (.16, .09), (.175, .14), (.165, .14), (.15, .09), (.001, .05)], C("bowl"), n=22, uv=2.)]
    soup = lambda m: (lambda g: disc(g, .165, C(m), (0, 0, .125), 20, "z"))
    bits = lambda *q: [l([(.001, 0), (r, 0), (r, .014), (.001, .016)], C(m), (x, y, .122), n=10) for x, y, r, m in q]
    one("dish_fish", tray, *rim, leaf, lambda g: fish(g, C("fish_done"), .40, .02), l([(.001, 0), (.035, .01), (.03, .03), (.001, .04)], C("daikon"), (.14, -.12, .016)))
    one("dish_eel", tray, *rim, b(-.18, .18, -.12, .12, .016, .06, C("rice"), s=.3), b(-.15, -.01, -.09, .09, .06, .085, C("fish_done"), s=.3), b(.01, .15, -.09, .09, .06, .085, C("fish_done"), s=.3))
    one("dish_miso", tray, *rim, *bowl, soup("miso"), *bits((-.05, .03, .035, "tofu"), (.05, -.03, .03, "tofu"), (.0, .08, .022, "leaf"), (.08, .05, .02, "leaf"), (-.07, -.05, .03, "daikon")))
    one("dish_stew", tray, *rim, *bowl, soup("broth"), *bits((-.05, .04, .04, "ginseng"), (.05, -.03, .04, "carrot"), (.0, .09, .03, "leaf"), (.09, .05, .03, "mushroom"), (-.08, -.05, .035, "daikon"), (0, -.08, .03, "carrot")))
    ball = lambda x, y, z, m, r=.06: l([(.001, 0), (r * .8, .004), (r, r * .5), (r * .7, r * 1.05), (.001, r * 1.25)], C(m), (x, y, z), n=14)
    one("dish_mochi", tray, *rim, leaf, ball(-.08, -.04, .02, "mochi"), ball(.08, -.04, .02, "mochi"), ball(0, .08, .02, "mochi"), *[l([(.03, 0), (.012, .012), (.001, .014)], C("honey"), (x, y, .092), n=10) for x, y in ((-.08, -.04), (.08, -.04), (0, .08))])
    one("dish_hero", tray, *rim, leaf, *[ball(x, y, z, m) for x, y, z, m in ((-.10, -.07, .02, "mochi"), (0, -.07, .02, "prawn"), (.10, -.07, .02, "leaf"), (-.05, .05, .02, "leaf"), (.05, .05, .02, "mochi"), (0, -.01, .09, "mochi"))])
    cup_ = lambda x, m: [l([(.045, .015), (.06, .03), (.065, .11), (.058, .11), (.001, .04)], C("bowl"), (x, 0, 0), n=16, uv=2.), l([(.057, .098), (.001, .099)], C(m), (x, 0, 0), n=16)]
    one("dish_tea", tray, *rim, *cup_(-.11, "leaf"), *cup_(.11, "leaf"), l([(.05, .015), (.085, .05), (.08, .11), (.03, .14), (.001, .15)], "jade", (0, .10, 0), n=16))
    dump = lambda x, y, z, m: [l([(.001, 0), (.055, .004), (.062, .03), (.035, .062), (.012, .075), (.018, .09), (.001, .092)], C(m), (x, y, z), n=9)]
    one("dish_dumpling", tray, *rim, leaf, *[f for x, y in ((-.11, -.06), (0, -.08), (.11, -.06), (-.06, .06), (.06, .06)) for f in dump(x, y, .02, "mochi")])
    one("dish_ember", tray, *rim, leaf, *[f for x, y, m in ((-.11, -.06, "prawn"), (0, -.08, "ember"), (.11, -.06, "prawn"), (-.06, .06, "ember"), (.06, .06, "prawn")) for f in dump(x, y, .02, m)])
    one("dish_goat", tray, *rim, *bowl, soup("miso"), *bits((-.05, .04, .045, "mushroom"), (.05, -.03, .045, "carrot"), (.0, .09, .03, "leaf"), (.09, .05, .04, "mushroom"), (-.08, -.05, .035, "carrot"), (0, -.08, .035, "tofu")))
    pot = [l([(.12, .015), (.20, .05), (.235, .14), (.245, .15), (.225, .15), (.001, .06)], C("iron"), n=24)]
    rich = lambda m: (lambda g: disc(g, .225, C(m), (0, 0, .135), 24, "z"))
    big = lambda *q: [l([(.001, 0), (r, 0), (r, .018), (.001, .02)], C(m), (x, y, .13), n=10) for x, y, r, m in q]
    one("dish_hotpot", *pot, rich("broth"), *big((-.10, .06, .05, "mushroom"), (.08, .08, .05, "carrot"), (.12, -.04, .045, "tofu"), (0, -.11, .05, "leaf"), (-.12, -.05, .045, "daikon"), (0, .0, .045, "prawn"), (-.02, .14, .04, "leaf")))
    one("dish_dawn", *pot, rich("red"), *big((-.10, .06, .055, "prawn"), (.08, .08, .05, "mushroom"), (.12, -.04, .045, "tofu"), (0, -.11, .05, "leaf"), (-.12, -.05, .045, "prawn"), (-.02, .14, .04, "leaf")),
        l([(.001, 0), (.05, .004), (.05, .02), (.001, .03)], C("honey"), (0, 0, .13), n=14), *[l([(.018, -.09), (.012, -.03), (.001, 0)], "gold", (.15 * cos(t), .15 * sin(t), .25), n=6) for t in (.6, 2.2, 3.9, 5.4)])


if __name__ == "__main__":
    B.pictures()
    pictures()
    B.MADE.clear()
    noren()
    kitchen()
    (B.ENV / "tex").mkdir(exist_ok=True)
    total = 0
    for n in B.MADE:
        for ext in (".pm", ".mdl"):
            shutil.copyfile(B.WORK / ("mini_%s%s" % (n, ext)), B.ENV / ("mini_%s%s" % (n, ext)))
            total += (B.ENV / ("mini_%s%s" % (n, ext))).stat().st_size
    for p in sorted((B.WORK / "tex").glob("mini_cook_*.png")):
        shutil.copyfile(p, B.ENV / "tex" / p.name)
        total += p.stat().st_size
    print("%d models, %.1f MB" % (len(B.MADE), total / 1e6))
