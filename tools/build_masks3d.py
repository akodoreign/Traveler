"""The Game of Masks in 3D (user 2026-12-22: "mask game definately could use an upgrade"): the 21 masks as big floating
spirits, their ribbon tails and barbs in the seven materials, and the Scorpion theatre. RokuganMasks3D.sk uses them.
Writes resource/native_environment/mini_mask_*, mini_spirit_*, mini_orb_*, mini_masks_stage and tex/mini_m_*.png.

../venv/Scripts/python -X utf8 -E tools/build_masks3d.py           (needs _art/sources/environment3d, like build_mini3d.py)

A mask is a height field: u -1..1 across, v -1..1 from chin to crown; the face looks to -y (at the camera)."""
import shutil
from math import cos, exp, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import build_mini3d as B
from build_mini3d import Geometry, box, cloud, export, ground, lathe, save, tint, wood

S = 512
GOLD, INK, RED, IVORY = (250, 196, 52), (24, 18, 30), (206, 30, 36), (252, 246, 230)
TYPES = {"metal": (176, 196, 226), "wood": (96, 190, 84), "fire": (255, 104, 34), "water": (52, 146, 246), "earth": (222, 158, 62),
         "stone": (158, 164, 190), "silk": (246, 128, 196)}


def g_(x, c, s):
    return exp(-((x - c) / s) ** 2)


# ------------------------------------------------------------------------------------------------ the masks
#  w: width, jaw: how much it narrows, sq: squareness, brow/slant, nose, cheek, lips, chin, muzzle
D = dict(w=.80, jaw=.38, sq=2.4, depth=.36, brow=.05, slant=0., nose=.10, cheek=.05, lips=.03, chin=.03, muzzle=0., half=False,
         eye=(.40, .13, .17, .055), tilt=0., iris=(255, 214, 90), mouth="line", col=((230, 220, 200), (250, 244, 230)), pat="plain", rim="gold")
MASKS = {
    "iron": dict(type="metal", col=((86, 96, 116), (150, 162, 186)), pat="plates", brow=.10, slant=.06, tilt=.05, mouth="grille", nose=.12, jaw=.22, sq=3., iris=(255, 140, 40)),
    "bronze": dict(type="metal", col=((168, 98, 44), (232, 164, 86)), pat="verdigris", brow=.06, cheek=.07, mouth="calm", lips=.05, sq=2.6, iris=(120, 255, 210)),
    "oni": dict(type="metal", col=((176, 20, 28), (238, 52, 44)), pat="lacquer", brow=.13, slant=.11, tilt=.09, nose=.15, cheek=.10, mouth="fangs", jaw=.16, sq=2.8, eye=(.40, .14, .20, .085), horns=("iron", .52)),
    "cedar": dict(type="wood", col=((150, 78, 40), (214, 130, 72)), pat="grain", brow=.07, mouth="calm", jaw=.42, tufts="m_leafg", iris=(150, 255, 120)),
    "willow": dict(type="wood", col=((116, 178, 96), (190, 230, 150)), pat="leaves", brow=.03, slant=-.08, tilt=-.07, mouth="sad", jaw=.46, strands="m_leafg", iris=(255, 255, 200)),
    "tengu": dict(type="wood", col=((206, 38, 26), (246, 82, 46)), pat="lacquer", brow=.11, slant=.09, tilt=.07, nose=.10, beak=.62, cheek=.08, mouth="frown", tufts="white", sq=2.7),
    "munashii": dict(type="wood", col=((216, 196, 160), (244, 230, 200)), pat="crack", brow=.0, nose=.03, cheek=.0, lips=.0, mouth="none", eye=(.36, .10, .13, .10), jaw=.34, iris=(170, 60, 255)),
    "lacquer": dict(type="fire", col=((214, 34, 18), (255, 86, 30)), pat="flames", brow=.08, slant=.07, tilt=.05, mouth="smirk", jaw=.44),
    "hannya": dict(type="fire", col=((238, 214, 176), (255, 244, 214)), pat="jealous", brow=.12, slant=.12, tilt=.09, cheek=.12, mouth="wide", jaw=.36, eye=(.40, .14, .17, .07), horns=("gold", .62)),
    "giseiki": dict(type="fire", col=((60, 22, 30), (130, 40, 30)), pat="embers", brow=.10, slant=.10, tilt=.08, mouth="fangs", crown="m_ember", iris=(255, 170, 30)),
    "ink": dict(type="water", col=((236, 238, 246), (255, 255, 255)), pat="blots", brow=.04, mouth="smirk", jaw=.44, iris=(70, 150, 255), strands="ink"),
    "rain": dict(type="water", col=((44, 116, 214), (112, 184, 255)), pat="streaks", brow=.04, slant=-.07, tilt=-.06, mouth="sad", jaw=.42, iris=(230, 250, 255)),
    "noh": dict(type="water", col=((198, 218, 240), (240, 248, 255)), pat="ghost", brow=.02, mouth="open", jaw=.44, eye=(.36, .10, .15, .06), hair="ink", iris=(90, 220, 255)),
    "clay": dict(type="earth", col=((206, 104, 52), (240, 154, 92)), pat="haniwa", brow=.02, nose=.12, mouth="o", jaw=.12, sq=2.2, eye=(.36, .16, .13, .10), iris=(255, 230, 160)),
    "jade": dict(type="earth", col=((30, 158, 100), (128, 232, 170)), pat="jade", brow=.05, mouth="calm", jaw=.36, crest="gem"),
    "fox": dict(type="earth", col=((250, 238, 224), (255, 255, 250)), pat="fox", brow=.04, slant=.07, tilt=.10, nose=.0, muzzle=.34, mouth="fox", jaw=.62, ears=("fox", .50), eye=(.40, .14, .19, .05)),
    "stone": dict(type="stone", col=((126, 132, 150), (186, 192, 208)), pat="moss", brow=.16, nose=.20, cheek=.03, lips=.06, chin=.09, mouth="line", jaw=.05, sq=5., iris=(120, 220, 255), rim="stone"),
    "komainu": dict(type="stone", col=((84, 126, 176), (150, 192, 232)), pat="dog", brow=.13, slant=.05, tilt=.03, nose=.04, muzzle=.22, cheek=.07, mouth="fangs", jaw=.12, sq=3., ears=("dog", .30), curls="gold", eye=(.40, .18, .17, .09)),
    "shosuro": dict(type="silk", col=((52, 26, 84), (112, 56, 160)), pat="scorpion", brow=.07, slant=.08, tilt=.08, half=True, mouth="none", crest="fan"),
    "silk": dict(type="silk", col=((240, 120, 178), (255, 190, 222)), pat="flowers", brow=.02, tilt=.04, mouth="lips", jaw=.46, strands="m_silk"),
    "koomote": dict(type="silk", col=((250, 238, 228), (255, 252, 246)), pat="maiden", brow=.0, cheek=.09, mouth="lips", jaw=.38, eye=(.36, .06, .15, .035), hair="ink", iris=(30, 20, 30)),
}


def width(p, v):
    k = max(0., 1 - abs(v) ** p["sq"]) ** (1 / p["sq"])
    return p["w"] * k * (1 - p["jaw"] * max(0., -v - .05) ** 1.4)


def height(p, u, v):
    a = abs(u)
    ex, ey, ew, eh = p["eye"]
    y = p["depth"] * max(0., 1 - (.97 * u) ** 2) ** .5 * (1 - .35 * v * v)
    y += p["brow"] * g_(v, .32 + p["slant"] * (a - .4) * 2.2, .085) * g_(a, .40, .30)
    y -= .055 * g_(a, ex, ew * 1.1) * g_(v, ey + p["tilt"] * (a - ex) * 2, eh * 1.7)
    y += p["nose"] * g_(u, 0, .11 + .05 * max(0., .2 - v)) * max(0., min(1., (.30 - v) / .42)) * (1 if v > -.14 else exp(-((v + .14) / .055) ** 2))
    y += p["cheek"] * g_(a, .50, .20) * g_(v, -.10, .18)
    y += p["lips"] * g_(u, 0, .30) * (g_(v, -.39, .05) + g_(v, -.55, .05))
    y += p["chin"] * g_(u, 0, .28) * g_(v, -.80, .12)
    y += p["muzzle"] * g_(u, 0, .30) * g_(v, -.30, .26)
    return y


def paint(k, p):
    """the face, in (u, v): eyes, brows, mouth and the material's own marks"""
    rng = np.random.default_rng(len(k) * 7 + ord(k[0]))
    n = cloud(ord(k[0]) + len(k), S, 5)[..., None]
    a, b = np.array(p["col"][0], float), np.array(p["col"][1], float)
    yy, xx = np.mgrid[0:S, 0:S]
    pat = p["pat"]
    base = a * (1 - n) + b * n
    if pat == "grain":
        w = .5 + .5 * np.sin(xx * .11 + n[..., 0] * 14)
        base = a * (1 - w[..., None]) + b * w[..., None]
    elif pat in ("lacquer", "flames", "scorpion"):
        base = a + (b - a) * np.clip(1.1 - np.hypot(xx / S - .5, yy / S - .34) * 1.7, 0, 1)[..., None]
    elif pat == "verdigris":
        m = np.clip((n - .55) * 6, 0, 1)
        base = base * (1 - m * .75) + np.array((70, 190, 160)) * m * .75
    elif pat == "streaks":
        s = .5 + .5 * np.sin(xx * .22 + n[..., 0] * 5)
        base = base * (.82 + .3 * s[..., None])
    elif pat == "jade":
        s = np.abs(np.sin(n[..., 0] * 16 + xx * .01)) ** 6
        base = base + 90 * s[..., None]
    elif pat == "ghost":
        base = base - 60 * np.clip(yy / S - .55, 0, 1)[..., None] * np.array((1.4, .8, .1))
    im = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    P = lambda u, v: ((u + 1) / 2 * S, (1 - v) / 2 * S)

    def poly(pts, col, both=True):
        for s in (1, -1) if both else (1,):
            d.polygon([P(s * u, v) for u, v in pts], fill=col)

    def ell(u, v, ru, rv, col, both=True):
        for s in (1, -1) if both and u else (1,):
            x, y = P(s * u, v)
            d.ellipse((x - ru * S / 2, y - rv * S / 2, x + ru * S / 2, y + rv * S / 2), fill=col)

    def line(pts, col, w=6, both=True):
        for s in (1, -1) if both else (1,):
            d.line([P(s * u, v) for u, v in pts], fill=col, width=w, joint="curve")
    if pat == "plates":
        line([(0, 1), (0, .34)], (54, 60, 76), 8, False)
        line([(.95, .02), (.62, -.05), (.55, -.9)], (54, 60, 76), 7)
        for u, v in ((.78, .28), (.72, -.2), (.68, -.5), (.12, .8), (.5, .72)):
            ell(u, v, .05, .05, (226, 232, 244))
    if pat == "leaves":
        for i in range(90):
            u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
            if abs(u) < .62 and -.7 < v < .3:
                continue
            x, y = P(u, v)
            d.line((x, y, x + rng.uniform(-6, 6), y + 34), fill=((46, 128, 62), (232, 250, 150))[i % 2], width=8)
    if pat == "flames":
        for u, h in ((.86, .50), (.66, .30), (.46, .16)):
            poly([(u - .13, -1), (u - .10, -.6), (u, -.6 + h), (u + .05, -.62), (u + .13, -1)], GOLD)
        poly([(0, 1), (.10, .62), (0, .40), (-.10, .62)], GOLD, False)
        poly([(.22, 1), (.30, .74), (.24, .56), (.40, .74), (.44, 1)], GOLD)
    if pat == "embers":
        for i in range(46):
            u, v = rng.uniform(-.95, .95), rng.uniform(-.95, .95)
            pts = [(u, v)]
            for j in range(3):
                pts.append((pts[-1][0] + rng.uniform(-.09, .09), pts[-1][1] + rng.uniform(-.10, .10)))
            line(pts, (255, (120, 170, 220)[i % 3], 30), 5, False)
    if pat == "blots":
        for u, v, r in ((-.62, .55, .32), (-.40, .80, .22), (.70, -.45, .24), (.52, -.72, .12), (.30, .86, .10), (-.82, .10, .13), (-.16, .93, .08)):
            ell(u, v, r, r * .9, (18, 28, 72), False)
            for i in range(5):
                t = rng.uniform(0, 6.28)
                ell(u + cos(t) * r * 1.1, v + sin(t) * r * 1.0, r * .22, r * .22, (18, 28, 72), False)
        line([(-.62, .55), (-.58, .05), (-.60, -.3)], (18, 28, 72), 11, False)
    if pat == "streaks":
        for u in (.28, .42, .56):
            line([(u, .02), (u + .02, -.62 + .3 * (u == .28))], (226, 246, 255), 9)
    if pat == "crack":
        line([(.05, 1), (-.06, .7), (.09, .45), (-.03, .2), (.12, -.1), (.02, -.4), (.10, -1)], (70, 26, 96), 9, False)
        line([(.09, .45), (.34, .52), (.5, .74)], (70, 26, 96), 6, False)
    if pat == "moss":
        m = cloud(77, S, 7) > .56
        m &= (yy < S * .30) | (xx < S * .20)
        q = np.array(im); q[m] = (q[m] * .35 + np.array((86, 176, 70)) * .65).astype("uint8")
        im = Image.fromarray(q); d = ImageDraw.Draw(im)
    if pat == "fox":
        poly([(.95, .5), (.55, .55), (.66, .22), (.95, .1)], (255, 138, 40))
        poly([(0, .95), (.16, .60), (0, .34), (-.16, .60)], RED, False)
        line([(.70, -.02), (.42, -.10), (.34, -.20)], RED, 11)
        line([(.72, -.16), (.50, -.22), (.42, -.30)], RED, 9)
    if pat == "dog":
        for u, v in ((.80, -.30), (.74, .52), (.44, .82)):
            ell(u, v, .15, .13, (250, 206, 84)); ell(u, v, .08, .07, p["col"][0])
    if pat == "scorpion":
        line([(0, .92), (0, .52)], GOLD, 15, False)
        line([(0, .78), (.16, .86), (.30, .76), (.26, .66)], GOLD, 10)
        line([(0, .62), (.18, .60), (.28, .50)], GOLD, 8)
        line([(.96, .30), (.70, .42), (.42, .40), (.16, .28)], GOLD, 9)
    if pat == "flowers":
        for u, v, r in ((.72, .50, .10), (.42, .78, .08), (.78, -.18, .07), (.60, -.52, .09)):
            for i in range(5):
                t = 2 * pi * i / 5 + .3
                ell(u + cos(t) * r, v + sin(t) * r * .9, r * .75, r * .7, (255, 250, 252))
            ell(u, v, r * .5, r * .45, GOLD)
    if pat == "jade":
        line([(.9, .34), (.5, .48), (.2, .40)], GOLD, 8)
    if pat == "maiden" or pat == "ghost":
        poly([(0, 1), (0, .80), (.30, .74), (.62, .56), (.86, .20), (.99, -.2), (1, 1)], INK)
        line([(0, 1), (0, .80)], (236, 226, 220), 5, False)
        ell(.34, .56, .13, .055, (92, 76, 84))
    if pat == "haniwa":
        line([(.9, -.22), (.62, -.24), (.44, -.36)], (196, 40, 24), 14)
        line([(-1, .72), (1, .72)], (150, 62, 28), 12, False)
        for u in np.linspace(-.9, .9, 10):
            ell(u, .84, .05, .05, (150, 62, 28), False)
    # cheeks and brows
    if pat in ("maiden", "flowers"):
        ov = Image.new("RGB", im.size, (255, 120, 130)); m = Image.new("L", im.size, 0); dm = ImageDraw.Draw(m)
        for s in (-1, 1):
            x, y = P(s * .52, -.16); dm.ellipse((x - 60, y - 44, x + 60, y + 44), fill=110)
        im = Image.composite(ov, im, m.filter(ImageFilter.GaussianBlur(20))); d = ImageDraw.Draw(im)
    if p["brow"] > .045:
        c = {"oni": GOLD, "hannya": (120, 50, 40), "tengu": INK, "giseiki": (255, 160, 40), "stone": (86, 92, 110), "jade": GOLD, "shosuro": GOLD, "komainu": GOLD}.get(k, INK)
        s_ = p["slant"]
        poly([(.10, .30 - s_ * .75), (.20, .37 - s_ * .5), (.46, .42 + s_ * .25), (.72, .37 + s_ * .8), (.50, .33 + s_ * .25), (.24, .28 - s_ * .5)], c)
    # eyes: a dark almond, a bright iris
    ex, ey, ew, eh = p["eye"]
    t = p["tilt"]
    if pat in ("haniwa", "crack"):
        ell(ex, ey, ew, eh * 1.25, INK)
        ell(ex, ey, ew * .34, eh * .45, p["iris"])
    else:
        al = [(ex - ew, ey - t * 1.1), (ex - ew * .4, ey + eh * 1.3 - t * .3), (ex + ew * .4, ey + eh * 1.3 + t * .5), (ex + ew, ey + t * 1.5),
              (ex + ew * .4, ey - eh * 1.1 + t * .5), (ex - ew * .4, ey - eh * 1.2 - t * .5)]
        grow = lambda q, f: [(ex + (u - ex) * f, ey + (v - ey) * f) for u, v in q]
        poly(grow(al, 1.28), GOLD if k in ("oni", "hannya", "komainu", "jade", "lacquer", "shosuro") else INK)
        poly(al, INK if k != "hannya" else (255, 226, 110))
        ell(ex - .01, ey + .01, eh * 1.15, eh * 1.15, p["iris"] if k != "hannya" else INK)
        ell(ex - .01, ey + .01, eh * .45, eh * .5, INK if k != "hannya" else (255, 250, 220))
    # the mouth
    m = p["mouth"]
    if m == "line":
        line([(-.30, -.48), (0, -.46), (.30, -.48)], INK, 13, False)
    elif m == "calm":
        poly([(-.26, -.44), (0, -.38), (.26, -.44), (0, -.56)], (150, 40, 34), False); line([(-.30, -.44), (0, -.46), (.30, -.44)], INK, 7, False)
    elif m == "sad":
        line([(-.26, -.56), (-.12, -.47), (.12, -.47), (.26, -.56)], INK, 13, False)
    elif m == "smirk":
        poly([(-.34, -.42), (-.06, -.50), (.36, -.32), (.10, -.60)], INK, False); poly([(-.20, -.46), (-.04, -.51), (.24, -.42), (.06, -.55)], IVORY, False)
    elif m == "open":
        ell(0, -.50, .17, .09, (170, 40, 60)); ell(0, -.50, .13, .055, INK); poly([(-.10, -.47), (.10, -.47), (.08, -.485), (-.08, -.485)], IVORY, False)
    elif m == "o":
        ell(0, -.48, .13, .13, INK)
    elif m == "lips":
        poly([(-.13, -.46), (-.05, -.415), (0, -.43), (.05, -.415), (.13, -.46), (0, -.54)], RED, False); line([(-.12, -.465), (.12, -.465)], (110, 10, 24), 5, False)
    elif m == "grille":
        poly([(-.36, -.36), (.36, -.36), (.28, -.66), (-.28, -.66)], INK, False)
        for u in (-.24, -.12, 0, .12, .24):
            line([(u, -.37), (u * .86, -.65)], (206, 214, 232), 9, False)
    elif m == "frown":
        poly([(-.34, -.58), (-.16, -.44), (.16, -.44), (.34, -.58), (0, -.54)], INK, False)
    elif m == "fox":
        ell(0, -.24, .09, .055, INK); line([(0, -.28), (0, -.42), (.22, -.38), (.34, -.30)], INK, 9); line([(0, -.42), (.16, -.50)], RED, 9)
        for v in (-.24, -.32):
            line([(.34, v), (.72, v + .05)], INK, 4)
    elif m in ("fangs", "wide"):
        q = [(-.50, -.32), (-.24, -.40), (0, -.37), (.24, -.40), (.50, -.32), (.34, -.66), (0, -.74), (-.34, -.66)]
        poly([(u * 1.12, -.5 + (v + .5) * 1.18) for u, v in q], (206, 28, 36) if k != "oni" else INK, False); poly(q, (70, 8, 18), False)
        for i in range(-4, 5):
            u = i * .095
            d.rectangle((*P(u - .040, -.385 - .0 * abs(i)), *P(u + .040, -.455)), fill=GOLD if m == "wide" else IVORY)
            d.rectangle((*P(u * .8 - .034, -.62), *P(u * .8 + .034, -.67)), fill=GOLD if m == "wide" else IVORY)
        poly([(.30, -.36), (.42, -.35), (.35, -.60)], IVORY)
        poly([(.22, -.70), (.33, -.68), (.27, -.50)], IVORY)
        if pat == "dog":
            ell(0, -.22, .15, .08, INK)
    save("m_" + k, im.filter(ImageFilter.GaussianBlur(.6)))


def ribbon(g, pts, w0, w1, m, flat=(1, 0, 0)):
    """a two-sided strip along pts"""
    n = len(pts) - 1
    F = np.array(flat, float)
    for i in range(n):
        a, b = np.array(pts[i], float), np.array(pts[i + 1], float)
        wa, wb = (w0 + (w1 - w0) * i / n) / 2, (w0 + (w1 - w0) * (i + 1) / n) / 2
        q = [tuple(a - F * wa), tuple(a + F * wa), tuple(b + F * wb), tuple(b - F * wb)]
        uv = [(0, 1 - i / n), (1, 1 - i / n), (1, 1 - (i + 1) / n), (0, 1 - (i + 1) / n)]
        g.quad(q, uv, m)
        g.quad(q[::-1], uv[::-1], m)


def horn(g, base, tip, bend, r, m, n=8, k=7):
    """a tapering bent cone from base to tip"""
    A, T, C = (np.array(v, float) for v in (base, tip, bend))
    P = [(1 - t) ** 2 * A + 2 * t * (1 - t) * C + t * t * T for t in np.linspace(0, 1, k + 1)]
    R = []
    for i in range(k + 1):
        d = P[min(i + 1, k)] - P[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        s = np.cross(d, (0, 1, 0)); s /= np.linalg.norm(s); t = np.cross(s, d)
        rr = max(.004, r * (1 - i / k) ** .8)
        R.append([tuple(P[i] + rr * (cos(2 * pi * j / n) * s + sin(2 * pi * j / n) * t)) for j in range(n)])
    for i in range(k):
        for j in range(n):
            q = [R[i][j], R[i][(j + 1) % n], R[i + 1][(j + 1) % n], R[i + 1][j]]
            c = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0]))
            out = np.mean(q, axis=0) - (P[i] + P[i + 1]) / 2
            uv = [(j / n, i / k), ((j + 1) / n, i / k), ((j + 1) / n, (i + 1) / k), (j / n, (i + 1) / k)]
            g.quad(q if np.dot(c, out) > 0 else q[::-1], uv if np.dot(c, out) > 0 else uv[::-1], m)


def ball(g, at, r, m, n=8, k=5):
    lathe(g, [(r * sin(pi * i / k), -r * cos(pi * i / k)) for i in range(k + 1)], m, n, at)


H = 1.0                                                                   # half the height of a face


def mask(k, spec):
    p = {**D, **spec}
    paint(k, p)
    g, m = Geometry(), "m_" + k
    nu, nv = 30, 36
    lo = -.18 if p["half"] else -.985
    U = np.linspace(-1, 1, nu + 1)
    V = np.linspace(lo, .985, nv + 1)

    def low(u):                                                          # (the half-mask's lower edge follows the cheek)
        return .10 * (1 - abs(u)) ** 2 * -1 + .05 * cos(u * 9) if p["half"] else 0.
    P = lambda u, v: (u * width(p, v) * H, -height(p, u, v), (v + (low(u) * max(0., (.2 - v) / .38) if p["half"] else 0)) * H)
    grid = [[P(u, v) for u in U] for v in V]
    uv = lambda i, j: ((U[i] + 1) / 2, (V[j] + 1) / 2)
    for j in range(nv):
        for i in range(nu):
            g.quad([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]], [uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)], m)
    # the rim and the dark back
    ring = [grid[0][i] for i in range(nu + 1)] + [grid[j][nu] for j in range(1, nv + 1)] + [grid[nv][i] for i in range(nu - 1, -1, -1)] + [grid[j][0] for j in range(nv - 1, 0, -1)]
    n = len(ring)
    grow = lambda q, f, y: (q[0] * f, y(q[1]), q[2] * f + (.0 if not p["half"] else .35 * (1 - f)))
    A = [grow(q, 1.055, lambda y: y - .012) for q in ring]
    C = [grow(q, 1.055, lambda y: y + .10) for q in ring]
    for i in range(n):
        j = (i + 1) % n
        g.quad([A[i], A[j], ring[j], ring[i]], [(0, 0), (1, 0), (1, 1), (0, 1)], p["rim"])
        g.quad([C[i], C[j], A[j], A[i]], [(0, 0), (1, 0), (1, 1), (0, 1)], p["rim"])
    cen = np.mean(C, axis=0); cen = (0., float(cen[1]), float(cen[2]))
    for i in range(0, n - 1, 2):
        g.quad([C[(i + 2) % n], C[(i + 1) % n], C[i], cen], [(0, 0), (1, 0), (1, 1), (0, 1)], "black")
    # what each one grows
    for s in (-1, 1):
        if "horns" in p:
            mat, L = p["horns"]
            horn(g, (s * .40, -.14, .72), (s * .52, -.22, .86 + L), (s * .86, -.10, .86 + L * .4), .13, "m_" + mat if mat == "horn" else {"iron": "steel", "gold": "gold"}[mat])
        if "ears" in p:
            kind, L = p["ears"]
            horn(g, (s * .50, -.10, .66), (s * (.72 if kind == "fox" else .98), -.08, .72 + L), (s * .66, -.10, .80 + L * .4), .24, m, 8, 5)
            horn(g, (s * .50, -.22, .70), (s * (.70 if kind == "fox" else .90), -.17, .62 + L), (s * .64, -.20, .76 + L * .4), .13, "crimson", 8, 4)
        if "tufts" in p:
            for i in range(5):
                horn(g, (s * (.30 + i * .10), -.40 + .02 * i, .36 + .02 * i), (s * (.62 + i * .13), -.42, .62 - .03 * i), (s * (.44 + i * .12), -.52, .54), .045, p["tufts"], 5, 4)
        cord = [(s * .80, .02, .12), (s * .93, .05, -.06), (s * .95, .03, -.40), (s * .92, .02, -.72)]
        ribbon(g, cord, .055, .055, "crimson")
        lathe(g, [(.002, -.40), (.075, -.36), (.055, -.10), (.03, 0), (.002, .01)], "crimson", 8, (s * .92, .02, -.72))
        ball(g, (s * .92, .02, -.72), .055, "gold")
    if "beak" in p:
        horn(g, (0, -.42, .02), (0, -.44 - p["beak"], .16), (0, -.44 - p["beak"] * .5, .02), .135, m, 10, 8)
        ball(g, (0, -.44 - p["beak"] * .96, .15), .055, m, 10)
        for i in range(-3, 4):
            horn(g, (i * .10, -.30, -.78), (i * .13, -.30, -1.24 + abs(i) * .05), (i * .13, -.42, -1.0), .05, "white", 5, 4)
    if "crest" in p:
        if p["crest"] == "gem":
            ball(g, (0, -.40, .62), .11, "gold", 12); ball(g, (0, -.47, .62), .075, "crimson", 12)
        else:
            c = "m_leafg" if p["crest"] == "leaf" else "gold"
            for i in range(-3, 4):
                a = i * .30
                horn(g, (sin(a) * .16, -.20, .86), (sin(a) * .74, -.16, .84 + cos(a) * .62), (sin(a) * .40, -.26, .90 + cos(a) * .34), .075, c, 6, 5)
    if "crown" in p:
        for i in range(-4, 5):
            a = i * .27
            horn(g, (sin(a) * .62, -.10, .62 + cos(a) * .24), (sin(a) * 1.0, -.05, .62 + cos(a) * (.72 + .16 * (i % 2))), (sin(a + .12) * .84, -.22, .62 + cos(a) * .5), .12, p["crown"], 6, 6)
    if "curls" in p:
        for i in range(11):
            a = -2.0 + i * .4
            ball(g, (sin(a) * .90, .06, cos(a) * .98 + .02), .17, p["curls"] if i % 2 else m, 9)
    if "hair" in p or "strands" in p:
        mat = p.get("hair") or p["strands"]
        for i in range(-6, 7):
            a = i * .23
            x0, z0 = sin(a) * .84, cos(a) * 1.0
            L = (1.9 if "hair" in p else 1.25) - .25 * (abs(i) % 3)
            if abs(i) < 2 and "hair" not in p:
                continue
            pts = [(x0 * .8, .02, z0 * .95), (x0 * 1.05, .04, z0 * .8)] + [(x0 * (1.12 + .04 * sin(t * 5 + i)), .10 + .08 * sin(t * 4 + i), z0 * .8 - t * L) for t in np.linspace(.12, 1, 7)]
            ribbon(g, pts, .20 if "hair" in p else .13, .05, mat)
    export("mini_mask_" + k, g, MATS(g), smooth_materials=(m, "gold", "steel", "crimson"))
    B.MADE.append("mask_" + k)
    return g


def MATS(g):
    shiny = {"steel": .3, "gold": .32, "lacquer": .3, "jade": .35, "black": .5, "m_jade": .3, "m_lacquer": .28, "m_oni": .3, "m_iron": .35, "m_bronze": .35, "m_shosuro": .35}
    return {k: ("mini_%s.png" % k, shiny.get(k, .85)) for k in dict.fromkeys(g.materials)}


# ------------------------------------------------------------------------------------------------ tails, barbs, theatre
def spirits():
    for t, c in TYPES.items():
        a = np.linspace(0, 1, 128)[:, None, None]
        im = np.array((255, 252, 236), float) * (1 - a) ** 3 + np.array(c, float) * (1 - (1 - a) ** 3) * (1 - .25 * a)
        e = np.abs(np.linspace(-1, 1, 64))[None, :, None] ** 6
        save("m_tail_" + t, np.broadcast_to(im, (128, 64, 3)) * (1 - e) + np.array(GOLD) * e)
        g = Geometry()                                                     # long ribbons that stream out behind the face
        for i in range(9):
            q = -1.25 + i * .3125
            pts = [(sin(q) * (.34 + .55 * s) + .10 * sin(s * 6 + i), .10 + 1.55 * s, -.05 + cos(q) * (.30 + .30 * s) - .50 * s * s + .13 * sin(s * 7 + i * 1.7)) for s in np.linspace(0, 1, 11)]
            ribbon(g, pts, .22, .02, "m_tail_" + t, (cos(q), 0, -sin(q)))
        export("mini_spirit_" + t, g, MATS(g)); B.MADE.append("spirit_" + t)
        g = Geometry()                                                     # the barb: a needle of the same stuff
        lathe(g, [(.002, -.34), (.05, -.16), (.075, 0), (.05, .12), (.002, .22)], "m_tail_" + t, 6)
        export("mini_orb_" + t, g, MATS(g)); B.MADE.append("orb_" + t)


def screens():
    """six gold panels: a red sun, a pine, maple leaves, a violet ridge"""
    w, h = 1536, 512
    n = cloud(31, 512, 9)
    gold = np.array((255, 206, 70)) + np.array((10, 34, 60)) * np.tile(n, (1, 3))[..., None]
    for x in range(0, w, 64):
        gold[:, x:x + 2] *= .90
    for y in range(0, h, 64):
        gold[y:y + 2] *= .90
    im = Image.fromarray(np.clip(gold, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    d.ellipse((620, 60, 900, 340), fill=(244, 40, 34))
    rng = np.random.default_rng(8)
    for base, col in ((330, (164, 96, 226)), (390, (118, 58, 176)), (445, (72, 38, 126))):
        pts = [(0, h)]
        y = base
        for x in range(0, w + 32, 32):
            y = base + 46 * sin(x * .006 + base) + 16 * sin(x * .021 + base)
            pts.append((x, y))
        d.polygon(pts + [(w, h)], fill=col)
    for x0, s in ((150, 1), (1390, -1)):
        d.line([(x0, 512), (x0 + s * 34, 360), (x0 - s * 6, 250), (x0 + s * 60, 130)], fill=(62, 34, 34), width=26, joint="curve")
        for bx, by in ((60, 120), (130, 170), (-50, 230), (90, 270), (10, 90), (-70, 150)):
            x, y = x0 + s * bx, by
            for r in range(26):
                u, v = x + rng.normal(0, 46), y + rng.normal(0, 15)
                d.ellipse((u - 17, v - 8, u + 17, v + 8), fill=((26, 116, 70), (60, 162, 84), (18, 84, 62))[r % 3])
    for i in range(130):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h * .85), rng.uniform(5, 11)
        c = ((232, 52, 32), (255, 108, 36), (255, 206, 60))[i % 3]
        d.polygon([(x + cos(t * pi / 5) * r * (1 if t % 2 == 0 else .45), y + sin(t * pi / 5) * r * (1 if t % 2 == 0 else .45)) for t in range(10)], fill=c)
    for k in range(6):
        im.crop((k * 256, 0, k * 256 + 256, 512)).save(B.WORK / ("tex/mini_m_screen%d.png" % k))


def curtain():
    im = np.zeros((512, 512, 3))
    xx = np.arange(512)
    f = .72 + .30 * np.sin(xx * 2 * pi / 64) + .06 * np.sin(xx * 2 * pi / 21)
    im[:] = np.array((116, 40, 164))[None, None] * f[None, :, None]
    im[-60:-30] = np.array(GOLD)[None, None] * f[None, :, None]
    save("m_curtain", im)
    # the Scorpion's floor cloth: black and red lacquer with a gold ring
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1.) * 2 - 1
    r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    c = np.zeros((n, n, 3)) + np.array((132, 12, 20))
    c += (cloud(5, 512, 6).repeat(2, 0).repeat(2, 1)[..., None] - .5) * 26
    petals = (r > .34 + .10 * np.abs(np.cos(a * 6))) & (r < .62)
    c[petals] = (164, 20, 26)
    c[(np.abs(r - .70) < .012) | (np.abs(r - .76) < .022) | (np.abs(r - .30) < .012)] = GOLD
    c[r > .80] = (52, 24, 70)
    c[(r > .80) & (np.mod(a * 24 / pi, 2) < 1) & (r < .92)] = (92, 40, 124)
    c[(np.abs(r - .93) < .012)] = GOLD
    save("m_floor", c)
    save("m_leafg", tint(41, (54, 140, 62), (154, 214, 90), 6, 128, 4))
    save("m_silk", tint(42, (246, 120, 186), (255, 214, 236), 5, 128, 2))
    save("m_ember", np.linspace(1, 0, 128)[:, None, None] * np.array((-10, 150, 20)) + np.array((255, 70, 20)) + np.zeros((128, 64, 3)))


def theatre():
    screens(); curtain()
    g = Geometry()
    ground(g, -16, 16, -12, 14, "wood", z=-.62, s=3.)
    lathe(g, [(7.0, -.62), (7.0, -.08), (7.12, -.08), (7.12, 0.), (6.9, 0.)], "black", 48, uv=20.)
    lathe(g, [(7.13, -.16), (7.16, -.12), (7.13, -.08)], "gold", 48, uv=20.)
    n = 48                                                                 # the round stage, its picture laid flat
    for i in range(0, n, 2):
        a = [2 * pi * (i + k) / n for k in range(3)]
        pts = [(0, 0)] + [(cos(t) * 6.95, sin(t) * 6.95) for t in a]
        g.quad([(x, y, 0.) for x, y in pts], [(.5 + x / 13.9, .5 + y / 13.9) for x, y in pts], "m_floor")
    # the folding screens, an arc behind the stage
    for k in range(6):
        x0, x1 = -9.6 + k * 3.2, -9.6 + (k + 1) * 3.2
        z = .55 if k % 2 == 0 else -.0
        y0, y1 = 9.2 - (x0 / 9.6) ** 2 * 3.2 + z * .8, 9.2 - (x1 / 9.6) ** 2 * 3.2 + (.55 - z) * .8
        g.quad([(x0, y0, -.62), (x1, y1, -.62), (x1, y1, 5.4), (x0, y0, 5.4)], [(0, 0), (1, 0), (1, 1), (0, 1)], "m_screen%d" % k)
        for zz in (-.62, 5.4):
            g.quad([(x0, y0 - .06, zz), (x1, y1 - .06, zz), (x1, y1 - .06, zz + .2), (x0, y0 - .06, zz + .2)], [(0, 0), (1, 0), (1, 1), (0, 1)], "lacquer")
        box(g, x0 - .06, x0 + .06, y0 - .1, y0 + .02, -.62, 5.6, "lacquer")
    # violet curtains, red posts, a beam of lanterns
    for i in range(16):
        a, b = -16 + i * 2., -14 + i * 2.
        g.quad([(a, 11, -.6), (b, 11, -.6), (b, 11, 11), (a, 11, 11)], [(0, 0), (1, 0), (1, 1), (0, 1)], "m_curtain")
    for s in (-1, 1):
        for i in range(9):
            a, b = -10 + i * 2.4, -7.6 + i * 2.4
            q = [(s * 15, a, -.6), (s * 15, b, -.6), (s * 15, b, 11), (s * 15, a, 11)]
            g.quad(q[::-1] if s > 0 else q, [(0, 0), (1, 0), (1, 1), (0, 1)] if s < 0 else [(0, 1), (1, 1), (1, 0), (0, 0)][::1], "m_curtain")
        box(g, s * 10.6 - .28, s * 10.6 + .28, 5.7, 6.26, -.62, 8.2, "lacquer")
        box(g, s * 10.6 - .36, s * 10.6 + .36, 5.62, 6.34, -.62, .1, "gold")
        box(g, s * 10.6 - .36, s * 10.6 + .36, 5.62, 6.34, 7.4, 7.6, "gold")
    box(g, -12, 12, 5.75, 6.2, 7.6, 8.2, "lacquer", bottom=True)
    for i in range(-4, 5):
        x = i * 2.3
        box(g, x - .02, x + .02, 5.9, 5.94, 6.95, 7.6, "gold")
        lathe(g, [(.16, -.52), (.36, -.38), (.42, -.12), (.42, .10), (.34, .34), (.16, .46)], "lantern", 12, (x, 5.92, 6.55))
        lathe(g, [(.17, .44), (.17, .54), (.002, .55)], "gold", 10, (x, 5.92, 6.55))
        lathe(g, [(.002, -.60), (.17, -.58), (.17, -.50)], "gold", 10, (x, 5.92, 6.55))
    export("mini_masks_stage", g, MATS(g)); B.MADE.append("masks_stage")


if __name__ == "__main__":
    B.pictures()
    spirits()
    theatre()
    for key, spec in MASKS.items():
        mask(key, spec)
    total = 0
    for q in B.MADE:
        for ext in (".pm", ".mdl"):
            f = B.ENV / ("mini_%s%s" % (q, ext))
            shutil.copyfile(B.WORK / f.name, f); total += f.stat().st_size
    for q in sorted((B.WORK / "tex").glob("mini_m_*.png")):
        shutil.copyfile(q, B.ENV / "tex" / q.name); total += q.stat().st_size
    print("%d models, %.1f MB" % (len(B.MADE), total / 1e6))
