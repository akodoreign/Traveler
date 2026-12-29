"""The riding horses of the mini-games: the good horse's body (EP172) on the steed's own skeleton (horse.mot), with a draped saddle
cloth, a wooden saddle with two arched boards, a girth, and three coats. Writes the sources tools/creature_forge.py works from.

    python tools/creature_horse.py; python tools/creature_forge.py fit horse_bay,horse_dun,horse_gold       -> remaster/creatures_mid/resource/native_steed
"""
import struct

import numpy as np
from PIL import Image

import creature_forge as c
import human_fit as hf

SIZE = 2048
STRIP = .84                                                                 # the body's texture ends here; the tack lies below
#         body            points          mane            cloth           trim            pale face
COATS = {
    "bay": ((140, 72, 38), (40, 26, 22), (34, 24, 22), (28, 66, 150), (240, 196, 84), None),
    "dun": ((204, 160, 104), (74, 50, 38), (50, 36, 30), (120, 40, 160), (244, 234, 214), None),
    "gold": ((206, 150, 78), (236, 222, 196), (246, 234, 204), (176, 22, 36), (248, 200, 84), None),
}


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def warp(p):
    """EP172 stands 94 high and 132 long: into the steed's 80 by 107, with the back where the rider sits."""
    x, y, z = p.T
    x2 = x * .8 + 6
    x2 = x2 + 4 * step(-x, 25, 36) * step(52 - y, 0, 14) * step(57 + x, 0, 4)
    trunk = np.interp(y, [0, 33, 44, 74, 88], [0, 27.4, 35.5, 57.0, 62.5])
    front = np.interp(y, [0, 33, 60, 94], [0, 27.4, 50.5, 79.5])
    k = step(x2, 8, 26)
    tail = step(-x2, 34, 40)
    y2 = trunk * (1 - k) + front * k
    wide = np.where(y > 40, .74 + .10 * step(48 - y, 0, 8), 1.) if False else .74 + .36 * step(50 - y, 0, 16)
    z2 = z * (wide * (1 - k * step(y, 55, 70)) + .84 * k * step(y, 55, 70))
    return np.stack([x2, y2 * (1 - .0 * tail), z2], 1)


def smooth(f, w, turns):
    a = np.concatenate([f[:, 0], f[:, 1], f[:, 2]])
    b = np.concatenate([f[:, 1], f[:, 2], f[:, 0]])
    n = len(w)
    deg = np.bincount(a, minlength=n) + np.bincount(b, minlength=n) + 1.
    for _ in range(turns):
        s = w.copy()
        for j in range(w.shape[1]):
            s[:, j] += np.bincount(a, w[b, j], n) + np.bincount(b, w[a, j], n)
        w = s / deg[:, None]
    return w


def normals(p, f):
    n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    out = np.zeros_like(p)
    for i in range(3):
        for j in range(3):
            out[:, j] += np.bincount(f[:, i], n[:, j], len(p))
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


class Trunk:
    """How far the body reaches from its own axis."""

    def __init__(self, p, f):
        keep = (p[f].max(1)[:, 0] > -20) & (p[f].min(1)[:, 0] < 18)
        self.t = p[f[keep]]
        self.axis = 50.

    def reach(self, x, angle):
        """angle 0 = up, positive towards +z."""
        o = np.array([x, self.axis, 0.])
        d = np.array([0., np.cos(angle), np.sin(angle)])
        a, e1, e2 = self.t[:, 0], self.t[:, 1] - self.t[:, 0], self.t[:, 2] - self.t[:, 0]
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = o - a
        u = (s * h).sum(1) * inv
        q = np.cross(s, e1)
        v = (q @ d) * inv
        t = (e2 * q).sum(1) * inv
        hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1) & (t < 26)
        return t[hit].max() if hit.any() else np.nan


def drape(trunk, xs, angles, lift, box, close=False):
    """A sheet lying on the back: lift(x share, angle) = its height over the skin. The rim is turned in, so that it looks thick."""
    r = np.array([[trunk.reach(x, a) for a in angles] for x in xs])
    for row in r:                                                          # holes: from the neighbours
        bad = np.isnan(row)
        row[bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), row[~bad])
    for _ in range(3):                                                      # cloth spans the small hollows
        r[1:-1] = np.maximum(r[1:-1], (r[:-2] + r[2:]) / 2)
        r[:, 1:-1] = np.maximum(r[:, 1:-1], (r[:, :-2] + r[:, 2:]) / 2)
    X, A = np.meshgrid(xs, angles, indexing="ij")
    R = r + lift(X, A)
    n, m = X.shape
    R2 = np.pad(R, 1, mode="edge")
    X2, A2 = np.pad(X, 1, mode="edge"), np.pad(A, 1, mode="edge")
    inner = np.pad(r, 1, mode="edge") - .8
    rim = np.ones_like(R2, bool)
    rim[1:-1, 1:-1] = False
    if close:                                                               # (a ring: only its two edges are rims)
        rim[1:-1] = False
    R2 = np.where(rim, inner, R2)
    p = np.stack([X2, trunk.axis + R2 * np.cos(A2), R2 * np.sin(A2)], -1).reshape(-1, 3)
    u0, v0, u1, v1 = box
    gu, gv = np.meshgrid(np.arange(n + 2) / (n + 1), np.arange(m + 2) / (m + 1), indexing="ij")
    uv = np.stack([u0 + (u1 - u0) * gv, v0 + (v1 - v0) * gu], -1).reshape(-1, 2)
    i = (np.arange(n + 1)[:, None] * (m + 2) + np.arange(m + 1)).ravel()
    f = np.concatenate([np.stack([i, i + 1, i + m + 2], 1), np.stack([i + 1, i + m + 3, i + m + 2], 1)])
    q = p[f[len(f) // 4]]
    if np.cross(q[1] - q[0], q[2] - q[0]) @ (q[0] - [q[0][0], trunk.axis, 0]) < 0:
        f = f[:, ::-1]
    return p, uv, f


def write(path, p, n, uv, f, w, bones):
    order = np.argsort(-w, 1)[:, :4]
    top = np.take_along_axis(w, order, 1)
    top /= top.sum(1, keepdims=True)
    q = np.floor(top * 255).astype(int)
    q[:, 0] += 255 - q.sum(1)
    order[q == 0] = 0
    count = len(p)
    assert count < 65535, count
    rows = np.zeros(count, dtype=[("p", ">f4", 3), ("n", ">i2", 3), ("e", ">i2"), ("uv", ">f4", 2), ("b", "u1", 4), ("w", "u1", 4)])
    out = b"SMDL\0\1\0\0\0" + bytes((5,)) + struct.pack(">I", 0)
    body = b""
    for role, kind, norm, dim, arr in ((0, 1, 0, 3, p.astype(">f4")), (1, 4, 1, 3, np.round(n * 32766).astype(">i2")), (4, 1, 0, 2, uv.astype(">f4")),
                                       (6, 5, 0, 4, order.astype("u1")), (7, 5, 1, 4, q.astype("u1"))):
        body += struct.pack(">6BII", role, kind, norm, dim, arr.itemsize * dim, 0, 0, count) + arr.tobytes()
    index = f.astype(">u2").tobytes()
    out += body + b"\0\0\0\0" + bytes((1,)) + struct.pack(">4BII", 4, 0, 0, 3, len(index), f.size) + index + b"\0\0\0\0"
    out += b"\0\0\0\0" + bytes((len(bones),)) + b"".join(struct.pack(">H", len(b)) + b.encode() for b in bones) + b"\0" * 9
    path.write_bytes(out)


def body():
    m = hf.Mesh((c.IN / c.FOE / "EP172.mdl").read_bytes())
    old, f = m.points[:, :3], m.faces[0].astype(int)
    uv = m.stream[4].astype(float)
    uv = uv / 65535 if m.stream[4].dtype.kind == "u" else uv
    same, first, back = np.unique(old.round(3), axis=0, return_index=True, return_inverse=True)
    back = back.ravel()
    q, g = old[first], back[f]
    was = m.weights()[first]
    p = warp(q)
    p = p - [0, p[:, 1].min(), 0]
    names = hf.Mesh((c.IN / "resource/native_steed/horse_bay.mdl").read_bytes()).bones
    w = np.zeros((len(p), len(names)))
    at = {b: i for i, b in enumerate(names)}
    src = {b: was[:, i] for i, b in enumerate(m.bones)}
    x, y, z = p.T
    side = np.where(z > 0, 1, 0)                                            # which leg name stands on this side (horse.mot: r = +z)
    neck = step(x + .45 * (y - 55), 20, 31) * step(y, 34, 46)
    head = np.clip(src["head"] + src["neck"] * .5, 0, 1) * step(x - .55 * (y - 70), 34, 41)
    leg = {}
    leg["fu"] = step(47 - y, -4, 9) * step(x, 15, 19) * step(38 - x, 0, 5)
    leg["ru"] = step(47 + .5 * (x + 24) - y, -5, 9) * step(-x - 9 * step(y, 24, 38), 2, 10)
    legs = sum(src[b] for b in m.bones if "leg" in b)
    tail = step(src["tail0"] + src["tail1"] + src["tail2"] - legs, .2, .8) * ((q[:, 0] < -50.5) | (q[:, 1] > 52))
    tail1 = tail * step(56 - y, -3, 5)
    left = np.ones(len(p))
    for name, v in (("tail1", tail1), ("tail0", tail - tail1), ("head", head)):
        w[:, at[name]] = np.minimum(v, left)
        left = left - w[:, at[name]]
    for pair, low, knee in (("fu", "fl", 27.), ("ru", "rl", 26.)):
        v = leg[pair] * left
        k = step(knee - y, -4, 4)
        for s, n in ((1, "r"), (0, "l")):
            w[:, at[pair + n]] += v * (1 - k) * (side == s)
            w[:, at[low + n]] += v * k * (side == s)
        left = left - v
    w[:, at["neck"]] = left * neck
    w[:, at["root"]] = left * (1 - neck)
    hair = step(tail, .3, .6)
    w = smooth(g, w, 6)
    return p[back], g, uv, f, w[back], names, hair[back]


def raster(p, uv, f, size):
    """Which place of the body lies on each texel."""
    pos = np.full((size, size, p.shape[1]), np.nan)
    for t in f:
        a, b, d = uv[t] * size - .5
        lo, hi = np.floor(np.minimum(np.minimum(a, b), d) - 2).astype(int), np.ceil(np.maximum(np.maximum(a, b), d) + 2).astype(int)
        xs, ys = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], size - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], size - 1) + 1))
        den = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
        if abs(den) < 1e-9 or not xs.size:
            continue
        u = ((xs - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (ys - a[1])) / den
        v = ((b[0] - a[0]) * (ys - a[1]) - (xs - a[0]) * (b[1] - a[1])) / den
        w = np.stack([1 - u - v, u, v], -1)
        inside = w.min(-1) > -.001
        rim = ~inside & np.isnan(pos[ys, xs, 0])
        for ok, ww in ((rim, np.clip(w, 0, 1) / np.clip(w, 0, 1).sum(-1, keepdims=True)), (inside, w)):
            pos[ys[ok], xs[ok]] = ww[ok] @ p[t]
    return pos


def paint(coat, pos, old, boxes):
    skin, points, mane, cloth, trim, _ = [None if v is None else np.array(v, float) for v in coat]
    h = SIZE
    x, y, z, tail = np.nan_to_num(pos, nan=-999.).transpose(2, 0, 1)
    lum = old @ (.3, .55, .15)
    red = (old[..., 0] - old[..., 2]) / np.maximum(old.max(-1), 1)
    pale = step(lum, 105, 140) * step(.42 - red, 0, .12)                      # the blaze, the bridle, the hooves
    dark = step(62 - lum, 0, 22) * step(.62 - red, 0, .15)
    shade = np.clip(lum / 82, .55, 1.5) ** .7
    img = skin * shade[..., None]
    low = step(27 - y, -3, 9)[..., None]
    img = img * (1 - low) + points * np.clip(lum / 40, .75, 1.25)[..., None] ** .5 * low
    mane_ = step(74 - lum, 0, 14) * step(.66 - red, 0, .12) * ((y > 58) & (x > 6))
    hair = np.maximum(mane_, np.clip(tail, 0, 1))
    img = img * (1 - hair[..., None]) + mane * (.72 + .5 * np.clip(lum / 60, 0, 1))[..., None] * hair[..., None]
    rest = (dark * (1 - hair))[..., None] * (y > 20)[..., None] * .55
    img = img * (1 - rest) + points * rest
    keep = (pale * ((x > 36) | (y < 6)))[..., None]
    img = img * (1 - keep) + old * keep
    hoof = step(4.4 - y, 0, .6)[..., None] * (y > -50)[..., None]
    img = img * (1 - hoof) + np.array([84, 66, 52]) * hoof
    out = np.clip(img, 0, 255)
    for name, (u0, v0, u1, v1) in boxes.items():
        a, b, d, e = [round(v * h) for v in (v0, v1, u0, u1)]
        gy, gx = np.mgrid[0:b - a, 0:e - d]
        ty, tx = gy / (b - a), gx / (e - d)
        if name == "cloth":
            k = np.broadcast_to(cloth, (b - a, e - d, 3)).copy()
            edge = np.minimum(np.minimum(ty, 1 - ty) * 25, np.minimum(tx, 1 - tx) * 58)        # in units of the horse
            ux, uy = tx * 58 - 29, ty * 25 - 12.5
            cell = np.abs((ux + 2.5) % 5 - 2.5) + np.abs((uy + 2.5) % 5 - 2.5)
            k[(np.abs(cell - 1.15) < .28) | (cell < .42)] = trim * .92                          # little diamonds
            k[(edge > .9) & (edge < 2.6) | (edge > 3.1) & (edge < 3.45)] = trim
            k[edge < .9] = cloth * .8
        elif name == "saddle":
            k = np.broadcast_to(np.array([44, 22, 20.]), (b - a, e - d, 3)).copy()
            k[(ty > .2) & (ty < .8)] = (112, 34, 30)
            k[(np.abs(ty - .2) < .02) | (np.abs(ty - .8) < .02) | (ty < .05) | (ty > .95)] = (236, 184, 76)
        else:
            k = np.broadcast_to(np.array([92, 34, 30.]), (b - a, e - d, 3)).copy()
        out[a:b, d:e] = k
    return out.astype(np.uint8)


def main():
    p, _, uv, f, w, names, hair = body()
    uv = uv * [1, STRIP - .01]
    trunk = Trunk(p, f)
    gap = .004
    boxes = {"cloth": (gap, STRIP + gap, .36, 1 - gap), "saddle": (.37, STRIP + gap, .62, 1 - gap), "flap": (.63, STRIP + gap, .84, 1 - gap),
             "girth": (.85, STRIP + gap, 1 - gap, STRIP + .06)}
    wide = np.radians(100)
    fold = lambda x, a: .55 + .16 * np.sin(x * 1.3 + 3 * np.sin(a * 2)) * np.clip(np.abs(a) - .9, 0, 1) * 1.4
    ends = lambda x, at, soft: np.exp(-((x - at) / soft) ** 2)

    def saddle(x, a):
        rise = np.cos(np.clip(np.abs(a) / np.radians(52), 0, 1) * np.pi / 2) ** .7
        return 1.5 + 4.6 * rise * ends(x, 8.4, 1.15) + 5.2 * rise * ends(x, -8.4, 1.25) + .7 * rise

    def flap(x, a):
        return 1.0 + .35 * np.clip(np.abs(a) - .8, 0, 1)

    parts = [drape(trunk, np.linspace(-13, 12, 34), np.linspace(-wide, wide, 72), fold, boxes["cloth"]),
             drape(trunk, np.linspace(-6.5, 6.5, 14), np.linspace(-np.radians(88), np.radians(88), 40), flap, boxes["flap"]),
             drape(trunk, np.linspace(-9.6, 9.6, 40), np.linspace(-np.radians(52), np.radians(52), 28), saddle, boxes["saddle"]),
             drape(trunk, np.linspace(7.9, 10.1, 5), np.linspace(-np.pi, np.pi, 60), lambda x, a: .8 + 0 * x, boxes["girth"], True)]
    P, U, F, W = [p], [uv], [f], [w]
    root = np.zeros((1, len(names)))
    root[0, names.index("root")] = 1
    n = len(p)
    for a, b, d in parts:
        P.append(a), U.append(b), F.append(d + n), W.append(np.repeat(root, len(a), 0))
        n += len(a)
    P, U, F, W = (np.concatenate(v) for v in (P, U, F, W))
    N = normals(P, F)
    pos = raster(np.column_stack([P, np.pad(hair, (0, len(P) - len(hair)))]), U, F, SIZE)
    old = Image.open(c.IN / c.FOE / "tex" / c.picture("EP172")).convert("RGB")
    k = round(SIZE * (STRIP - .01))
    img = np.zeros((SIZE, SIZE, 3))
    img[:k] = np.asarray(old.resize((SIZE, k), Image.LANCZOS), float)
    out = c.MID / "resource/native_steed"
    (out / "tex").mkdir(parents=True, exist_ok=True)
    for name, coat in COATS.items():
        write(out / f"horse_{name}.mdl", P, N, U, F, W, names)
        Image.fromarray(paint(coat, pos, img, boxes)).save(out / "tex" / f"horse_{name}_srgb.png")
    print(len(P), "points", len(F), "faces", P.min(0).round(1), P.max(0).round(1), "seat", P[:, 1][(abs(P[:, 0]) < 3) & (abs(P[:, 2]) < 2)].max().round(1))


if __name__ == "__main__":
    main()
