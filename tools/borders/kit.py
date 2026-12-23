"""Pieces for the borders: tiled roofs with ridges and end tiles, walls, gables, halls. Materials are plain names; the maker of a
model gives each one its picture (PICTURES), so one shape serves every clan."""
from math import cos, pi, sin

import numpy as np

from .mesh import Mesh

TILE = 2.4                                                                  # metres of roof across one roof picture


def slope(g, p0, p1, q1, q0, sag=.10, n=4, mat="roof", col=(255, 255, 255)):
    """one roof face: ridge p0 -> p1, eave q0 -> q1 below it (seen from outside: ridge from left to right). A little hollow, as
    Japanese roofs are; the picture's rows of tiles run down the face."""
    p0, p1, q0, q1 = (np.asarray(v, float) for v in (p0, p1, q0, q1))
    L = np.linalg.norm(p1 - p0) if np.linalg.norm(p1 - p0) > np.linalg.norm(q1 - q0) else np.linalg.norm(q1 - q0)
    H = np.linalg.norm((q0 + q1 - p0 - p1) / 2)
    along = (q1 - q0) / max(np.linalg.norm(q1 - q0), 1e-6)
    pos, uv = [], []
    for i in range(n + 1):
        t = i / n
        a, b = p0 + (q0 - p0) * t, p1 + (q1 - p1) * t
        d = np.array((0, -sag * H * 4 * t * (1 - t), 0))
        for v in (a, b):
            pos.append(v + d)
            uv.append(((v - q0) @ along / TILE, t * max(1, round(H / 2.6))))
    tri = []
    for i in range(n):
        k = i * 2
        tri += [(k, k + 1, k + 3), (k, k + 3, k + 2)]
    g.tris(mat, pos, _out(pos, tri), uv, col)
    # the eave: a row of round end tiles as a thick lip, and the dark underside
    e = np.array((0, -.13, 0))
    P = [q0, q1, q1 + e, q0 + e]
    g.tris("ridge", P, _face(P, ((0, 1, 2), (0, 2, 3)), (q0 + q1 - p0 - p1) * (1, 0, 1)), ((0, 0), (L / .6, 0), (L / .6, .5), (0, .5)), col)


def _out(pos, tri):
    pos = np.asarray(pos, float)
    out = []
    for a, b, c in tri:
        out.append((a, b, c) if np.cross(pos[b] - pos[a], pos[c] - pos[a])[1] >= 0 else (a, c, b))
    return out


def _face(pos, tri, way):
    pos = np.asarray(pos, float)
    return [(a, b, c) if np.cross(pos[b] - pos[a], pos[c] - pos[a]) @ np.asarray(way, float) >= 0 else (a, c, b) for a, b, c in tri]


def ridge(g, a, b, r=.16, ends=True, gold=False):
    """the ridge: a white mortar course, a round row of tiles on it, and an ogre tile at each end"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
    s = np.cross((0, 1, 0), d)
    w = r * .95
    lo, hi = np.array((0, -.10, 0)), np.array((0, r * .75, 0))
    for q in (1, -1):
        P = [a + s * w * q + lo, b + s * w * q + lo, b + s * w * q + hi, a + s * w * q + hi]
        g.tris("plaster", P, _face(P, ((0, 1, 2), (0, 2, 3)), s * q), ((0, 0), (1, 0), (1, .1), (0, .1)))
    g.tube("ridge", a + hi, b + hi, r * 1.15, k=8, s=.6)
    if ends:
        for p, q in ((a, -d), (b, d)):
            horn(g, p + np.array((0, r * .6, 0)), q, r, "gold" if gold else "ridge")


def horn(g, p, d, r, mat):
    """an end tile: a broad plate with a point that curls up"""
    s = np.cross((0, 1, 0), d)
    u = np.array((0, 1., 0))
    f = [p - s * r * 1.7 - u * r * 1.2, p + s * r * 1.7 - u * r * 1.2, p + s * r * 1.5 + u * r * .9, p + s * r * .45 + u * r * 2.4,
         p - s * r * .45 + u * r * 2.4, p - s * r * 1.5 + u * r * .9]
    front, back = [v + d * r * .7 for v in f], [v - d * r * .7 for v in f]
    fan = [(0, i, i + 1) for i in range(1, 5)]
    g.tris(mat, front, _face(front, fan, d), [(.5, .5)] * 6)
    g.tris(mat, back, _face(back, fan, -d), [(.5, .5)] * 6)
    m = sum(f) / 6
    for i in range(6):
        j = (i + 1) % 6
        P = [front[i], front[j], back[j], back[i]]
        g.tris(mat, P, _face(P, ((0, 1, 2), (0, 2, 3)), (f[i] + f[j]) / 2 - m), [(.5, .5)] * 4)


def fish(g, p, d, h=.9):
    """a golden shachihoko on the end of a keep's ridge: head down, tail up"""
    p, d = np.asarray(p, float), np.asarray(d, float)
    c = [p + d * h * a + np.array((0, h * b, 0)) for a, b in ((-.05, .05), (.12, .28), (.08, .55), (-.10, .80), (-.02, 1.05))]
    for (a, b), r in zip(zip(c, c[1:]), (.24, .20, .14, .08)):
        g.tube("gold", a, b, r * h, k=6, squash=.6)
    s = np.cross((0, 1, 0), d)
    for q in (1, -1):
        P = [c[3], c[4] + s * q * h * .34 + np.array((0, h * .18, 0)), c[4]]
        for w in (d, -d):
            g.tris("gold", P, _face(P, ((0, 1, 2),), w), [(.5, .5)] * 3)


def eave_roof(g, x0, x1, z0, z1, y1, out, y0, sides="nsew", inset=.0, tip=.18):
    """a skirt roof round the rectangle: from its top edge at height y1 outward by `out` down to y0; corners rise by tip. Hips get ridges."""
    i = inset
    a = [(x0 + i, z0 + i), (x1 - i, z0 + i), (x1 - i, z1 - i), (x0 + i, z1 - i)]
    b = [(x0 - out, z0 - out), (x1 + out, z0 - out), (x1 + out, z1 + out), (x0 - out, z1 + out)]
    A, B = [np.array((x, y1, z)) for x, z in a], [np.array((x, y0, z)) for x, z in b]
    for k, (u, v) in {"s": (0, 1), "e": (1, 2), "n": (2, 3), "w": (3, 0)}.items():
        if k not in sides:
            continue
        slope(g, A[u], A[v], B[v], B[u])
    for k, c in enumerate(("ws", "se", "en", "nw")):                        # corner k joins these two sides
        if c[0] in sides and c[1] in sides:
            q = A[k] + (B[k] - A[k]) * 1.02
            m = (A[k] + q) / 2 - np.array((0, .06 * abs(y1 - y0), 0))
            ridge(g, A[k] + (0, .05, 0), m + (0, .05, 0), .11, ends=False)
            ridge(g, m + (0, .05, 0), q + (0, .05 + tip, 0), .11, ends=False)
            horn(g, q + (0, .10 + tip, 0), (q - A[k]) * (1, 0, 1) / max(np.linalg.norm((q - A[k]) * (1, 0, 1)), 1e-6), .11, "ridge")


def gable(g, x0, x1, z0, z1, y0, rise, axis="x", over=.45, gold=False, ends=True, fishes=False):
    """a gabled roof over the rectangle (its eaves reach `over` past it); axis: the way the ridge runs"""
    X0, X1, Z0, Z1 = x0 - over, x1 + over, z0 - over, z1 + over
    yr = y0 + rise
    if axis == "x":
        zm = (z0 + z1) / 2
        slope(g, (X0, yr, zm), (X1, yr, zm), (X1, y0, Z0), (X0, y0, Z0))
        slope(g, (X1, yr, zm), (X0, yr, zm), (X0, y0, Z1), (X1, y0, Z1))
        r0, r1 = (X0, yr, zm), (X1, yr, zm)
        tri = [[(x, y0, z0), (x, y0, z1), (x, yr - .1, zm)] for x in (x0, x1)]
        way = ((-1, 0, 0), (1, 0, 0))
        barge = [[((X0 + .02) if x == x0 else X1 - .02, yr, zm), ((X0 + .02) if x == x0 else X1 - .02, y0, z)] for x in (x0, x1) for z in (Z0, Z1)]
    else:
        xm = (x0 + x1) / 2
        slope(g, (xm, yr, Z1), (xm, yr, Z0), (X0, y0, Z0), (X0, y0, Z1))
        slope(g, (xm, yr, Z0), (xm, yr, Z1), (X1, y0, Z1), (X1, y0, Z0))
        r0, r1 = (xm, yr, Z0), (xm, yr, Z1)
        tri = [[(x0, y0, z), (x1, y0, z), (xm, yr - .1, z)] for z in (z0, z1)]
        way = ((0, 0, -1), (0, 0, 1))
        barge = [[(xm, yr, (Z0 + .02) if z == z0 else Z1 - .02), (x, y0, (Z0 + .02) if z == z0 else Z1 - .02)] for z in (z0, z1) for x in (X0, X1)]
    if ends:
        for P, w in zip(tri, way):
            P = np.asarray(P, float)
            u = P - P[0]
            g.tris("plaster", P, _face(P, ((0, 1, 2),), w), np.c_[(u[:, 0] + u[:, 2]) / 2, -u[:, 1] / 2])
        for a, b in barge:
            g.tube("wood", a, b, .09, k=4, squash=1.4)
    ridge(g, r0, r1, .15 + min(rise, 4) * .02, gold=gold)
    if fishes:
        d = np.asarray(r1, float) - r0
        d /= np.linalg.norm(d)
        fish(g, np.asarray(r0, float) + d * .5 + (0, .2, 0), d, .8)
        fish(g, np.asarray(r1, float) - d * .5 + (0, .2, 0), -d, .8)


def walls(g, x0, x1, z0, z1, y0, y1, faces="nsew", post=2., windows=True, skirt=.0):
    """a plastered storey: dark posts and beams, barred windows"""
    g.box("plaster", x0, x1, y0, y1, z0, z1, s=2., faces=faces)
    t = .07
    for f in faces:
        L = (x1 - x0) if f in "ns" else (z1 - z0)
        n = max(1, round(L / post))
        for i in range(n + 1):
            c = L * i / n
            _strip(g, f, x0, x1, z0, z1, c - .08, c + .08, y0, y1, t, "wood")
        for a, b in ((y0, y0 + max(.16, skirt)), (y1 - .16, y1)):
            _strip(g, f, x0, x1, z0, z1, 0, L, a, b, t * .8, "wood")
        if windows and y1 - y0 > 1.1:
            for i in range(n):
                if i % 2 == 0 or n < 3:
                    c = L * (i + .5) / n
                    w, a, b = min(L / n * .28, .55), y0 + (y1 - y0) * .42, y0 + (y1 - y0) * .78
                    _strip(g, f, x0, x1, z0, z1, c - w, c + w, a, b, t * .6, "wood")
                    for k in range(3):
                        o = c - w + w * 2 * (k + .5) / 3
                        _strip(g, f, x0, x1, z0, z1, o - w * .17, o + w * .17, a + .06, b - .06, t * .9, "paper")


def _strip(g, f, x0, x1, z0, z1, a, b, y0, y1, t, mat):
    if f == "s":
        g.box(mat, x0 + a, x0 + b, y0, y1, z0 - t, z0, s=1.5, faces="swet")
    elif f == "n":
        g.box(mat, x0 + a, x0 + b, y0, y1, z1, z1 + t, s=1.5, faces="nwet")
    elif f == "w":
        g.box(mat, x0 - t, x0, y0, y1, z0 + a, z0 + b, s=1.5, faces="wsnt")
    else:
        g.box(mat, x1, x1 + t, y0, y1, z0 + a, z0 + b, s=1.5, faces="esnt")


def hall(g, x0, x1, z0, z1, y0, h, rise, axis=None, stone=0., faces="nsew", gold=False, fishes=False, over=.6, windows=True):
    """a one-storey building under a gabled roof, on a stone base"""
    axis = axis or ("x" if x1 - x0 >= z1 - z0 else "z")
    if stone:
        g.box("stone", x0 - .25, x1 + .25, y0 - .2, y0 + stone, z0 - .25, z1 + .25, s=2.6, faces=faces + "t")
    walls(g, x0, x1, z0, z1, y0 + stone, y0 + stone + h, faces, windows=windows)
    gable(g, x0, x1, z0, z1, y0 + stone + h, rise, axis, over=over, gold=gold, fishes=fishes)


def coped_wall(g, a, b, y0, h=1.9, t=.34, stone=.5, posts=True):
    """a plastered boundary wall with its own little tiled roof, from a to b (x, z), along x or along z"""
    (xa, za), (xb, zb) = a, b
    if abs(xb - xa) >= abs(zb - za):
        x0, x1, z0, z1, ax = min(xa, xb), max(xa, xb), za - t / 2, za + t / 2, "x"
    else:
        x0, x1, z0, z1, ax = xa - t / 2, xa + t / 2, min(za, zb), max(za, zb), "z"
    g.box("stone", x0 - .08, x1 + .08, y0 - .3, y0 + stone, z0 - .08, z1 + .08, s=2.2)
    g.box("plaster", x0, x1, y0 + stone, y0 + h, z0, z1, s=2.)
    L = max(x1 - x0, z1 - z0)
    if posts:
        n = max(1, round(L / 2.5))
        for i in range(n + 1):
            c = L * i / n
            for f in ("sn" if ax == "x" else "we"):
                _strip(g, f, x0, x1, z0, z1, c - .07, c + .07, y0 + stone, y0 + h, .05, "wood")
    gable(g, x0, x1, z0, z1, y0 + h, .42, ax, over=.36)


def gatehouse(g, x, z, y, w=5., deep=3., h=2.9, gold=True):
    """a roofed gate across a north-south road at (x, z): the way through stays open"""
    for s in (-1, 1):
        c = x + s * w / 2
        g.box("wood", c - .22, c + .22, y - .2, y + h, z - .25, z + .25, s=1.5)
        g.box("stone", c - .4, c + .4, y - .2, y + .3, z - .42, z + .42, s=1.5)
        g.box("wood", c - .15, c + .15, y - .2, y + h * .8, z + deep * .5, z + deep * .5 + .3, s=1.5)
    g.box("wood", x - w / 2 - .5, x + w / 2 + .5, y + h - .35, y + h, z - .2, z + .2, s=1.5, faces="nsewtb")
    g.box("accent", x - w / 2 - .3, x + w / 2 + .3, y + h - .72, y + h - .5, z - .14, z + .14, s=1.5, faces="nsewtb")
    gable(g, x - w / 2 - .3, x + w / 2 + .3, z - 1.1, z + deep * .6, y + h, 1.25, "x", over=.5, gold=gold)


def lantern(g, x, y, z, s=1.):
    """a stone lantern"""
    for x_, a, b, w in ((0, 0, .18, .26), (0, .18, .75, .11), (0, .75, .88, .24), (0, .88, 1.16, .17), (0, 1.16, 1.24, .32), (0, 1.24, 1.42, .14)):
        g.box("stone", x - w * s, x + w * s, y + a * s, y + b * s, z - w * s, z + w * s, s=1.5)
    g.box("gold", x - .10 * s, x + .10 * s, y + .92 * s, y + 1.12 * s, z - .18 * s, z + .18 * s, faces="ns")
