"""Sayo's herbalist robe, A219 (user 2026-12-23: "and an herbalist outfit for winning last one on hard", "let her do combo's of
items like cassie off of ocotpath travler 2 with the outfit").

Cut from the shared body like the mawashi (build_mawashi.py): a moss-green jacket with rolled sleeves over cream, a coat skirt
open in front, an embroidered apron, a leaf cape, and everything a healer who cooks carries: a strap of tonics across the
chest, a gourd, bundles of herbs, a satchel, a mortar.   ../venv/Scripts/python -X utf8 -E tools/build_herbalist.py [--preview]"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

import build_mawashi as bm
import paint_outfits as po
from build_mawashi import N, OUT, PROJECT, ramp, weave

CELL = {"torso": (0, 0, .5, .375), "arm": (.5, 0, 1, .1875), "leg": (.5, .1875, 1, .375), "foot": (0, .375, .125, .4375),
        "skirt": (0, .5, .5, .75), "apron": (.5, .375, .75, .625), "cape": (0, .75, .5, 1), "sash": (.5, .625, 1, .6875),
        "sleeve": (.75, .375, 1, .5), "roll": (.75, .5, 1, .5625), "strap": (.75, .5625, 1, .625), "inside": (.125, .375, .25, .4375)}
SW = {"leaf": (96, 170, 62), "mint": (142, 208, 96), "dark": (44, 98, 48), "berry": (214, 44, 50), "gourd": (232, 168, 70), "cork": (150, 100, 56),
      "gold": (252, 204, 84), "red": (240, 66, 74), "blue": (66, 158, 246), "violet": (170, 92, 230), "amber": (255, 176, 48), "teal": (52, 214, 178),
      "leather": (146, 88, 48), "stone": (164, 168, 178), "cream": (250, 240, 214), "pink": (252, 150, 178)}
for _i, _k in enumerate(SW):                                               # small cells: one colour each, lit from the top
    CELL["_" + _k] = (.5 + (_i % 8) / 16, .75 + (_i // 8) / 16, .5 + (_i % 8 + 1) / 16, .75 + (_i // 8 + 1) / 16)
bm.CELL.clear()
bm.CELL.update(CELL)
MOSS, DEEP, CREAM, TRIM, LEGS, SASH = (92, 158, 74), (40, 92, 58), (250, 240, 214), (252, 206, 92), (70, 62, 78), (206, 66, 58)


def out_of(P, centre):
    """does this grid's front face away from the centre line?"""
    a, b = P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1]
    n = np.cross(a, b)
    return (n * (P[:-1, :-1] - centre)).sum() > 0


def build():
    v, faces, bones, w = bm.body("female")
    f = np.concatenate((faces[0], faces[3]))
    M = bm.Mesh(bones)
    ix = {b: i for i, b in enumerate(bones)}
    part = np.zeros((len(v), 4))
    for b, i in ix.items():
        k = 1 if b[:4] in ("uppe", "fore", "hand") else 3 if b[:4] == "foot" else 2 if b[:4] in ("thig", "shin") else 0
        part[:, k] += w[:, i]
    x, y, z = v.T
    fc, pf = v[f].mean(1), part[f].mean(1)
    who = np.where(pf[:, 1] > .5, 1, np.where((pf[:, 2] + pf[:, 3] > .5) & (fc[:, 1] < 51), 2, 0))
    who[(fc[:, 1] < 6.2) & (who == 2)] = 3
    ar = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    _, same = np.unique(np.round(v, 2), axis=0, return_inverse=True)
    same = same.ravel()
    acc = np.zeros((same.max() + 1, 3))
    for k in range(3):
        np.add.at(acc, same[f[:, k]], ar)
    nn = acc[same]
    nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    body_ = 1 - part[:, 1]
    thick = .32 + .30 * ramp(y, 56, 66) * body_ + .28 * np.exp(-((y - 54) / 5) ** 2) * body_
    thick = np.where((part[:, 1] > .5) & (y < 63), .05 + .27 * ramp(y, 61, 63), thick)                   # (bare hands)
    g = v + nn * thick[:, None]
    for k, cell in enumerate(("torso", "arm", "leg", "foot")):
        t = f[who == k]
        p = v[t]
        side = np.sign(p[:, :, 2].mean(1))[:, None]
        if k == 0:
            a, h = np.arctan2(p[..., 2], p[..., 0] - .4), 1 - (p[..., 1] - 50) / 51
        elif k == 1:
            cy = np.interp(p[..., 1], (54, 62, 77, 93), (13.4, 13.2, 12.5, 11.5))
            a, h = np.arctan2((p[..., 2] * side - cy), p[..., 0] + .6), 1 - (p[..., 1] - 60) / 38
        else:
            cy = np.interp(p[..., 1], (0, 33, 59), (5.5, 5.5, 5.2))
            a = np.arctan2((p[..., 2] * side - cy), p[..., 0] + (1.8 if k == 2 else -.5))
            h = 1 - (p[..., 1] - 5) / 53 if k == 2 else 1 - p[..., 1] / 8
        a = np.where(a - a[:, :1] > math.pi, a - 2 * math.pi, np.where(a - a[:, :1] < -math.pi, a + 2 * math.pi, a))
        uv = np.stack((a / (2 * math.pi) + .5, h), -1).reshape(-1, 2)
        corner = t.ravel()
        full = np.concatenate((corner[:, None], np.round(uv * 2048).astype(int)), 1)
        _, first, back = np.unique(full, axis=0, return_index=True, return_inverse=True)
        M.add(g[corner[first]], uv[first], w[corner[first]], back.reshape(-1, 3), cell)

    core = np.unique(f)
    trunk = core[part[core, 1] < .3]
    near = lambda q, pool: w[pool[np.argmin(((g[pool] - q) ** 2).sum(1))]]
    pelvis = M.bone(1, pelvis=1.)[0]
    follow = lambda P, pool=trunk, share=1.: np.stack([(1 - share) * pelvis + share * near(q, pool) for q in np.asarray(P).reshape(-1, 3)])
    th = np.linspace(-math.pi, math.pi, 61)                                  # 0 = front (+x); the seam is behind

    def outline(lo, hi):
        q = g[trunk][(g[trunk, 1] > lo) & (g[trunk, 1] < hi)]
        d = np.stack((np.cos(th), np.sin(th)), 1)
        r = (q[:, (0, 2)] @ d.T).max(0)
        for _ in range(2):
            r = np.convolve(np.concatenate((r[-4:-1], r, r[1:4])), np.ones(7) / 7, "same")[3:-3]
        dr = np.gradient(r, th)
        return np.stack((r * d[:, 0] - dr * d[:, 1], r * d[:, 1] + dr * d[:, 0]), 1)

    def legs_at(zz, yy, front):
        """what hangs from the waist goes with the leg on its side, the middle with both"""
        n = len(zz)
        s = np.clip(zz / 3.2, -1, 1) * .5 + .5                                # 0 = N (-z), 1 = F (+z)
        k = np.clip((62 - yy) / 22, 0, 1) * front                              # how much of the thigh's turn it takes
        W = M.bone(n, pelvis=1.) * (1 - k)[:, None]
        return W + M.bone(n, thighF=1.) * (k * s)[:, None] + M.bone(n, thighN=1.) * (k * (1 - s))[:, None]

    def sheet(P, W, cell, centre, both=True):
        ok = out_of(P, centre)
        M.grid(P, W, cell, flip=not ok)
        if both:                                                              # the lining, a little further in
            q = P - centre
            q[..., 1] = 0
            inn = P - q / (np.linalg.norm(q, axis=-1, keepdims=True) + 1e-9) * .22
            M.grid(inn, W, "inside", flip=ok)

    # --- the coat's skirt: from the sash to the knee, open in front, a wave in its hem
    ring, hips = outline(60, 64), outline(51, 58)
    arc = np.linspace(.42, 2 * math.pi - .42, 57)                             # (the gap is in front)
    at = lambda R, a: np.stack([np.interp((a + math.pi) % (2 * math.pi) - math.pi, th, R[:, j]) for j in (0, 1)], 1)
    rows = []
    for h in np.linspace(0, 1, 13):
        yy = 63 - 33.5 * h
        base = at(ring, arc) * (1 - min(1, h * 4)) + at(hips, arc) * min(1, h * 4)
        d = base / np.linalg.norm(base, axis=1, keepdims=True)
        wave = np.sin(arc * 9) * .85 * h ** 1.4
        o = .9 + 5.6 * h ** 1.15 + wave
        rows.append(np.stack((base[:, 0] + d[:, 0] * o, yy + .9 * np.cos(arc * 9) * h - 2.0 * h * (1 - np.cos(arc)) / 2, base[:, 1] + d[:, 1] * o), 1))
    P = np.array(rows)
    q = P.reshape(-1, 3)
    sheet(P, legs_at(q[:, 2], q[:, 1], np.where(q[:, 0] > 0, .72, .5)), "skirt", np.array((-1., 45, 0)))

    # --- the apron in front of the gap
    zz = np.linspace(-1, 1, 13)
    rows = []
    for h in np.linspace(0, 1, 11):
        wide = 5.2 + 1.9 * h
        yy = 63.5 - 27 * h - 1.6 * h * zz ** 2 * -1 - 1.4 * (h > .99) * (1 - zz ** 2)
        front = np.interp(63.5 - 27 * h, (36, 50, 56, 63), (6.6, 7.3, 7.0, 6.6)) + 1.35 + 1.5 * h
        rows.append(np.stack((front - 1.5 * zz ** 2 + .3 * np.sin(zz * 9) * h, yy, zz * wide), 1))
    P = np.array(rows)
    q = P.reshape(-1, 3)
    sheet(P, legs_at(q[:, 2], q[:, 1], np.full(len(q), .80)), "apron", np.array((-6., 50, 0)))

    # --- the sash and its cord
    out = np.stack((np.gradient(ring[:, 1]), -np.gradient(ring[:, 0])), 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    out *= np.sign((out * ring).sum(1).mean())
    around = lambda o, yy: np.stack((ring[:, 0] + out[:, 0] * o, np.full(61, yy), ring[:, 1] + out[:, 1] * o), 1)
    P = np.stack([around(o, h) for h, o in ((60.9, .9), (61.1, 1.55), (62.6, 1.7), (64.2, 1.6), (65.8, 1.7), (67.1, 1.4), (67.4, .5))])
    W = follow(P, share=.45)
    M.grid(P, W, "sash", flip=not out_of(P, np.array((0., 64, 0))))
    c = around(1.95, 64.2)
    M.tube(c, .42, follow(c, share=.45), "_gold", 6)
    waist = lambda a: np.array((float(np.interp(a, th, ring[:, 0])), 0, float(np.interp(a, th, ring[:, 1]))))

    def ball(p, r, cell, W, tall=1., n=7):
        s = np.linspace(0, math.pi, n)
        path = np.stack((np.full(n, p[0]), p[1] - r * tall * np.cos(s), np.full(n, p[2])), 1)
        M.tube(path, np.maximum(r * np.sin(s), .03), np.repeat(W, n, 0), cell, 9, up=(0, 0, 1))

    def leaf(p, tip, wide, cell, W, up=(0, 1, 0)):
        """a leaf from p to its tip, folded along the middle, seen from both sides"""
        p, tip = np.asarray(p, float), np.asarray(tip, float)
        t = tip - p
        s = np.cross(t, up)
        s = np.cross(t, (1, 0, 0)) if np.linalg.norm(s) < .1 else s
        s /= np.linalg.norm(s)
        n = np.cross(s, t)
        n /= np.linalg.norm(n)
        rows = np.array([[p + t * h + s * wide * k * e + n * (abs(k) * -.22 * wide) for k in (-1, 0, 1)]
                         for h, e in ((0, .15), (.25, .85), (.5, 1), (.78, .62), (1, .03))])
        face = np.cross(rows[1, 0] - rows[0, 0], rows[0, 1] - rows[0, 0]) @ n > 0
        M.grid(rows, np.repeat(W, 15, 0), cell, flip=not face)
        M.grid(rows - n * .10, np.repeat(W, 15, 0), cell, flip=face)

    one = lambda **k: M.bone(1, **k)
    # the bow behind, with two long ends
    s = np.linspace(0, 1, 9)
    back = waist(math.pi)[0]
    for sg in (-1, 1):
        loop = np.stack((back - 2.6 - .9 * np.sin(s * math.pi), 64.5 + 3.2 * np.sin(s * math.pi) - 1.2 * s, sg * (.4 + 6.2 * s)), 1)
        M.tube(loop, .5 + 1.7 * np.sin(s * math.pi * .8 + .25), follow(loop, share=.4), "sash", 9, squash=.45)
        tail = np.stack((back - 3.2 - 2.2 * s, 63.5 - 19 * s, sg * (1.2 + 2.6 * s)), 1)
        M.tube(tail, .55 + .95 * s, legs_at(tail[:, 2], tail[:, 1], np.full(9, .5)), "sash", 8, squash=.22, up=(1, 0, 0))
    ball((back - 3.2, 64.3, 0), 1.35, "sash", one(pelvis=1.))

    # --- sleeves: loose to the elbow, rolled up over cream
    for sg, bone_u, bone_f in ((-1, "upperN", "foreN"), (1, "upperF", "foreF")):
        yy = np.linspace(91.5, 75.5, 9)
        mid = np.stack((np.interp(yy, (72, 78, 84, 90), (-2.4, -1.7, -1.6, -1.2)), yy, sg * np.interp(yy, (72, 78, 84, 90), (11.8, 11.2, 10.9, 10.7))), 1)
        r = np.interp(yy, (75.5, 80, 86, 91.5), (4.35, 4.1, 3.9, 3.5))
        W = np.stack([.75 * M.bone(1, **{bone_u: 1.})[0] + .25 * near(q + np.array((0, 0, sg * 2.5)), core[part[core, 1] > .4]) for q in mid])
        a = np.linspace(0, 2 * math.pi, 19)
        P = mid[:, None] + np.stack((np.cos(a) * r[:, None] * 1.02, 0 * r[:, None] * a, np.sin(a) * r[:, None] * .95), -1)
        P[..., 1] += np.sin(a * 3) * .25
        W = np.repeat(W, 19, 0)
        M.grid(P, W, "sleeve", flip=not out_of(P, mid.mean(0)))
        c = mid[-1] + np.stack((np.cos(a) * 3.75, .15 * np.sin(a * 5), np.sin(a) * 3.55), 1)
        M.tube(c, 1.05, np.repeat(W[-1:], 19, 0), "roll", 8)

    # --- the cape: two rows of leaves round the shoulders, and a soft collar
    arm_or_trunk = core[(y[core] > 80)]
    for layer, (y0, y1, n, wide) in enumerate(((94.6, 85.6, 15, 2.55), (97.2, 90.2, 13, 2.35))):
        for i in range(n):
            a = -math.pi + (i + .5 * layer) * 2 * math.pi / n + math.pi / n
            if abs(a) < .30:
                continue                                                      # (the collar opens in front)
            d = np.array((math.cos(a), 0, math.sin(a)))
            top = np.array((-1.6, y0 + (1.1 if a and abs(abs(a) - math.pi / 2) > .9 else 0), 0)) + d * np.array((4.4 + (1 - layer) * 1.0, 0, 5.2 + (1 - layer) * 3.4))
            low = np.array((-1.4, y1, 0)) + d * np.array((7.8 - layer * 1.1, 0, 16.4 - layer * 3.6))
            hit = np.linalg.norm((g[arm_or_trunk] - (top * .45 + low * .55)) * np.array((1, .6, 1)), axis=1)
            W0, W1 = near(top, arm_or_trunk), w[arm_or_trunk[hit.argmin()]]
            t = low - top
            sd = np.cross(t, d)
            sd /= np.linalg.norm(sd)
            nrm = np.cross(sd, t)
            nrm /= np.linalg.norm(nrm)
            nrm *= np.sign(nrm @ (d + np.array((0, .6, 0))))
            rows = np.array([[top + t * h + sd * wide * e * k + nrm * ((.8 + 2.3 * abs(d[2]) ** 2) * math.sin(h * math.pi) + .45 - .45 * abs(k) + .25 * layer) for k in (-1, -.5, 0, .5, 1)]
                             for h, e in ((0, .75), (.2, 1), (.45, 1.08), (.7, .86), (.88, .48), (1, .04))])
            Wp = np.repeat(np.stack([W0 * (1 - h) + W1 * h for h in (0, .2, .45, .7, .88, 1)]), 5, 0)
            ok = out_of(rows, np.array((-1.5, 84, 0)))
            u0, v0, u1, v1 = CELL["cape"]
            M.grid(rows, Wp, "cape", flip=not ok)
            M.grid(rows - nrm * .16, Wp, "inside", flip=ok)
    s = np.linspace(.36, 2 * math.pi - .36, 31)
    c = np.stack((-1.5 + 4.7 * np.cos(s), 97.6 + .9 * -np.cos(s), 5.1 * np.sin(s)), 1)
    M.tube(c, .95, np.repeat(one(chest=.7, neck=.3), 31, 0), "roll", 8)

    # --- the strap of tonics: from her left shoulder to the right hip
    front_x = lambda yy, zc: float(g[trunk][np.argmin((g[trunk, 1] - yy) ** 2 + (g[trunk, 2] - zc) ** 2 - 40 * (g[trunk, 0] > 0))][0])
    s = np.linspace(0, 1, 15)
    path = np.stack(([max(front_x(93 - 27 * q, 6.2 - 13.2 * q), 2.) for q in s], 93 - 27 * s, 6.2 - 13.2 * s), 1)
    path[:, 0] = np.convolve(np.concatenate(([path[0, 0]] * 2, path[:, 0], [path[-1, 0]] * 2)), np.ones(5) / 5, "same")[2:-2] + 1.0
    Ws = follow(path)
    M.tube(path, 1.25, Ws, "strap", 8, squash=.34, up=(1, 0, 0))
    tan = np.gradient(path, axis=0)
    for i, col in zip((3, 5, 7, 9, 11), ("red", "blue", "amber", "violet", "teal")):
        p, Wi = path[i], Ws[i:i + 1]
        o = p + np.array((1.15, 0, 0))
        ends = np.array([o + np.array((0, dy, dz)) for dy, dz in ((-2.0, -.55), (-1.9, -.52), (-.9, -.25), (.6, .15), (.95, .25), (1.25, .33), (1.9, .5))])
        M.tube(ends, (.25, .92, 1.02, .95, .5, .42, .42), np.repeat(Wi, 7, 0), "_" + col, 9, up=(1, 0, 0))
        M.tube(np.array((ends[-1] - (0, .1, 0), ends[-1] + (0, .75, .2))), .56, np.repeat(Wi, 2, 0), "_cork", 7, up=(1, 0, 0))

    # --- hanging from the sash
    def hip(a, o, yy):
        p = waist(a) * np.array((1, 0, 1))
        d = p / np.linalg.norm(p)
        return p + d * o + np.array((0, yy, 0)), d

    side_w = lambda sg, k=.45: one(**{"pelvis": 1 - k, "thighF" if sg > 0 else "thighN": k})
    p, d = hip(1.02, 5.0, 53.)                                                 # a gourd with a red cord
    prof = ((-4.4, .1), (-4.2, 1.5), (-3.2, 2.5), (-1.9, 2.8), (-.7, 2.3), (.4, 1.35), (1.2, 1.5), (2.3, 1.75), (3.3, 1.2), (3.9, .55), (4.5, .5))
    M.tube(np.array([p + np.array((0, h, 0)) for h, _ in prof]), [r for _, r in prof], np.repeat(side_w(1), len(prof), 0), "_gourd", 12, up=(1, 0, 0))
    M.tube(np.array([p + np.array((0, h, 0)) for h in (4.3, 5.3)]), .62, np.repeat(side_w(1), 2, 0), "_cork", 8, up=(1, 0, 0))
    a = np.linspace(0, 2 * math.pi, 13)
    M.tube(p + np.stack((1.5 * np.cos(a), .45 + 0 * a, 1.5 * np.sin(a)), 1), .32, np.repeat(side_w(1), 13, 0), "_berry", 6)
    M.tube(np.array((p + (0, .5, 0) + d * 1.4, p + d * .6 + (0, 5.5, 0), hip(1.02, 2.2, 63.5)[0])), .24, np.repeat(side_w(1, .2), 3, 0), "_berry", 6)
    for a0, cells, berries in ((-.98, ("leaf", "mint", "leaf"), 5), (-1.52, ("mint", "dark", "mint"), 0)):     # herbs, tied head down
        p, d = hip(a0, 3.4, 60.5)
        W = side_w(-1)
        M.tube(np.array((p + (0, 2.6, 0) - d * .8, p + (0, .6, 0), p - (0, .6, 0))), (.5, .85, .8), np.repeat(W, 3, 0), "_dark", 8, up=(1, 0, 0))
        M.tube(np.array((p + (0, .75, 0), p + (0, .05, 0))), 1.05, np.repeat(W, 2, 0), "_gold", 8, up=(1, 0, 0))
        side = np.cross(d, (0, 1, 0))
        for i in range(11):
            q = i / 10 * 2 - 1
            r = 6.0 + 2.6 * math.cos(q * 1.4) + (i % 3) * .7
            leaf(p - (0, .5, 0), p + side * q * 4.0 + d * (1.6 - .9 * (i % 2)) - np.array((0, r, 0)), 1.15, "_" + cells[i % 3], W, up=d)
        for i in range(berries):
            q = i / max(1, berries - 1) * 2 - 1
            ball(p + side * q * 2.4 + d * 2.1 - np.array((0, 4.6 + 1.6 * (i % 2), 0)), .62, "_berry", W, n=6)
    p, d = hip(-2.25, 3.4, 56.5)                                              # the satchel
    side = np.cross(d, (0, 1, 0))
    box = lambda o, sz, cell, W: [M.tube(np.array([o + np.array((0, h, 0)) for h in (-sz[1], -sz[1] * .9, sz[1] * .9, sz[1])]), (sz[0] * .82, sz[0], sz[0], sz[0] * .82),
                                         np.repeat(W, 4, 0), cell, 12, up=tuple(d), squash=sz[2] / sz[0])]
    box(p, (3.7, 3.3, 1.9), "_leather", side_w(-1, .3))
    box(p + d * .35 + (0, 1.7, 0), (3.95, 1.75, 2.0), "_cork", side_w(-1, .3))
    ball(p + d * 2.5 + (0, .5, 0), .62, "_gold", side_w(-1, .3), n=6)
    p, d = hip(2.25, 3.6, 57.)                                                # the mortar and its pestle
    prof = ((-2.6, .1), (-2.5, 1.7), (-2.1, 1.6), (-1.2, 2.3), (.4, 2.8), (1.8, 3.0), (1.9, 2.6), (.9, 2.3), (.7, .1))
    M.tube(np.array([p + np.array((0, h, 0)) for h, _ in prof]), [r for _, r in prof], np.repeat(side_w(1, .3), len(prof), 0), "_stone", 12, up=(1, 0, 0))
    M.tube(np.array((p + (0, .4, 0), p + d * .9 + (0, 3., .6), p + d * 1.7 + (0, 5.4, 1.2))), (.9, .5, .75), np.repeat(side_w(1, .3), 3, 0), "_cork", 8, up=(1, 0, 0))

    # --- a camellia where the cape closes
    c0 = np.array((front_x(91.5, 3.) + 1.7, 93.2, 4.2))
    W = near(c0, trunk)[None]
    for i in range(6):
        a = i * math.pi / 3
        leaf(c0, c0 + np.array((.55, 1.9 * math.cos(a), 1.9 * math.sin(a))), .98, "_pink", W, up=(1, 0, 0))
    ball(c0 + (.65, 0, 0), .55, "_gold", W, n=6)
    for sg in (-1, 1):
        leaf(c0 - (.2, 0, 0), c0 + np.array((.1, -1.6, sg * 2.9)), .85, "_leaf", W, up=(1, 0, 0))
    return M


# --- cloth ---------------------------------------------------------------------------------------------------------------
def sprig(d, x, y, s, col, vein, turn=0.):
    """an embroidered twig with pairs of leaves"""
    c, sn = math.cos(turn), math.sin(turn)
    P = lambda a, b: (x + (a * c - b * sn) * s, y + (a * sn + b * c) * s)
    d.line([P(0, 1.2), P(0, -1.1)], fill=vein, width=max(2, int(s * .10)))
    for i, h in enumerate((.75, .2, -.35)):
        r = .85 - .16 * i
        for sg in (-1, 1):
            d.polygon([P(0, h), P(sg * r * .45, h - .42), P(sg * r, h - .45), P(sg * r * .62, h - .08)], fill=col)
            d.line([P(0, h), P(sg * r * .9, h - .40)], fill=vein, width=max(1, int(s * .05)))
    d.polygon([P(0, -1.75), P(.26, -1.25), P(0, -.85), P(-.26, -1.25)], fill=col)


def paint():
    rng = np.random.default_rng(3)
    S = 2                                                                     # painted twice as large, then scaled: smooth edges
    im = Image.new("RGB", (N, N), MOSS)
    im2 = Image.new("RGB", (N * S, N * S), MOSS)

    def cell(name):
        x0, y0, x1, y1 = CELL[name]
        return int(x0 * N * S), int(y0 * N * S), int(x1 * N * S), int(y1 * N * S)

    def put(name, a):
        x0, y0, x1, y1 = cell(name)
        im2.paste(a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).astype("u1")), (x0, y0))

    def size(name):
        x0, y0, x1, y1 = cell(name)
        return x1 - x0, y1 - y0

    grid = lambda w, h: np.mgrid[0:h, 0:w]
    img = lambda a: Image.fromarray(np.clip(a, 0, 255).astype("u1"))

    w, h = size("torso")
    a = weave(w, h, MOSS, rng, 7)
    yy, xx = grid(w, h)
    u, y = xx / w - .5, 101 - 51 * yy / h
    A = np.abs(u)
    v_line = 80 + A * 125
    neck, collar = (y > v_line + 1.8) & (A < .17), (np.abs(y - v_line) < 2.4) & (A < .175)
    a[neck] = weave(w, h, CREAM, rng, 4)[neck]
    a[collar] = weave(w, h, DEEP, rng, 4)[collar]
    a[(np.abs(np.abs(y - v_line) - 2.4) < .35) & (A < .175)] = TRIM
    a[(y > 97.5)] = CREAM
    a[(np.abs(u - .012) < .004) & (y < 80)] = np.array(MOSS) * .7
    a[y < 60] = np.array(LEGS)
    i = img(a)
    d = ImageDraw.Draw(i)
    put("torso", i)

    w, h = size("arm")
    a = weave(w, h, CREAM, rng, 5)
    yy, xx = grid(w, h)
    q = yy / h                                                               # shoulder 0, wrist 1
    a[q < .52] = weave(w, h, MOSS, rng, 7)[q < .52]
    fore = q > .70
    a[fore] = weave(w, h, DEEP, rng, 5)[fore]                                # arm guards, laced
    lace = fore & (q < .96) & (np.abs(((yy / h * 30 + np.abs(xx / w * 8 % 2 - 1) * 1.6) % 2) - 1) < .16)
    a[lace] = TRIM
    a[(np.abs(q - .705) < .012) | (np.abs(q - .965) < .014)] = TRIM
    a[q > .985] = bm.SKIN
    put("arm", a)

    w, h = size("leg")
    a = weave(w, h, LEGS, rng, 5)
    yy, xx = grid(w, h)
    q, u = yy / h, xx / w - .5
    shin = q > .56                                                           # tall soft boots
    a[shin] = weave(w, h, (156, 98, 56), rng, 6)[shin]
    a[(q > .545) & (q < .60)] = weave(w, h, CREAM, rng, 4)[(q > .545) & (q < .60)]
    for c in (.70, .82, .94):
        a[np.abs(q - c) < .012] = (92, 56, 34)
        a[(np.abs(q - c) < .020) & (np.abs(u) < .035)] = TRIM
    put("leg", a)
    w, h = size("foot")
    a = weave(w, h, (156, 98, 56), rng, 6)
    a[int(h * .78):] = (78, 48, 32)
    put("foot", a)

    w, h = size("skirt")
    yy, xx = grid(w, h)
    q = yy / h
    a = weave(w, h, MOSS, rng, 7) * (1.06 - .20 * q)[..., None]
    a *= (1 + .07 * np.cos(xx / w * 2 * math.pi * 9 * .867))[..., None]      # its folds
    i = img(a)
    d = ImageDraw.Draw(i)
    d.rectangle((0, h * .80, w, h), fill=DEEP)
    for k in range(13):
        sprig(d, w * (k + .5) / 13, h * .905, h * .062, (142, 208, 96), TRIM, .35 * (-1) ** k)
    for c in (.795, .985):
        d.line((0, h * c, w, h * c), fill=TRIM, width=int(h * .012))
    d.line((0, 0, 0, h), fill=TRIM, width=int(w * .014))
    d.line((w - 1, 0, w - 1, h), fill=TRIM, width=int(w * .014))
    put("skirt", i)

    w, h = size("apron")
    i = img(weave(w, h, CREAM, rng, 6))
    d = ImageDraw.Draw(i)
    m = int(w * .035)
    d.rectangle((m, m, w - m, h - m), outline=(210, 74, 62), width=int(w * .016))
    d.rectangle((m * 2, m * 2, w - m * 2, h - m * 2), outline=TRIM, width=int(w * .008))
    d.rounded_rectangle((w * .24, h * .26, w * .76, h * .56), 18, fill=(238, 222, 184), outline=(150, 112, 70), width=5)      # the pocket
    for x_, c, k in ((.36, (96, 170, 62), .0), (.50, (142, 208, 96), -.15), (.63, (44, 98, 48), .2)):
        sprig(d, w * x_, h * .22, w * .085, c, (60, 110, 50), k)
    d.rounded_rectangle((w * .24, h * .30, w * .76, h * .56), 18, fill=(238, 222, 184), outline=(150, 112, 70), width=5)
    d.line((w * .24, h * .335, w * .76, h * .335), fill=(210, 74, 62), width=5)
    for q in (0, 1, 2, 3, 4):                                                 # a flower on the pocket
        a_ = q * 2 * math.pi / 5 - math.pi / 2
        cx, cy, r = w * .5 + math.cos(a_) * w * .05, h * .455 + math.sin(a_) * w * .05, w * .038
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 130, 160))
    d.ellipse((w * .5 - w * .024, h * .455 - w * .024, w * .5 + w * .024, h * .455 + w * .024), fill=TRIM)
    sprig(d, w * .30, h * .80, w * .10, (96, 170, 62), (44, 98, 48), .5)
    sprig(d, w * .70, h * .80, w * .10, (96, 170, 62), (44, 98, 48), -.5)
    for x_, y_ in ((.46, .84), (.54, .82), (.50, .88)):
        r = w * .024
        d.ellipse((w * x_ - r, h * y_ - r, w * x_ + r, h * y_ + r), fill=(214, 44, 50))
    put("apron", i)

    w, h = size("cape")                                                       # one leaf: stem above, tip below
    yy, xx = grid(w, h)
    u, q = xx / w - .5, yy / h
    base = np.array((66, 132, 66)) * (1 - q)[..., None] + np.array((150, 204, 92)) * q[..., None]
    a = base * (1 + .05 * np.cos(u * 40))[..., None]
    a[np.abs(u) < .022] = (222, 240, 160)
    side = np.abs(((q * 7 - np.abs(u) * 4.4) % 1) - .5) < .045
    a[side & (np.abs(u) < .46)] = (190, 226, 130)
    a[np.abs(u) > .465] = TRIM
    a[q > .955] = TRIM
    put("cape", a)

    w, h = size("sash")
    a = weave(w, h, SASH, rng, 6)
    yy, xx = grid(w, h)
    dots = ((xx % 56 - 28) ** 2 + ((yy + (xx // 56 % 2) * 28) % 56 - 28) ** 2) < 60
    a[dots] = (252, 214, 150)
    a[(yy < h * .07) | (yy > h * .93)] = TRIM
    put("sash", a)
    w, h = size("sleeve")
    yy, xx = grid(w, h)
    a = weave(w, h, MOSS, rng, 7) * (1 + .06 * np.cos(xx / w * 2 * math.pi * 6))[..., None]
    a[yy > h * .86] = weave(w, h, DEEP, rng, 4)[yy > h * .86]
    a[np.abs(yy / h - .855) < .015] = TRIM
    put("sleeve", a)
    w, h = size("roll")
    a = weave(w, h, CREAM, rng, 5)
    yy, xx = grid(w, h)
    a[(yy // 12 % 5) == 0] = (226, 206, 166)
    put("roll", a)
    w, h = size("strap")
    a = weave(w, h, (132, 78, 42), rng, 6)
    yy, xx = grid(w, h)
    a[((np.abs(yy / h % .5 - .06) < .02) | (np.abs(yy / h % .5 - .44) < .02)) & (xx // 14 % 2 == 0)] = (240, 206, 140)
    put("strap", a)
    put("inside", weave(*size("inside"), (214, 198, 150), rng, 5))
    for k, c in SW.items():
        w, h = size("_" + k)
        yy, xx = grid(w, h)
        a = np.ones((h, w, 3)) * c * (1.10 - .22 * yy / h)[..., None]
        if k in ("red", "blue", "violet", "amber", "teal"):                   # glass: a bright streak
            a[(np.abs(xx / w - .30) < .05)] = np.array(c) * .35 + 165
            a *= (.88 + .24 * (yy / h < .55))[..., None]
        if k in ("leaf", "mint", "dark", "pink"):
            a[np.abs(xx / w - .5) < .04] = np.array(c) * .55 + 90
        put("_" + k, a)
    return im2.resize((N, N), Image.LANCZOS)


def main():
    M = build()
    M.save("sayo_herbalist", "X")
    p = OUT / "sayo_herbalist.pm"
    t = p.read_text(encoding="utf8").replace("tex/lion/mawashi_X.png", "tex/ronin/sayo_herbalist.png").replace("tools/build_mawashi.py", "tools/build_herbalist.py")
    p.write_text(t, encoding="utf8", newline="\n")
    pic = paint()
    pic.quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(OUT / "tex/ronin/sayo_herbalist.png", optimize=True)
    ix = OUT / "index.json"
    raw = ix.read_text(encoding="utf8")
    d = json.loads(raw)
    d["items"]["A219"] = {"mesh": "sayo_herbalist", "coverCore": True, "showThroat": True}
    ix.write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False), encoding="utf8")
    p = PROJECT / "resource/native_gear/gear.json"                             # (the game's list of what counts as clothing)
    b = p.read_bytes()
    if b'"A219"' not in b:
        p.write_bytes(b.replace(b'  "A218": "body",\r\n', b'  "A218": "body",\r\n  "A219": "body",\r\n'))
    if "--preview" in sys.argv:
        s = Image.new("RGB", (840 + 1024, 1024), (238, 238, 238))
        s.paste(po.view("sayo_herbalist", pic, "front", (420, 760)), (0, 0))
        s.paste(po.view("sayo_herbalist", pic, "back", (420, 760)), (420, 0))
        s.paste(pic, (840, 0))
        s.save("E:/TravelerStage/scratch/robe_sayo.png")


if __name__ == "__main__":
    main()
