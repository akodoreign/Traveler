"""The 32 floors of the clan castles all had the same bare plank hall (user 2026-12-22: "i would prefer the 3d generated
building parts and bright vibrant colors"). One set per clan, laid over every floor of its castle: a woven carpet down
the hall and across it, a crest rug where they meet, hanging banners with the clan's crest on the inner walls and the
north wall, gold screens beside the lord's seat, and bronze lamps. Everything lies flat or hangs on a wall: nothing
blocks a step.

../venv/Scripts/python -X utf8 -E tools/dress_castles.py            (needs _art/sources/environment3d)"""
import json
from math import cos, pi, sin
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_mini3d as B                                                    # noqa: E402

ENV = B.ENV
F = 5.03                                                                    # the floor (gen_maps clan_castle_floor)
#        clan: cloth, second colour, crest colour, castle maps
CLANS = {"crab": ((28, 74, 158), (176, 40, 40), (250, 240, 214), range(501, 505)), "crane": ((56, 146, 222), (244, 248, 255), (255, 255, 255), range(506, 510)),
         "lion": ((214, 142, 30), (150, 40, 26), (255, 246, 206), range(511, 515)), "phoenix": ((224, 92, 28), (250, 190, 50), (255, 236, 170), range(516, 520)),
         "scorpion": ((150, 20, 44), (32, 26, 36), (250, 214, 130), range(521, 525)), "dragon": ((30, 132, 84), (240, 200, 70), (250, 236, 170), range(526, 530)),
         "unicorn": ((120, 52, 170), (250, 246, 240), (255, 240, 250), range(531, 535)), "togashi": ((20, 110, 92), (240, 160, 50), (252, 230, 150), range(624, 628)),
         "mantis": ((22, 140, 132), (244, 206, 90), (250, 246, 220), ()), "ronin": ((170, 62, 48), (244, 200, 120), (255, 240, 214), ())}   # (no castle: rooms only)


def crest(clan, size, ink):
    """a round crest, drawn four times too big and shrunk"""
    n = size * 4
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    P = lambda r, a: (n / 2 + n * r * cos(a), n / 2 - n * r * sin(a))
    ring = lambda r, w: d.ellipse((n / 2 - n * r, n / 2 - n * r, n / 2 + n * r, n / 2 + n * r), outline=255, width=int(n * w))
    dot = lambda r, a, q: d.ellipse((P(r, a)[0] - n * q, P(r, a)[1] - n * q, P(r, a)[0] + n * q, P(r, a)[1] + n * q), fill=255)
    ring(.48, .035)
    if clan == "crab":                                                      # shell, eyes, two raised claws, legs
        d.ellipse((n * .30, n * .46, n * .70, n * .76), fill=255)
        for s in (-1, 1):
            c = n / 2 + s * n * .24
            d.pieslice((c - n * .13, n * .16, c + n * .13, n * .44), 290 if s < 0 else 310, 590 if s < 0 else 610, fill=255)
            d.line([(n / 2 + s * n * .17, n * .52), (c, n * .40)], fill=255, width=int(n * .05))
            for k in range(3):
                d.line([(n / 2 + s * n * .17, n * (.58 + k * .05)), (n / 2 + s * n * .30, n * (.60 + k * .07)), (n / 2 + s * n * .33, n * (.68 + k * .07))], fill=255, width=int(n * .026))
    elif clan == "crane":                                                   # wings raised into a circle, the neck between
        for s in (-1, 1):
            for k in range(6):
                a = pi / 2 + s * (.45 + k * .34)
                d.polygon([P(.10, a - s * .5), P(.42, a - .10), P(.43, a + .10), P(.14, a + s * .5)], fill=255)
        d.line([P(.10, -pi / 2), (n * .5, n * .44), (n * .53, n * .30), (n * .49, n * .20)], fill=255, width=int(n * .05), joint="curve")
        d.polygon([(n * .50, n * .17), (n * .40, n * .22), (n * .50, n * .235)], fill=255)
        d.ellipse((n * .40, n * .48, n * .60, n * .70), fill=255)
    elif clan == "lion":                                                    # a mane of flames round a face
        for k in range(14):
            a = 2 * pi * k / 14
            d.polygon([P(.24, a - .2), P(.42, a + .06), P(.24, a + .2)], fill=255)
        d.ellipse((n * .27, n * .27, n * .73, n * .73), fill=255)
        for s in (-1, 1):
            d.polygon([(n / 2 + s * n * .05, n * .45), (n / 2 + s * n * .15, n * .40), (n / 2 + s * n * .14, n * .47)], fill=0)
        d.polygon([(n * .44, n * .53), (n * .56, n * .53), (n * .5, n * .60)], fill=0)
        d.arc((n * .40, n * .54, n * .5, n * .68), 20, 160, fill=0, width=int(n * .02))
        d.arc((n * .5, n * .54, n * .6, n * .68), 20, 160, fill=0, width=int(n * .02))
    elif clan == "phoenix":                                                 # two wings of fire and a long tail
        for s in (-1, 1):
            for k in range(5):
                a = pi / 2 + s * (.55 + k * .30)
                d.polygon([P(.06, a), P(.30, a - s * .20), P(.43, a + s * .04), P(.24, a + s * .16)], fill=255)
            d.polygon([(n / 2, n * .52), (n / 2 + s * n * .13, n * .72), (n / 2 + s * n * .06, n * .90), (n / 2 + s * n * .04, n * .70)], fill=255)
        d.ellipse((n * .43, n * .36, n * .57, n * .62), fill=255)
        d.polygon([(n * .46, n * .40), (n * .5, n * .16), (n * .54, n * .40)], fill=255)
    elif clan == "scorpion":                                                # the tail over the back, two pincers
        q = [(.50 + .23 * cos(a) * (1 - i * .012), .50 - .25 * sin(a)) for i, a in enumerate(np.linspace(-1.9, 2.75, 15))]
        for i, (x, y) in enumerate(q):
            r = .062 - i * .0022
            d.ellipse((n * (x - r), n * (y - r), n * (x + r), n * (y + r)), fill=255)
        x, y = q[-1]
        d.polygon([(n * (x - .04), n * y), (n * (x + .04), n * (y - .01)), (n * (x + .07), n * (y + .17))], fill=255)
        for s in (-1, 1):
            d.arc((n * (.5 + s * .17 - .10), n * .68, n * (.5 + s * .17 + .10), n * .88), 150 if s < 0 else 210, 510 if s < 0 else 570 - 40, fill=255, width=int(n * .045))
    elif clan in ("dragon", "togashi"):                                     # a coil with horns and claws
        for i, a in enumerate(np.linspace(0, 4.4 * pi if clan == "dragon" else 3.4 * pi, 150)):
            r = .07 + .27 * i / 150
            dot(r, a + (0 if clan == "dragon" else 1.5), .022 + .024 * i / 150)
        a = (4.4 if clan == "dragon" else 3.4) * pi + (0 if clan == "dragon" else 1.5)
        dot(.34, a, .075)
        d.polygon([P(.36, a + .1), P(.47, a + .45), P(.33, a + .32)], fill=255)
        d.polygon([P(.30, a + .1), P(.30, a + .55), P(.25, a + .25)], fill=255)
        for k in range(5):
            b = a - 1.0 - k * .75
            d.polygon([P(.36, b - .08), P(.44, b), P(.36, b + .08)], fill=255)
    elif clan == "mantis":                                                  # a long head, two raised scythes
        d.polygon([(n * .38, n * .30), (n * .62, n * .30), (n * .5, n * .46)], fill=255)
        d.polygon([(n * .47, n * .44), (n * .53, n * .44), (n * .57, n * .62), (n * .5, n * .88), (n * .43, n * .62)], fill=255)
        for s in (-1, 1):
            X = lambda q: n / 2 + s * n * q
            d.line([(X(.03), n * .54), (X(.22), n * .62), (X(.30), n * .34)], fill=255, width=int(n * .05), joint="curve")
            d.polygon([(X(.33), n * .36), (X(.27), n * .33), (X(.13), n * .50)], fill=255)
            d.line([(X(.05), n * .31), (X(.16), n * .15)], fill=255, width=int(n * .018))
            d.line([(X(.05), n * .66), (X(.20), n * .82)], fill=255, width=int(n * .03))
    elif clan == "ronin":                                                   # no clan: a plum blossom
        for k in range(5):
            dot(.215, pi / 2 + 2 * pi * k / 5, .135)
        d.ellipse((n * .43, n * .43, n * .57, n * .57), fill=0)
        for k in range(5):
            d.line([(n / 2, n / 2), P(.17, pi / 2 + 2 * pi * k / 5)], fill=0, width=int(n * .014))
        dot(0, 0, .045)
    else:                                                                   # a horse's head with one horn
        d.polygon([(n * p, n * q) for p, q in ((.30, .84), (.36, .56), (.44, .38), (.47, .26), (.53, .33), (.60, .38), (.74, .56), (.76, .63), (.70, .67), (.60, .60), (.55, .62), (.60, .84))], fill=255)
        d.polygon([(n * .55, n * .35), (n * .74, n * .12), (n * .61, n * .40)], fill=255)
        for k in range(5):
            d.polygon([(n * (.44 - k * .025), n * (.34 + k * .09)), (n * (.27 - k * .012), n * (.38 + k * .10)), (n * (.40 - k * .02), n * (.43 + k * .09))], fill=255)
        dot(.0, 0, .0)
        d.ellipse((n * .55, n * .43, n * .59, n * .47), fill=0)
    m = im.resize((size, size), Image.LANCZOS)
    return m, Image.new("RGB", (size, size), ink)


def woven(im, seed):
    """threads and a little wear, so that cloth doesn't look like plastic"""
    a = np.asarray(im, float)
    h, w = a.shape[:2]
    t = 1 + .045 * np.sin(np.arange(w) * 1.6)[None, :, None] + .045 * np.sin(np.arange(h) * 1.6)[:, None, None]
    return np.clip(a * t * (.94 + .12 * B.cloud(seed, max(h, w), 10)[:h, :w, None]), 0, 255)


def pictures(clan, seed):
    c, c2, ink, _ = CLANS[clan]
    gold = (246, 204, 92)
    s = Image.new("RGB", (512, 512), c)                                     # the runner: borders, a chain of diamonds
    d = ImageDraw.Draw(s)
    for x0, x1, q in ((0, 14, gold), (14, 56, c2), (56, 64, gold)):
        d.rectangle((x0, 0, x1, 511), fill=q)
        d.rectangle((511 - x1, 0, 511 - x0, 511), fill=q)
    for y in (128, 384):
        d.polygon([(256, y - 100), (356, y), (256, y + 100), (156, y)], outline=gold, width=9)
        d.polygon([(256, y - 62), (318, y), (256, y + 62), (194, y)], fill=c2)
        d.ellipse((236, y - 20, 276, y + 20), fill=gold)
        for x in (110, 402):
            d.ellipse((x - 13, y + 115, x + 13, y + 141), fill=gold)
    B.save("carpet_" + clan, woven(s, seed))
    s = Image.new("RGB", (1024, 1024), c2)                                  # the crest rug
    d = ImageDraw.Draw(s)
    d.rectangle((26, 26, 997, 997), fill=c, outline=gold, width=14)
    d.rectangle((70, 70, 953, 953), outline=gold, width=5)
    for x in (120, 904):
        for y in (120, 904):
            d.ellipse((x - 38, y - 38, x + 38, y + 38), fill=c2, outline=gold, width=8)
    m, i = crest(clan, 720, ink)
    s.paste(i, (152, 152), m)
    B.save("rug_" + clan, woven(s, seed + 1))
    s = Image.new("RGB", (512, 1024), c)                                    # the banner
    d = ImageDraw.Draw(s)
    d.rectangle((0, 0, 511, 1023), outline=gold, width=18)
    d.rectangle((0, 720, 511, 800), fill=c2)
    for y in (712, 800):
        d.rectangle((0, y, 511, y + 8), fill=gold)
    m, i = crest(clan, 400, ink)
    s.paste(i, (56, 200), m)
    B.save("banner_" + clan, woven(s, seed + 2))
    s = Image.new("RGB", (1024, 512), (250, 206, 96))                       # the screen: gold leaf, hills in the clan's colour
    d = ImageDraw.Draw(s)
    rng = np.random.default_rng(seed)
    for i in range(8):
        for j in range(4):
            q = int(rng.integers(-12, 10))
            d.rectangle((i * 128, j * 128, i * 128 + 126, j * 128 + 126), fill=(246 + q // 3, 202 + q, 92 + q))
    for k, (h, q) in enumerate(((250, tuple((np.array(c) * .45 + np.array((250, 206, 96)) * .55).astype(int))), (340, c), (430, tuple((np.array(c) * .6).astype(int))))):
        d.polygon([(0, 511)] + [(x, h + 46 * sin(x / 120. + k * 2.1 + seed) + 22 * sin(x / 47. + k)) for x in range(0, 1025, 16)] + [(1024, 511)], fill=q)
    d.ellipse((700, 60, 830, 190), fill=(220, 60, 40))
    B.save("screen_" + clan, np.asarray(s, float))


def flat(g, x0, x1, y0, y1, z, m, uv, edge="gold"):
    g.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], uv, m)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        g.quad([(*a, F - .02), (*b, F - .02), (*b, z), (*a, z)], [(0, 0), (1, 0), (1, .1), (0, .1)], edge)


def hang(g, x, y, side, clan, w=1.5, h=1.95, z=4.98 + 2.0):
    """a banner on a wall: side "w"/"e" = facing west/east, "s" = facing the camera"""
    m, dark = "banner_" + clan, "dark"
    top, low = z, z - h
    if side == "s":
        B.box(g, x - w / 2 - .12, x + w / 2 + .12, y - .10, y - .02, top - .03, top + .06, dark)
        g.quad([(x - w / 2, y - .06, low), (x + w / 2, y - .06, low), (x + w / 2, y - .06, top), (x - w / 2, y - .06, top)], [(0, 0), (1, 0), (1, 1), (0, 1)], m)
    else:
        s = 1 if side == "e" else -1
        a, b = (y - w / 2, y + w / 2) if s > 0 else (y + w / 2, y - w / 2)
        B.box(g, min(x + s * .02, x + s * .10), max(x + s * .02, x + s * .10), y - w / 2 - .12, y + w / 2 + .12, top - .03, top + .06, dark)
        g.quad([(x + s * .06, a, low), (x + s * .06, b, low), (x + s * .06, b, top), (x + s * .06, a, top)], [(0, 0), (1, 0), (1, 1), (0, 1)], m)


def dress(clan):
    g = B.Geometry()
    carpet, z = "carpet_" + clan, F + .03
    uv = lambda n: [(0, 0), (1, 0), (1, n), (0, n)]
    for y0, y1 in ((2.0, 13.4), (17.6, 24.0)):                              # the hall, from the south to the lord's seat
        flat(g, 22.1, 25.1, y0, y1, z, carpet, uv((y1 - y0) / 3.))
    for x0, x1 in ((7.0, 21.5), (25.7, 41.0)):                              # and across it
        n = (x1 - x0) / 2.4
        flat(g, x0, x1, 14.3, 16.7, z, carpet, [(1, 0), (1, n), (0, n), (0, 0)])
    flat(g, 21.5, 25.7, 13.4, 17.6, z + .01, "rug_" + clan, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for y in (7.8, 11.6, 19.2, 22.4):                                       # the inner walls: banners along the hall
        hang(g, 17.5, y, "e", clan)
        hang(g, 30.0, y, "w", clan)
    for x in (4.7, 10.0, 15.0, 32.5, 37.5, 43.0):                           # the north wall
        hang(g, x, 31.5, "s", clan, 1.3, 1.8, 7.2)
    for x0, s in ((17.9, 1), (29.6, -1)):                                   # gold screens, half open, beside the seat
        n = 4
        for i in range(n):
            a = (x0 + s * i * .72, 30.4 + (.22 if i % 2 else 0))
            b = (x0 + s * (i + 1) * .72, 30.4 + (0 if i % 2 else .22))
            if s < 0:
                a, b = b, a
            u = (i if s > 0 else n - 1 - i) / n
            g.quad([(*a, F), (*b, F), (*b, F + 1.75), (*a, F + 1.75)], [(u, 0), (u + 1 / n, 0), (u + 1 / n, 1), (u, 1)], "screen_" + clan)
            g.quad([(*b, F), (*a, F), (*a, F + 1.75), (*b, F + 1.75)], [(0, 0), (1, 0), (1, 1), (0, 1)], "gold")
            for p in (a, b):
                B.box(g, p[0] - .035, p[0] + .035, p[1] - .035, p[1] + .035, F, F + 1.8, "lacquer")
    B.put("castle_" + clan, g)


# ---- the yards (gen_maps clan_castle_yard: avenues x 43-53 and z 27-37 of a 96 x 64 plan, two cells to a metre)
Y = 2.0
TREES = {"crab": ["castle_snow_pine_clear_root", "akodo_winter_pass_pine"], "crane": ["yr400_prop_cherry", "capital_cherry"], "lion": ["traveler_diorama_pine", "wls_prop_zelkova"],
         "phoenix": ["traveler_diorama_maple", "iuchi_diorama_autumn_maple"], "scorpion": ["iuchi_diorama_autumn_maple", "tortoise_prop_cedar"],
         "dragon": ["smi_prop_matsu", "traveler_diorama_maple"], "unicorn": ["iuchi_diorama_birch", "wls_prop_zelkova"], "togashi": ["smi_prop_matsu", "smi_prop_cedar"]}
TALL = {"akodo_winter_pass_pine": 5.0, "capital_cherry": 3.4, "castle_snow_pine_clear_root": 3.6, "iuchi_diorama_autumn_maple": 3.6, "iuchi_diorama_birch": 3.4, "smi_prop_cedar": 5.4,
        "smi_prop_matsu": 4.9, "tortoise_prop_cedar": 5.0, "traveler_diorama_maple": 3.0, "traveler_diorama_pine": 3.2, "wls_prop_zelkova": 4.0, "yr400_prop_cherry": 4.6}      # metres
# the yard maps are padded (gen_maps PAD_X 26, PAD_BOTTOM 4 cells): the dressing is drawn in plan metres and set down here
PAD = (13.0, 2.0)
SPOTS = [(5, 59), (16, 60), (26, 60), (36, 60), (60, 60), (70, 60), (80, 60), (91, 59), (4, 47), (92, 47), (4, 21), (92, 21), (4, 13), (92, 13)]


def nobori(g, x, y, clan, lean):
    """a tall flag on a pole with a crossbar, in a stone foot"""
    B.box(g, x - .16, x + .16, y - .16, y + .16, Y - .2, Y + .22, "stone", s=2.)
    B.box(g, x - .045, x + .045, y - .045, y + .045, Y + .2, Y + 4.3, "dark")
    B.box(g, x - .07, x + .07, y - .07, y + .07, Y + 4.3, Y + 4.42, "gold")
    a, b = (x + .04, x + .96) if lean > 0 else (x - .96, x - .04)
    B.box(g, a, b, y - .025, y + .025, Y + 4.02, Y + 4.08, "dark")
    n = 5
    for i in range(n):                                                      # the cloth, blown a little
        z1, z0 = Y + 4.02 - 2.3 * i / n, Y + 4.02 - 2.3 * (i + 1) / n
        d0, d1 = (.10 * sin(k * 1.3 + x) * k / n for k in (i + 1, i))
        v0, v1 = 1 - (i + 1) / n, 1 - i / n
        q = [(a, y - .03 + d0, z0), (b, y - .03 + d0, z0), (b, y - .03 + d1, z1), (a, y - .03 + d1, z1)]
        g.quad(q, [(0, v0), (1, v0), (1, v1), (0, v1)], "banner_" + clan)
        g.quad(q[::-1], [(0, v1), (1, v1), (1, v0), (0, v0)][::1], "carpet_" + clan)


def yard(clan, approach, kabuki=False):
    g = B.Geometry()
    for z in (5, 19, 25) if approach else (5, 19, 25, 39, 45, 51, 58):
        if kabuki and z > 39:  # Keep the front pair, clear the stage and its wings.
            continue
        nobori(g, 20.6, z / 2, clan, -1)
        nobori(g, 27.4, z / 2, clan, 1)
    for x in (8, 18, 28, 36, 60, 68, 78, 88):
        nobori(g, x / 2, 13.1, clan, 1 if x > 48 else -1)
    if not approach:                                                        # the crest in the paving
        n, R = 40, 2.35
        p = [(24 + R * cos(2 * pi * i / n), 16 + R * sin(2 * pi * i / n)) for i in range(n)]
        for i in range(n):
            (a, b), (c, d) = p[i], p[(i + 1) % n]
            uv = lambda x, y: (.5 + (x - 24) / R * .46, .5 + (y - 16) / R * .46)
            g.quad([(24, 16, Y + .07), (a, b, Y + .07), (c, d, Y + .07), (24, 16, Y + .07)], [uv(24, 16), uv(a, b), uv(c, d), uv(24, 16)], "rug_" + clan)
            k = 1.08
            o = [(24 + (q[0] - 24) * k, 16 + (q[1] - 16) * k) for q in ((a, b), (c, d))]
            g.quad([(a, b, Y + .08), (*o[0], Y + .08), (*o[1], Y + .08), (c, d, Y + .08)], [(0, 0), (0, .3), (.4, .3), (.4, 0)], "stone")
            g.quad([(*o[0], Y - .02), (*o[1], Y - .02), (*o[1], Y + .08), (*o[0], Y + .08)], [(0, 0), (.4, 0), (.4, .1), (0, .1)], "stone")
    B.put("yard_%s%s" % (clan, "_kabuki" if kabuki else "_approach" if approach else ""), g)


def dress_yards(ix, maps):
    names = {"crab": "Kyuden Hida", "crane": "Kyuden Doji", "lion": "Shiro Akodo", "phoenix": "Kyuden Isawa", "scorpion": "Kyuden Bayushi",
             "dragon": "Shiro Kitsuki", "unicorn": "Shiro Iuchi", "togashi": "Kyuden Togashi"}
    count = 0
    for clan, castle in names.items():
        yard(clan, False)
        yard(clan, True)
        if clan == "crane":
            yard(clan, False, kabuki=True)
        for mid, m in maps.items():
            if not (isinstance(m, dict) and "M500" <= mid < "M700" and m.get("name", "").startswith(castle + " - ")
                    and (m["size"][0], m["size"][2]) == (148, 80)):
                continue
            district = m["name"].split(" - ")[1]
            row = ix.setdefault(mid, {"placements": []})
            old = [p for p in row.get("placements", []) if not p[0].startswith("mini_yard_") and not (len(p) > 7 and p[7] == "yard")]
            if clan == "scorpion" and district in ("Training court", "Courtyard garden", "Guest pavilion", "Archive court", "Keep approach", "Shrine court"):
                row["placements"] = old                                     # (Bayushi's Labyrinth: hedges, no avenue)
                continue
            variant = "_kabuki" if mid == "M555" else "_approach" if district == "Keep approach" else ""
            new = [["mini_yard_%s%s" % (clan, variant), PAD[0], 0.0, PAD[1], 1.0, 0.0]]
            if len(old) < 60:                                               # the bare ones: trees along the edges
                rng = np.random.default_rng(int(mid[1:]))
                for x, z in SPOTS:
                    tree = TREES[clan][int(rng.integers(len(TREES[clan])))]
                    new.append([tree, round(round(x / 2 + float(rng.uniform(-.4, .4)), 2) + PAD[0], 2), Y - (.3 if tree == "akodo_winter_pass_pine" else .05), round(round(z / 2 + float(rng.uniform(-.3, .3)), 2) + PAD[1], 2),
                                round(float(rng.uniform(4.2, 5.4)) / TALL[tree], 2), round(float(rng.uniform(0, 6.2)), 2)])
            seen = {json.dumps(p) for p in new}
            row["placements"] = [p for p in old if json.dumps(p) not in seen] + new
            count += 1
    return count


def main():
    B.pictures()
    ip = ENV / "index.json"
    ix = json.loads(ip.read_text(encoding="utf8"))
    for i, clan in enumerate(CLANS):
        pictures(clan, 700 + 10 * i)
        if not CLANS[clan][3]:
            continue
        dress(clan)
        for n in CLANS[clan][3]:
            row = ix.setdefault("M%d" % n, {"placements": []})
            keep = [p for p in row.get("placements", []) if not p[0].startswith("mini_castle_") and p[0] != "castle_paper_andon_hall"]
            # Four half-metre cells pad both sides of the original hall plan.
            # Include them once so the banners meet the partitions and the
            # carpet crosspiece runs through the centre of the opening.
            row["placements"] = keep + [["mini_castle_" + clan, 2.0, 0.0, 2.0, 1.0, 0.0]]
    maps = json.loads((ENV.parents[1] / "data/map.json").read_text(encoding="utf8"))
    print(dress_yards(ix, maps), "yards")
    ip.write_text(json.dumps(ix, ensure_ascii=False, indent=2), encoding="utf8", newline="")
    (ENV / "tex").mkdir(exist_ok=True)
    for n in B.MADE:
        for ext in (".pm", ".mdl"):
            shutil.copyfile(B.WORK / ("mini_%s%s" % (n, ext)), ENV / ("mini_%s%s" % (n, ext)))
    for k in CLANS:
        for t in ("carpet", "rug", "banner", "screen"):
            shutil.copyfile(B.WORK / "tex" / ("mini_%s_%s.png" % (t, k)), ENV / "tex" / ("mini_%s_%s.png" % (t, k)))
    print("%d clans, %d floors" % (len(CLANS), sum(len(v[3]) for v in CLANS.values())))


if __name__ == "__main__":
    main()
