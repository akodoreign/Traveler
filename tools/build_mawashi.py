"""Shizue's mawashi (user 2026-12-23: "why don't we have mawashi for outfits, like give her a starter one, then have
opponents through the castle to challange to earn better ones ... and you can earn one if you win the tourny on hard").

The wrestler's outfit is cut from the shared human body itself, so it fits every pose the body can take: a fitted top and
shorts and shin wraps, the strap between the legs, then the belt, its knot, cords and rope modelled on it.
Three shapes for Shizue: plain (starter), cords (the castle's), grand (the Hard champion's: white rope and paper).
Colours are textures: resource/native_tailoring/tex/<clan>/mawashi_<look>.png, picked by "palette" in index.json.

../venv/Scripts/python -X utf8 -E tools/build_mawashi.py [--models-only | --preview]"""
import json
import math
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from pathlib import Path

import paint_outfits as po
from paint_outfits import OUT, PROJECT

HERE = Path(__file__).resolve().parent
N = 1024
CLANS = ("lion",)                                                          # (its wearers are all Lions)
SKIN = (254, 194, 158)
# atlas cells: x0, y0, x1, y1 in 0..1 (top left origin)
CELL = {"torso": (0, 0, .5, .5), "arm": (.5, 0, 1, .25), "leg": (.5, .25, 1, .625), "foot": (.5, .625, .75, .75),
        "belt": (0, .5, .5, .625), "knot": (0, .625, .25, .75), "strap": (.25, .625, .5, .75), "cord": (.75, .625, .875, .75),
        "rope": (0, .75, .5, .875), "paper": (.5, .75, .625, .875), "apron": (.625, .75, 1, 1)}


def body(kind):
    b = po_read("resource/native_human/shared_%s.mdl" % kind)
    p, ch = 14, {}
    for _ in range(b[9]):
        role, typ, _, dim, _, _, _, count = struct.unpack_from(">6BII", b, p)
        p += 14
        t = np.dtype(po.DT[typ])
        ch[role] = np.frombuffer(b, t, count * dim, p).reshape(count, dim)
        p += t.itemsize * count * dim
    n, faces = b[p + 4], []
    p += 5
    for _ in range(n):
        length, count = struct.unpack_from(">II", b, p + 4)
        p += 12
        faces.append(np.frombuffer(b, ">u2", count, p).reshape(-1, 3).astype(int))
        p += length + 4
    bones, q = [], p + 5
    for _ in range(b[p + 4]):
        k = struct.unpack_from(">H", b, q)[0]
        bones.append(b[q + 2:q + 2 + k].decode())
        q += 2 + k
    w = np.zeros((len(ch[0]), len(bones)))
    for i in range(4):
        np.add.at(w, (np.arange(len(w)), ch[6][:, i]), ch[7][:, i] / 255.)
    w /= w.sum(1, keepdims=True)
    return ch[0].astype(float), faces, bones, w


def po_read(path):
    import zlib
    f = PROJECT / path
    if f.exists():
        return f.read_bytes()
    pak, off, size = po.ACTIVE[path][:3]
    with open(next((PROJECT / "rtpacks").glob("*/" + pak)), "rb") as h:
        h.seek(off)
        b = h.read(size)
    return zlib.decompress(b) if b[:1] == b"x" else b


def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Mesh:
    def __init__(self, bones):
        self.bones, self.v, self.uv, self.w, self.f = bones, [], [], [], []

    def add(self, v, uv, w, f, cell):
        x0, y0, x1, y1 = CELL[cell]
        m = 3. / N
        uv = np.clip(np.asarray(uv, float), 0, 1)
        uv = np.stack((x0 + m + uv[:, 0] * (x1 - x0 - 2 * m), y0 + m + uv[:, 1] * (y1 - y0 - 2 * m)), 1)
        at = sum(len(a) for a in self.v)
        self.v.append(np.asarray(v, float))
        self.uv.append(uv)
        self.w.append(w)
        self.f.append(np.asarray(f) + at)

    def bone(self, n, **kw):
        w = np.zeros((n, len(self.bones)))
        for k, x in kw.items():
            w[:, self.bones.index(k)] = x
        return w

    def grid(self, P, w, cell, closed=False, flip=False, wrap=False):
        """P[r][c]: rows of points; closed joins the last column to the first (P repeats it, for the texture's seam)"""
        r, c = P.shape[:2]
        u, v = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r))
        f = []
        for i in range(r - 1):
            for j in range(c - 1):
                a, b, d, e = i * c + j, i * c + j + 1, (i + 1) * c + j, (i + 1) * c + j + 1
                f += [(a, d, b), (b, d, e)] if not flip else [(a, b, d), (b, e, d)]
        self.add(P.reshape(-1, 3), np.stack((u.ravel(), v.ravel()), 1), w, f, cell)

    def tube(self, path, radius, w, cell, sides=8, twist=0., squash=1., up=(0, 1, 0)):
        path = np.asarray(path, float)
        t = np.gradient(path, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        a = np.cross(t, up)
        bad = np.linalg.norm(a, axis=1) < .2
        a[bad] = np.cross(t[bad], (1, 0, 0))
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        b = np.cross(a, t)
        r = np.broadcast_to(np.asarray(radius, float), (len(path),))
        th = np.linspace(0, 2 * math.pi, sides + 1)
        P = path[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * a[:, None] + squash * np.sin(th)[None, :, None] * b[:, None])
        # both ends closed
        P = np.concatenate((np.repeat(path[:1, None], sides + 1, 1), P, np.repeat(path[-1:, None], sides + 1, 1)))
        W = np.repeat(np.concatenate((w[:1], w, w[-1:])), sides + 1, 0)
        self.grid(P, W, cell)

    def save(self, name, look):
        v, uv, w, f = np.concatenate(self.v), np.concatenate(self.uv), np.concatenate(self.w), np.concatenate(self.f)
        area = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        f, area = f[np.linalg.norm(area, axis=1) > 1e-7], area[np.linalg.norm(area, axis=1) > 1e-7]
        key = np.round(v, 2)
        _, same = np.unique(key, axis=0, return_inverse=True)                # (seams share their normals)
        same = same.ravel()
        n = np.zeros((same.max() + 1, 3))
        for k in range(3):
            np.add.at(n, same[f[:, k]], area)
        n = n[same]
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        used = np.flatnonzero(w.max(axis=0) > 0)
        bones = [self.bones[i] for i in used]
        w = w[:, used]
        order = np.argsort(-w, 1)[:, :4]
        top = np.take_along_axis(w, order, 1)
        top /= top.sum(1, keepdims=True)
        q = np.floor(top * 255 + .5).astype(int)
        q[:, 0] += 255 - q.sum(1)
        assert len(v) < 65535, len(v)
        cnt = len(v)
        out = b"SMDL\0\1\0\0\0" + bytes((5,)) + struct.pack(">I", 40 * cnt)
        for role, typ, norm, dim, off, arr in ((0, 1, 0, 3, 0, v.astype(">f4")), (1, 4, 1, 3, 16, np.round(n * 32766).astype(">i2")),
                                               (4, 1, 0, 2, 24, uv.astype(">f4")), (6, 5, 0, 4, 32, order.astype("u1")), (7, 5, 1, 4, 36, q.astype("u1"))):
            out += struct.pack(">6BII", role, typ, norm, dim, 40, 0, off, cnt) + arr.tobytes()
        idx = f.astype(">u2").tobytes()
        out += b"\0\0\0\0" + bytes((1,)) + struct.pack(">4BII", 4, 0, 0, 3, len(idx), f.size) + idx + b"\0\0\0\0"
        out += b"\0\0\0\0" + bytes((len(bones),)) + b"".join(struct.pack(">H", len(b)) + b.encode() for b in bones) + b"\0" * 9
        (OUT / (name + ".mdl")).write_bytes(out)
        pm = """///  PolygonMesh made by tools/build_mawashi.py
return {
modeldata = "%s.mdl"
bnd = [0.000000,52.500000,0.000000,125.000000,112.500000,125.000000]

material = [
	{
		name = "Material_0"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 0.780000
		metal = 0.000000
		mparam = 0xff000000
		texmap = 0x00000000
		texture0 = "tex/lion/mawashi_%s.png"
		texture1 = null
		texture2 = null
	}
]
}
""" % (name, look)
        (OUT / (name + ".pm")).write_text(pm, encoding="utf8", newline="\n")
        print(name, len(v), "points", len(f), "faces")


def cloth_panel(mesh, points, uv, weights, faces, cell, margin):
    """Cut at the hem, interpolating both skinning weights and texture coordinates."""
    d = margin[faces]
    inside = d.min(axis=1) >= 0
    ix, remap = np.unique(faces[inside], return_inverse=True)
    if len(ix):
        mesh.add(points[ix], uv[ix], weights[ix], remap.reshape(-1, 3), cell)
    cut = faces[~inside & (d.max(axis=1) > 0)]
    if not len(cut):
        return
    # Preserve winding and split any quads resulting from the cut.
    strips, triangles = [], []
    for tri in cut:
        start = len(strips)
        for a, b in zip(tri, np.roll(tri, -1)):
            if margin[a] >= 0:
                strips.append((a, a, 0.))
            if margin[a] * margin[b] < 0:
                strips.append((a, b, margin[a] / (margin[a] - margin[b])))
        for j in range(start + 2, len(strips)):
            triangles.append((start, j - 1, j))
    a, b, t = zip(*strips)
    t = np.asarray(t)[:, None]

    def interpolate(data):
        return data[list(a)] * (1 - t) + data[list(b)] * t

    mesh.add(interpolate(points), interpolate(uv), interpolate(weights), triangles, cell)


def shoulder_mask(name):
    """Seal the inner upper arm where it used to meet the separate body wrap.

    Reuse the actor's existing vertices, skin material and bone weights. The
    custom index buffer is active only for Sumai. Leave all other sections
    alone, including the native hands and the seam at the shoulder cap.
    """
    import human_fit as hf
    model = hf.Mesh(hf.read(f"resource/native_human/{name}.mdl"))
    _, arms, _, wrap, _ = model.faces
    v = model.points
    # Count boundary edges after welding coincident vertices for the count only.
    _, same = np.unique(v, axis=0, return_inverse=True)
    edges = np.concatenate([arms[:, [0, 1]], arms[:, [1, 2]], arms[:, [2, 0]]])
    welded = np.sort(same.ravel()[edges], axis=1)
    _, first, count = np.unique(welded, axis=0, return_index=True, return_counts=True)
    edge = edges[first[count == 1]]
    mid = v[edge].mean(axis=1)
    upper = model.weights()[:, [model.bones.index(b) for b in ("upperN", "upperF")]].sum(axis=1)
    anchors = np.unique(wrap)
    anchors = anchors[(abs(v[anchors, 2]) < 7.85) & (v[anchors, 1] < 86) & (upper[anchors] < .14)]
    faces = [arms]
    for side in (-1, 1):
        inner = edge[(mid[:, 1] > 79) & (mid[:, 2] * side > 4) & (abs(mid[:, 2]) < 11.5)]
        assert len(inner) and len(anchors)
        target = [-3.8, 84., side * 5.8]
        anchor = anchors[np.argmin(np.linalg.norm(v[anchors] - target, axis=1))]
        # The fold can turn inside out as the shoulder rotates.
        patch = np.column_stack((inner, np.full(len(inner), anchor)))
        faces.extend((patch, patch[:, ::-1]))
    indices = np.concatenate(faces)
    assert indices.max() < 65536
    data = indices.astype(">u2").tobytes()
    # Native wearUnder format. Replace just the arm section, preserve the rest.
    header = struct.pack(">7BII", 5, 2, 1, 4, 0, 0, 3, len(data), indices.size)
    return header + data + bytes(4) + bytes([2, 2, 2])


def sumai_top(mesh):
    """A continuous fitted panel spanning the two separate chest and shoulder meshes."""
    # Front, back and half width taken across the shared female rest body.
    heights = [72.5, 73, 74.5, 76, 79, 82, 85, 87, 89, 90, 91, 92]
    front = [6.25, 6.42, 6.56, 6.86, 7.6, 8.65, 9.04, 9., 8.54, 8.04, 7.2, 6.1]
    back = [-3.25, -3.4, -3.6, -3.7, -4.07, -4.94, -5.68, -6.08, -6.28, -6.27, -6.1, -6.]
    width = [6.33, 6.44, 6.42, 6.5, 7.02, 7.86, 8.4, 8.52, 8.55, 8.53, 8.48, 8.38]
    a, y = np.meshgrid(np.linspace(-np.pi, np.pi, 97), np.linspace(TOP, 92, 40))
    c, s = np.cos(a), np.sin(a)
    # Let the centre dip to meet the crossover and return up the back.
    y -= ramp(y, 86, 92) * (1.98 * np.maximum(0, c) ** 12 + 1.1 * s ** 10)
    hi, lo, r = [np.interp(y, heights, curve) for curve in (front, back, width)]
    x = .5 * (hi + lo + (hi - lo) * c)
    z = r * s
    # Ease over the upper seam across the front and into each armhole.
    x -= ramp(y, 83, 89) * np.maximum(-c, 0) * (2.4 * s ** 2 + .22)
    x += ramp(y, 83, 89) * np.maximum(c, 0) * (2.25 * s ** 2 + .3)
    z += .65 * ramp(y, 81, 87) * s ** 5
    p = np.stack([x, y, z], -1).reshape(-1, 3)
    chest = ramp(y, 81, 90)
    pelvis = .72 * (1 - ramp(y, 72, 83))
    w = mesh.bone(y.size, pelvis=pelvis.ravel(), chest=chest.ravel(),
                  spine=(1 - chest - pelvis).ravel())
    # Carry just the underarm fold with the near shoulder.
    for side, bone in ((-1, "upperN"), (1, "upperF")):
        follow = .13 * ramp(y, 81, 88) * ramp(side * z, 6.8, 9.)
        w *= 1 - follow.reshape(-1, 1)
        w[:, mesh.bones.index(bone)] += follow.ravel()
    angle = np.arctan2(z, x - .4)
    uv = np.stack((.5 + angle / (2 * np.pi), (101 - np.maximum(y, 73.05)) / 51), -1)
    cols = y.shape[1]
    rows = np.arange(y.size).reshape(y.shape)[:-1, :-1].ravel()
    f = np.concatenate([rows[:, None] + t for t in ([0, cols, 1], [1, cols, cols + 1])])
    mesh.add(p, uv.reshape(-1, 2), w, f, "torso")


def build(kind, shape):
    from mawashi_binding import bind
    v, faces, bones, w = body(kind)
    bind(v, bones, w)
    f = np.concatenate((faces[0], faces[3]))                                 # the core, and the cloth wrap round the hips
    M = Mesh(bones)
    ix = {b: i for i, b in enumerate(bones)}
    part = np.zeros((len(v), 4))                                             # torso, arm, leg, foot
    for b, i in ix.items():
        k = 1 if b[:4] in ("uppe", "fore", "hand") else 3 if b[:4] == "foot" else 2 if b[:4] in ("thig", "shin") else 0
        part[:, k] += w[:, i]
    x, y, z = v.T
    fc = v[f].mean(1)
    pf = part[f].mean(1)
    # faces by part, so each gets its own cell
    who = np.where((pf[:, 2] + pf[:, 3] > .5) & (fc[:, 1] < 51), 2, 0)
    who[(fc[:, 1] < 6.2) & (who == 2)] = 3
    # vertex normals of the body
    nn = np.zeros_like(v)
    ar = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    _, same = np.unique(np.round(v, 2), axis=0, return_inverse=True)
    same = same.ravel()
    acc = np.zeros((same.max() + 1, 3))
    for k in range(3):
        np.add.at(acc, same[f[:, k]], ar)
    nn = acc[same]
    nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    sign = np.sign((nn * np.stack((x, 0 * x, np.where(part[:, 1] + part[:, 2] > .5, 0, z)), 1)).sum(1).mean())
    assert sign > 0, "normals point in"
    # Leave room for the belt and turn in the edges at the hems.
    thick = .34 + .22 * ramp(y, 56, 66) * (part[:, 0]) + .30 * np.exp(-((y - 54) / 5) ** 2) * (1 - part[:, 1])
    top_ = ramp(y, TOP - .25, TOP + .25) * (1 - part[:, 1]) * (kind == "female")
    short = ramp(y, SHORTS - .25, SHORTS + .25) * (1 - ramp(y, 61, 62)) * (1 - part[:, 1])
    wraps = y < 20.5
    thick = .04 + (thick - .04) * np.clip(top_ + short + wraps, 0, 1)
    strap = np.exp(-(np.abs(z) / 2.7) ** 4) * ramp(y, 41, 45) * (1 - ramp(y, 57, 60)) * (1 - part[:, 1])
    g = v + nn * (thick + .95 * strap)[:, None]
    # At the centre seam both sides must follow the pelvis as the legs spread.
    # The source wrap has separate panels driven entirely by opposite thighs.
    waist = np.unique(faces[3])
    hip = waist[y[waist] < 55]
    leg = (1 - ramp(y[hip], 45, 54)) * ramp(abs(z[hip]), .1, 3.5)
    w[hip] = 0
    w[hip, ix["pelvis"]] = 1 - leg
    w[hip, np.where(z[hip] > 0, ix["thighF"], ix["thighN"])] = leg
    if kind == "female":
        sumai_top(M)
    for k, cell in ((0, "torso"), (2, "leg"), (3, "foot")):
        t = f[who == k]
        if not len(t):
            continue
        p = v[t]                                                              # (flat per corner: seams are easy)
        side = np.sign(p[:, :, 2].mean(1))[:, None]
        if k == 0:
            a = np.arctan2(p[..., 2], p[..., 0] - .4)
            h = 1 - (p[..., 1] - 50) / 51
        else:
            cy = np.interp(p[..., 1], (0, 33, 59), (5.5, 5.5, 5.2))
            a = np.arctan2((p[..., 2] * side - cy), p[..., 0] + (1.8 if k == 2 else -.5))
            h = 1 - (p[..., 1] - 5) / 53 if k == 2 else 1 - p[..., 1] / 8
        a = np.where(a - a[:, :1] > math.pi, a - 2 * math.pi, np.where(a - a[:, :1] < -math.pi, a + 2 * math.pi, a))
        uv = np.stack((a / (2 * math.pi) + .5, h), -1).reshape(-1, 2)
        corner = t.ravel()
        # join equal corners again
        full = np.concatenate((corner[:, None], np.round(uv * 2048).astype(int)), 1)
        u, first, back = np.unique(full, axis=0, return_index=True, return_inverse=True)
        ids = corner[first]
        yy = y[ids]
        cloth_uv = uv[first].copy()
        # Let the trousers cover the shared hip wrap above the belt.
        # Keep the women's top over the chest wrap up to the armhole.
        if cell == "torso":
            top = (yy > 70) & (kind == "female")
            hem = np.where(top, 73.1, 59.8)
            cloth_uv[:, 1] = (101 - np.where(top, np.maximum(yy, hem), np.minimum(yy, hem))) / 51
            margin = 67 - yy
            if kind == "female":
                armhole = np.interp(yy, [84, 88, 92, 96], [8.0, 7.9, 7.9, 8])
                neckline = 89.8 + .32 * z[ids] ** 2 + (x[ids] < 0) * 5
                margin = np.maximum(margin, np.minimum.reduce((yy - 89.8, armhole - abs(z[ids]), neckline - yy)))
        elif cell == "leg":
            margin = np.maximum(yy - SHORTS, 20.5 - yy)
            cloth_uv[:, 1] = np.where(yy > 30, np.minimum(cloth_uv[:, 1], .299),
                                      np.maximum(cloth_uv[:, 1], .713))
        else:
            margin = np.ones(len(ids))
        cloth_panel(M, g[ids], cloth_uv, w[ids], back.reshape(-1, 3), cell, margin)

    # --- the belt: the outline of the hips at each height, then folds
    core = np.unique(f)
    core = core[(part[core, 1] < .3)]
    th = np.linspace(-math.pi, math.pi, 61)                                  # 0 = front (+x); the seam sits at the back

    def outline(lo, hi):
        q = g[core][(g[core, 1] > lo) & (g[core, 1] < hi)]
        d = np.stack((np.cos(th), np.sin(th)), 1)
        r = (q[:, (0, 2)] @ d.T).max(0)                                       # (support function: round and never inside)
        for _ in range(2):
            r = np.convolve(np.concatenate((r[-4:-1], r, r[1:4])), np.ones(7) / 7, "same")[3:-3]
        dr = np.gradient(r, th)
        return np.stack((r * d[:, 0] - dr * d[:, 1], r * d[:, 1] + dr * d[:, 0]), 1)

    lo, hi = 52., 61.
    ring = np.maximum(np.abs(outline(lo - 1, hi + 1)), 0) * np.sign(outline(lo - 1, hi + 1))
    fold = [(lo, .15), (lo + .3, .95), (lo + 1.5, 1.35), (lo + 2.9, 1.15), (lo + 3.2, 1.45), (lo + 5.0, 1.75), (lo + 6.4, 1.45), (lo + 6.7, 1.70), (lo + 8.4, 1.75), (lo + 8.7, 1.25), (hi, .2), (hi - .2, -1.)]
    fold = [(a, b - .55) for a, b in fold]
    if shape == "grand":
        fold = [(a, b + .25) for a, b in fold]
    out = np.stack((np.gradient(ring[:, 1]), -np.gradient(ring[:, 0])), 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    out *= np.sign((out * ring).sum(1).mean())
    P = np.stack([np.stack((ring[:, 0] + out[:, 0] * o, np.full(61, h), ring[:, 1] + out[:, 1] * o), 1) for h, o in fold])
    near = lambda q: w[core[np.argmin(((g[core] - q) ** 2).sum(1))]]
    hip = M.bone(1, pelvis=1.)[0]

    def follow(P, share=.3):
        return np.stack([(1 - share) * hip + share * near(q) for q in np.asarray(P).reshape(-1, 3)])

    M.grid(P[::-1], follow(P[::-1], .22), "belt", flip=True)
    front, rear = ring[30, 0] + 1.7, ring[0, 0] - 1.7

    # --- the knot at the back: the strap comes up over the belt, a flat bow across it
    s = np.linspace(0, 1, 9)
    up = np.stack((rear - 1.2 * np.sin(s * math.pi) - .2, lo - 1.5 + s * (hi - lo + 4.2), 0 * s), 1)
    M.tube(up, 1.9, follow(up, .1), "knot", 10, squash=.55, up=(0, 0, 1))
    bow = np.stack((rear - 1.5 - .5 * np.sin(s * math.pi), 56.5 + 1.5 * np.sin(s * math.pi), (s - .5) * 10.5), 1)
    M.tube(bow, 1.35 + .75 * np.abs(s - .5) * 2, follow(bow, .05), "knot", 10, squash=1.)

    # --- cords in front (sagari), stiff, each with a rounded tip
    if shape != "plain":
        for i in range(9):
            zc = (i - 4) * 1.25
            q = np.interp(zc, ring[15:46, 1], ring[15:46, 0]) + 1.75
            L = 13.5 - .32 * abs(i - 4)
            ss = np.linspace(0, 1, 7)
            cord = np.stack((q + .55 * np.sin(ss * 2.4) + 1.1 * ss, lo + 1. - ss * L, zc * (1 + .12 * ss)), 1)
            r = np.array((.46, .46, .46, .46, .48, .55, .34))
            W = M.bone(7, pelvis=1.)
            side = "thighN" if zc > 0 else "thighF"
            lean = (.38 * ss * min(1., abs(zc) / 2.5))[:, None]
            both = M.bone(7, thighN=.5, thighF=.5)
            W = W * (1 - lean) + (M.bone(7, **{side: 1.}) * .6 + both * .4) * lean
            M.tube(cord, r, W, "cord", 7, up=(0, 0, 1))
    if shape == "grand":
        # --- the champion's white rope, fat at the front, tied behind, with folded paper
        big = 1.05 + .95 * np.cos(th / 2) ** 4
        ring = outline(61, 65)
        c = np.stack((ring[:, 0] + out[:, 0] * (big * .75), np.full(61, 63.2) - .9 * np.cos(th), ring[:, 1] + out[:, 1] * (big * .75)), 1)
        W = follow(c, .1)
        for k in range(3):                                                    # three strands, twisted
            ph = th * 7 + k * 2 * math.pi / 3
            t = np.gradient(c, axis=0)
            t /= np.linalg.norm(t, axis=1, keepdims=True)
            a = np.stack((out[:, 0], 0 * th, out[:, 1]), 1)
            strand = c + (big * .52)[:, None] * (np.cos(ph)[:, None] * a + np.sin(ph)[:, None] * np.array((0, 1., 0)))
            fine = np.linspace(0, 60, 181)
            S = np.stack([np.interp(fine, np.arange(61), c[:, j]) for j in range(3)], 1)
            A = np.stack([np.interp(fine, np.arange(61), a[:, j]) for j in range(3)], 1)
            T = np.interp(fine, np.arange(61), ph)
            B = np.interp(fine, np.arange(61), big)
            strand = S + (B * .52)[:, None] * (np.cos(T)[:, None] * A + np.sin(T)[:, None] * np.array((0, 1., 0)))
            WW = np.stack([np.interp(fine, np.arange(61), W[:, j]) for j in range(W.shape[1])], 1)
            M.tube(strand, B * .60, WW, "rope", 7)
        for j in (21, 25, 30, 35, 39):                                        # shide: the zigzag papers
            o = c[j] + (big[j] + .5) * np.array((out[j, 0], 0, out[j, 1]))
            tan = np.array((-out[j, 1], 0, out[j, 0]))
            rows = []
            for n_, (dy, dx) in enumerate(((0, -.9), (-2.6, -.9), (-2.6, .3), (-5.2, .3), (-5.2, -.9), (-7.8, -.9))):
                rows.append([o + np.array((0, dy, 0)) + tan * (dx + e) + np.array((out[j, 0], 0, out[j, 1])) * (.25 * (n_ % 2)) for e in (0., 1.8)])
            P = np.array(rows)
            W2 = follow(np.repeat(c[j][None], len(rows) * 2, 0), .1)
            M.grid(P, W2, "paper")
            M.grid(P[:, ::-1], W2, "paper")
    return M


# --- cloth ---------------------------------------------------------------------------------------------------------------
#        belt, belt's dark fold, cords, top, trim, leggings, pattern
LOOKS = {"practice": ((244, 238, 222), (206, 196, 172), None, (226, 170, 60), (250, 236, 200), (92, 56, 34), "plain"),
         "kitchen": ((46, 128, 196), (28, 84, 142), (250, 240, 214), (250, 232, 190), (46, 128, 196), (40, 66, 104), "waves"),
         "charge": ((216, 44, 40), (150, 22, 26), (255, 206, 80), (255, 208, 96), (190, 32, 30), (112, 28, 26), "claws"),
         "stable": ((74, 150, 74), (40, 98, 48), (246, 214, 120), (242, 214, 150), (74, 150, 74), (88, 62, 36), "straw"),
         "shrine": ((150, 84, 196), (100, 46, 146), (255, 250, 255), (252, 246, 250), (190, 60, 90), (120, 56, 150), "stars"),
         "barracks": ((52, 60, 76), (28, 32, 44), (232, 92, 40), (236, 120, 46), (40, 46, 60), (52, 58, 74), "bars"),
         "terrace": ((250, 166, 40), (196, 108, 16), (120, 30, 34), (140, 34, 38), (250, 190, 70), (58, 30, 34), "flames"),
         # the tournament's three (user: "the enemies get in their sumo gear as well")
         "story": ((104, 74, 170), (66, 42, 116), (255, 214, 120), (250, 226, 160), (104, 74, 170), (150, 98, 44), "scroll"),
         "roar": ((236, 92, 24), (164, 48, 12), (120, 20, 24), (196, 36, 36), (255, 206, 92), (70, 24, 28), "claws"),
         "wall": ((62, 92, 140), (36, 56, 92), (214, 222, 232), (132, 148, 170), (46, 70, 110), (58, 64, 76), "bricks"),
         "champion": ((24, 148, 92), (12, 94, 58), (255, 214, 92), (255, 250, 236), (240, 190, 60), (20, 104, 68), "crest")}


def crest(clan, size):
    """the castles' own crest (dress_castles.py), without loading everything that file needs"""
    src = open(HERE / "dress_castles.py", encoding="utf8").read()
    a = src.index("def crest(")
    ns = {"np": np, "Image": Image, "ImageDraw": ImageDraw, "cos": math.cos, "sin": math.sin, "pi": math.pi, "math": math}
    exec(compile(src[a:src.index("\ndef ", a)], "crest", "exec"), ns)
    return ns["crest"](clan, size, (0, 0, 0))[0]


GOLD = (255, 206, 82)
# The opponents wear their clan's cloth and crest (user 2026-12-23: "different colors for different clans for the outfits?"); a rival's
# cords and top carry the colour of the belt to be won. clan: cloth, second colour (dress_castles.CLANS), top, shorts
CLAN = {"crab": ((28, 74, 158), (206, 70, 60), (120, 140, 170), (40, 52, 84)), "crane": ((70, 164, 232), (244, 248, 255), (236, 244, 252), (52, 96, 150)),
        "lion": ((236, 164, 34), (160, 44, 28), (176, 52, 32), (104, 56, 28)), "phoenix": ((236, 100, 30), (252, 200, 64), (250, 196, 70), (140, 44, 24)),
        "scorpion": ((168, 24, 48), (44, 36, 50), (52, 42, 58), (40, 30, 40)), "dragon": ((34, 146, 92), (244, 206, 80), (240, 208, 96), (24, 78, 56)),
        "unicorn": ((132, 58, 184), (250, 246, 240), (246, 238, 250), (72, 40, 104)), "togashi": ((24, 124, 104), (244, 166, 54), (240, 172, 70), (34, 66, 62)),
        "mantis": ((24, 156, 146), (246, 210, 96), (244, 220, 130), (20, 82, 84)), "ronin": ((180, 70, 54), (246, 204, 124), (222, 190, 140), (82, 60, 50))}
RIVAL = ("kitchen", "charge", "stable", "shrine", "barracks", "terrace", "story", "roar")
for _c, (_b, _t, _top, _l) in CLAN.items():
    LOOKS["clan_" + _c] = (_b, tuple(int(v * .62) for v in _b), _t, _top, _t, _l, "clan:" + _c)
for _k in RIVAL:
    _b, _t, _top, _l = CLAN["lion"]
    _own = LOOKS[_k]
    LOOKS["clan_lion_" + _k] = (_b, tuple(int(v * .62) for v in _b), _own[0], _own[0], _t, _l, "clan:lion")
SHORTS, TOP = 41.5, 72.5                                                   # the athletic cut: shorts end here, her top starts here


def rect(cell):
    x0, y0, x1, y1 = CELL[cell]
    return int(x0 * N), int(y0 * N), int(x1 * N), int(y1 * N)


def weave(w, h, rgb, rng, amount=5):
    a = np.ones((h, w, 3)) * rgb
    yy, xx = np.mgrid[0:h, 0:w]
    a += (((xx // 2 + yy // 2) % 2) * 2 - 1)[..., None] * amount * .5
    a += np.asarray(Image.fromarray(rng.normal(128, 60, (max(2, h // 24), max(2, w // 24))).clip(0, 255).astype("u1")).resize((w, h), Image.BICUBIC), float)[..., None] / 128 * amount * 2 - amount * 2
    return a


def paint(look, man=False):
    belt, dark, cord, top, trim, legs, pattern = LOOKS[look]
    rng = np.random.default_rng(7)
    im = Image.fromarray(np.full((N, N, 3), top, "u1"))

    def put(cell, arr):
        x0, y0, x1, y1 = rect(cell)
        im.paste(Image.fromarray(np.clip(arr, 0, 255).astype("u1")).resize((x1 - x0, y1 - y0)), (x0, y0))

    def size(cell):
        x0, y0, x1, y1 = rect(cell)
        return x1 - x0, y1 - y0

    # the top: u = round the body (.5 is the front), v = 0 at y 101, 1 at y 50
    w, h = size("torso")
    a = weave(w, h, top, rng)
    yy, xx = np.mgrid[0:h, 0:w]
    u, y = xx / w - .5, 101 - 51 * yy / h
    A = np.abs(u)
    ribs = .5 + .5 * np.cos(u * 2 * math.pi * 26)
    a *= (1 - .05 * ribs * (y < 88))[..., None]
    over = np.abs((y - 71) - 25 * (np.abs(u - .0) * 9)) * 1.                  # V of the crossed collar
    v_line = 79 + np.abs(u) * 135                                            # height of the collar's edge
    neck = (y > v_line + 1.6) & (A < .16)
    collar = (np.abs(y - v_line) < 2.1) & (A < .165)
    a[neck] = weave(w, h, dark if pattern != "plain" else legs, rng, 3)[neck]
    a[collar] = trim
    edge = (np.abs(np.abs(y - v_line) - 2.1) < .28) & (A < .165)
    a[edge] = np.array(trim) * .62
    line = (np.abs(u - .012) < .004) & (y < 78)
    a[line] = np.array(top) * .7
    yoke = y > 96.3
    a[yoke & ~neck] = trim
    # the Lion's paw on the back
    if man:                                                                   # bare-chested: skin, with the chest and belly drawn softly
        a = np.ones((h, w, 3)) * SKIN
        dent = lambda q, s: np.exp(-(q / s) ** 2)
        pec = dent(y - (82.5 + 34 * np.abs(A - .085)), .8) * (A < .15) * .15
        mid_ = dent(u, .0045) * (y > 63) * (y < 91) * .12
        abs_ = sum(dent(y - q, .6) for q in (67.5, 72., 76.5)) * (A < .07) * .09
        back = dent(A - .5, .005) * (y < 92) * .16 + dent(np.abs(A - .40) - (y - 78) * .0022, .008) * (y > 74) * (y < 90) * .10
        a *= 1 - np.clip(pec + mid_ + abs_ + back, 0, .3)[..., None] * np.array((.75, 1., 1.1))
    else:
        a[y < TOP] = SKIN
        a[(y >= TOP) & (y < TOP + 1.9)] = trim
        a[np.abs(y - TOP - 1.9) < .16] = np.array(trim) * .62
    img = Image.fromarray(np.clip(a, 0, 255).astype("u1"))
    d = ImageDraw.Draw(img)

    def paw(cx, cy, r, c):
        d.ellipse((cx - r, cy - r * .55, cx + r, cy + r * .95), fill=c)
        for dx, dy, s in ((-1.15, -.75, .42), (-.42, -1.3, .46), (.42, -1.3, .46), (1.15, -.75, .42)):
            d.ellipse((cx + dx * r - s * r, cy + dy * r - s * r * 1.15, cx + dx * r + s * r, cy + dy * r + s * r * 1.15), fill=c)
    for cx in () if man else (0, w):
        paw(cx, h * .40, w * .052, tuple(trim))
    put("torso", np.asarray(img, float))

    w, h = size("arm")                                                        # shoulder at the top, wrist at the bottom
    a = np.ones((h, w, 3)) * SKIN                                             # bare arms
    yy, xx = np.mgrid[0:h, 0:w]
    q = yy / h
    a[q > .86] = weave(w, h, (246, 236, 214), rng, 4)[q > .86]               # bound wrists
    wrap = (q > .86) & (((yy * 1. + xx * .10) % 11) < 1.6)
    a[wrap] = (206, 190, 156)
    put("arm", a)

    w, h = size("leg")                                                        # hip at the top, ankle at the bottom
    a = weave(w, h, legs, rng)
    yy, xx = np.mgrid[0:h, 0:w]
    q, u = yy / h, xx / w - .5
    a *= (1 + .10 * np.cos(u * 2 * math.pi * 2))[..., None]
    hem = 58 - 53 * q
    a[hem < SHORTS] = SKIN
    a[(hem >= SHORTS) & (hem < SHORTS + 1.3)] = trim
    shin = q > .72
    a[shin] = weave(w, h, (246, 236, 214), rng, 4)[shin]
    a[shin & (((yy * 1. + np.abs(u) * 60) % 17) < 2.4)] = (200, 184, 150)
    a[(q > .705) & (q < .727)] = trim
    put("leg", a)
    w, h = size("foot")
    a = weave(w, h, (246, 238, 220), rng, 4)
    a[int(h * .80):] = (150, 122, 84)
    put("foot", a)

    # the belt, eight widths round; its pattern runs along the middle folds
    w, h = size("belt")
    s = 2
    a = weave(w * s, h * s, belt, rng, 6)
    yy, xx = np.mgrid[0:h * s, 0:w * s]
    q = yy / (h * s)
    for e in (.30, .62):                                                      # (the folds)
        a *= (1 - .42 * np.exp(-((q - e) / .018) ** 2))[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype("u1"))
    d = ImageDraw.Draw(img)
    H, W = h * s, w * s
    lite = tuple(int(c + (255 - c) * .72) for c in belt)
    k = 14
    for i in range(k + 1):
        cx = (i + .5) * W / k
        cy = H * .46
        r = H * .13
        if pattern == "waves":
            for j in (0, 1, 2):
                d.arc((cx - r * (1.6 - j * .45), cy - r * (1.2 - j * .4), cx + r * (1.6 - j * .45), cy + r * (1.9 - j * .4)), 180, 360, fill=lite, width=5)
        elif pattern == "claws":
            for j in (-1, 0, 1):
                d.line((cx + j * r * .8 + r * .5, cy - r * 1.1, cx + j * r * .8 - r * .4, cy + r * 1.1), fill=GOLD, width=8)
        elif pattern == "straw":
            d.line((cx - r, cy + r, cx, cy - r, cx + r, cy + r), fill=GOLD, width=7)
            d.line((cx - r, cy + r * .2, cx, cy - r * 1.7, cx + r, cy + r * .2), fill=lite, width=5)
        elif pattern == "stars":
            pts = [(cx + r * (1.2 if j % 2 == 0 else .5) * math.sin(j * math.pi / 5), cy - r * (1.2 if j % 2 == 0 else .5) * math.cos(j * math.pi / 5)) for j in range(10)]
            d.polygon(pts, fill=(255, 240, 170))
        elif pattern == "bars":
            d.rectangle((cx - r * .8, cy - r * 1.2, cx - r * .15, cy + r * 1.2), fill=(240, 110, 44))
            d.rectangle((cx + r * .15, cy - r * 1.2, cx + r * .45, cy + r * 1.2), fill=(250, 214, 150))
        elif pattern == "flames":
            d.polygon([(cx - r * 1.2, cy + r), (cx - r * .4, cy - r * 1.4), (cx, cy - r * .2), (cx + r * .6, cy - r * 1.1), (cx + r * 1.2, cy + r)], fill=(206, 50, 34))
            d.polygon([(cx - r * .6, cy + r), (cx - r * .1, cy - r * .1), (cx + r * .6, cy + r)], fill=(255, 232, 140))
        elif pattern == "scroll":
            d.rectangle((cx - r * 1.0, cy - r * .8, cx + r * 1.0, cy + r * .8), fill=(255, 246, 214))
            for e in (-1, 1):
                d.rectangle((cx + e * r * 1.05 - 7, cy - r * 1.15, cx + e * r * 1.05 + 7, cy + r * 1.15), fill=GOLD)
            for j in range(4):
                d.line((cx - r * .7 + j * r * .46, cy - r * .55, cx - r * .7 + j * r * .46, cy + r * (.5 if j < 3 else -.1)), fill=(70, 50, 60), width=5)
        elif pattern == "bricks":
            for j in (-1, 0, 1):
                o = (W / k) * (.5 if j == 0 else 0)
                d.rectangle((cx - W / k * .46 + o, cy + j * r * .92 - r * .40, cx + W / k * .46 + o, cy + j * r * .92 + r * .40), fill=(206, 214, 226) if (i + j) % 2 else (166, 180, 200))
        elif pattern[:5] == "clan:":
            z = int(r * 3.1)
            img.paste((255, 250, 232), (int(cx - z / 2), int(cy - z / 2)), crest(pattern[5:], z))
        elif pattern == "crest":
            d.ellipse((cx - r * 1.3, cy - r * 1.3, cx + r * 1.3, cy + r * 1.3), outline=GOLD, width=7)
            for dx, dy, z in ((0, .3, .55), (-.7, -.25, .25), (-.25, -.65, .27), (.25, -.65, .27), (.7, -.25, .25)):
                d.ellipse((cx + dx * r - z * r, cy + dy * r - z * r, cx + dx * r + z * r, cy + dy * r + z * r), fill=GOLD)
    if pattern != "plain":
        for e in (.085, .90):
            d.rectangle((0, int(H * e), W, int(H * e) + 7), fill=GOLD if pattern in ("claws", "crest", "flames", "straw") else lite)
    put("belt", np.asarray(img.resize((w, h), Image.LANCZOS), float))
    w, h = size("knot")
    a = weave(w, h, belt, rng, 6)
    yy, xx = np.mgrid[0:h, 0:w]
    a *= (1 - .16 * (np.cos(yy / h * math.pi * 10) > .8))[..., None]
    put("knot", a)
    w, h = size("cord")
    a = weave(w, h, cord or belt, rng, 5)
    yy, xx = np.mgrid[0:h, 0:w]
    a *= (1 - .18 * ((((yy + xx * .6) / 6.) % 1) < .3))[..., None]
    a[int(h * .82):] = GOLD
    put("cord", a)
    w, h = size("rope")
    a = weave(w, h, (252, 250, 242), rng, 4)
    yy, xx = np.mgrid[0:h, 0:w]
    a *= (1 - .10 * ((((yy * 1.0 + xx * .5) / 9.) % 1) < .25))[..., None]
    put("rope", a)
    w, h = size("paper")
    put("paper", weave(w, h, (255, 254, 250), rng, 2))
    # the strap in front and behind is part of the skin mesh: paint it in where the leggings and the top meet
    return im


def strap_paint(im, look):
    """her shorts reach up under the belt, the strap of the mawashi goes between"""
    belt = np.array(LOOKS[look][0], float)
    a = np.asarray(im, float).copy()
    x0, y0, x1, y1 = rect("torso")
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w]
    u, y = xx / w - .5, 101 - 51 * yy / h
    legs = np.array(LOOKS[look][5], float)
    low = y < 60.6
    a[y0:y1, x0:x1][low] = legs * (1 + .04 * np.cos(u * 40))[low][:, None]
    mid = low & ((np.abs(u) < .085) | (np.abs(u) > .5 - .085))
    a[y0:y1, x0:x1][mid] = belt * (.92 + .08 * np.cos(u * 300))[mid][:, None]
    x0, y0, x1, y1 = rect("leg")
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w]
    u, y = xx / w - .5, 58 - 53 * yy / h
    inner = (y > 43.5) & (np.abs(u + .25) < .085 + .012 * (y - 43.5))         # (the inside of the thigh: a = -90 degrees)
    a[y0:y1, x0:x1][inner] = belt * .93
    return Image.fromarray(np.clip(a, 0, 255).astype("u1"))


def show(names, looks, path):
    """front, side, back"""
    tiles = []
    for name, look in zip(names, looks):
        pic = Image.open(OUT / "tex/lion" / ("mawashi_%s.png" % look))
        tiles += [po.view(name, pic, "front"), po.view(name, pic, "back")]
    s = Image.new("RGB", (420 * len(tiles), 760))
    for i, t in enumerate(tiles):
        s.paste(t, (420 * i, 0))
    s.save(path)


ITEMS = {"A211": ("plain", "practice"), "A212": ("cords", "kitchen"), "A213": ("cords", "charge"), "A214": ("cords", "stable"),
         "A215": ("cords", "shrine"), "A216": ("cords", "barracks"), "A217": ("cords", "terrace"), "A218": ("grand", "champion")}


def build_models():
    """Rebuild the four garments without repainting the existing clan palettes."""
    under = PROJECT / "resource/native_human/under"
    under.mkdir(parents=True, exist_ok=True)
    for name in ("shared_female", "side_grandmother_soft_body"):
        (under / f"sumai_shoulders~{name}.tri").write_bytes(shoulder_mask(name))
    build("female", "plain").save("mawashi_plain", "practice")
    build("female", "cords").save("mawashi_cords", "kitchen")
    build("female", "grand").save("mawashi_grand", "champion")
    build("male", "cords").save("mawashi_cords_m", "clan_lion_m")


def main():
    if "--models-only" in sys.argv:
        return build_models()
    for look in LOOKS:
        for man in (False, True) if look[:5] == "clan_" else (False,):
            im = strap_paint(paint(look, man), look).quantize(256, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")
            for clan in CLANS:
                im.save(OUT / "tex" / clan / ("mawashi_%s%s.png" % (look, "_m" if man else "")), optimize=True)
    build_models()
    p = OUT / "index.json"
    d = json.loads(p.read_text(encoding="utf8"))
    for a, (shape, look) in ITEMS.items():
        d["items"][a] = {"mesh": "mawashi_" + shape, "dyed": True, "palette": "mawashi_" + look, "coverCore": True, "showThroat": True}
    p.write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False), encoding="utf8")
    if "--preview" in sys.argv:
        show(["mawashi_plain", "mawashi_cords", "mawashi_grand", "mawashi_cords", "mawashi_cords_m"], ["practice", "charge", "champion", "clan_lion_roar", "clan_crab_m"], str(PROJECT / "../../../_art/preview/mawashi/shapes.png"))
        show(["mawashi_cords_m"] * 5, ["clan_%s_m" % c for c in ("crane", "scorpion", "dragon", "unicorn", "phoenix")], str(PROJECT / "../../../_art/preview/mawashi/clans.png"))


if __name__ == "__main__":
    main()
