"""What the maps are made of, for the border builder: the blocks (tools/borders/blocks.npz, written by the engine through
dump.sk) and the drawn ground (the environment kit's terrain and water models, read from the packs or loose files)."""
from functools import lru_cache
import io
import json
from pathlib import Path
import re
import struct
import zlib

import numpy as np
from PIL import Image

PRJ = Path(__file__).resolve().parents[2] / "_tools/rpgcobo-tool/project"
KIT = "resource/native_environment/"
_A = json.loads((PRJ / "rtpacks/active.json").read_text(encoding="utf8"))
_T = {1: (">f4", 4), 2: (">f2", 2), 3: (">u2", 2), 4: (">i2", 2), 5: ("u1", 1), 6: ("i1", 1), 7: (">u4", 4), 8: (">i4", 4)}


def read(rel):
    e = _A["entries"].get(rel)
    if e:
        with open(PRJ / "rtpacks" / _A["generation"] / e[0], "rb") as f:
            f.seek(e[1])
            return zlib.decompress(f.read(e[2]))
    return (PRJ / rel).read_bytes()


def text(name):
    return read(KIT + name + ".pm").decode("utf8", "replace")


def smdl(b):
    n, pos, ch = b[9], 14, {}
    for _ in range(n):
        role, kind, norm, width, _s, _z, _o, count = struct.unpack(">6BII", b[pos:pos + 14])
        pos += 14
        dt, size = _T[kind]
        v = np.frombuffer(b, dt, count * width, pos).reshape(count, width).astype("f8")
        ch[role] = v / {4: 32767., 5: 255.}.get(kind, 1.) if norm else v
        pos += count * width * size
    pos += 4
    k, groups = b[pos], []
    pos += 1
    for _ in range(k):
        kind, raw, count = struct.unpack(">3xBII", b[pos:pos + 12])
        pos += 12
        groups.append(np.frombuffer(b, _T[kind][0], count, pos).astype("i8").reshape(-1, 3))
        pos += raw + 4
    return ch, groups


@lru_cache(6)
def model(name):
    """(channels, triangle groups, pictures, modeldata)"""
    t = text(name)
    ch, g = smdl(read(KIT + re.search(r'modeldata = "([^"]+)"', t).group(1)))
    return ch, g, [m.strip('"') for m in re.findall(r'\{\s*name = "[^"]+".*?texture0 = (null|"[^"]*")', t, re.S)]


@lru_cache(None)
def mean(tex):
    return np.asarray(Image.open(io.BytesIO(read(KIT + tex))).convert("RGB").resize((8, 8), Image.BOX), float).mean((0, 1))


def rough(m, tex):
    """how matt the map's own ground is where it shows this picture"""
    t = text(INDEX[m]["terrain"]) if (INDEX.get(m) or {}).get("terrain") else ""
    k = re.search(r'rough = ([0-9.]+)(?:(?!rough = ).)*?texture0 = "%s"' % re.escape(tex), t, re.S)
    return float(k.group(1)) if k else .94


INDEX = json.loads(read(KIT + "index.json"))
MAPS = json.loads(read("data/map.json"))
_B = None


def blocks(m):
    """W, D (cells of half a metre), top (solid), any (with water), id, reach"""
    global _B
    if _B is None:
        _B = np.load(Path(__file__).with_name("blocks.npz"))
    a = _B[m]
    return dict(W=a.shape[2], D=a.shape[1], top=a[0].astype(int), any=a[1].astype(int), id=a[2].astype(int), reach=a[3] > 0)


class Surface:
    """the drawn ground seen from above: what lies at a point (height, picture, place in the picture, colour)"""

    def __init__(self, name, box, band):
        ch, groups, self.pics = model(name)
        P = ch[0]
        T, M = np.concatenate(groups), np.concatenate([np.full(len(g), i) for i, g in enumerate(groups)])
        p = P[T]
        lo, hi = p.min(1), p.max(1)
        x0, x1, z0, z1 = box
        near = (hi[:, 0] > x0 - 12) & (lo[:, 0] < x1 + 12) & (hi[:, 2] > z0 - 12) & (lo[:, 2] < z1 + 12)
        inner = (lo[:, 0] > x0 + band) & (hi[:, 0] < x1 - band) & (lo[:, 2] > z0 + band) & (hi[:, 2] < z1 - band)
        a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
        den = a[:, 0] * b[:, 2] - b[:, 0] * a[:, 2]                         # (twice the area seen from above; the sign tells up from down)
        up = np.cross(a, b)[:, 1] > 1e-7
        k = np.flatnonzero(near & ~inner & up & (np.abs(den) > 1e-9))
        self.p0, self.a, self.b, self.den, self.mat = p[k, 0], a[k], b[k], den[k], M[k]
        self.lo, self.hi = lo[k], hi[k]
        uv = ch[4][T[k]]
        self.uv0, self.ua, self.ub = uv[:, 0], uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        c = ch[2][T[k]][..., :3] * 255 if 2 in ch else np.full((len(k), 3, 3), 255.)
        self.c0, self.ca, self.cb = c[:, 0], c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]
        nor = np.cross(a, b)
        size = np.linalg.norm(nor, axis=1)
        k = np.flatnonzero(near & ~inner & (size > 1e-6) & (np.abs(nor[:, 1]) < .6 * size))
        self.wp, self.wn, self.wa, self.wm, self.wuv = p[k], nor[k] / size[k][:, None], size[k], M[k], ch[4][T[k]]
        self.wc = (ch[2][T[k]][..., :3] * 255 if 2 in ch else np.full((len(k), 3, 3), 255.)).mean(1)

    def wall(self, x, z, y0, y1, out, want):
        """the steep face nearest to a point, looking towards want: (picture, matrix, colour, y from, y to); the matrix takes (metres outward, height, 1) to the picture"""
        if not len(self.wp):
            return None
        lo, hi = self.wp.min(1), self.wp.max(1)
        q = np.hypot(np.maximum(np.maximum(lo[:, 0] - x, x - hi[:, 0]), 0), np.maximum(np.maximum(lo[:, 2] - z, z - hi[:, 2]), 0))
        look = self.wn[:, 0] * want[0] + self.wn[:, 2] * want[1]
        for k in np.argsort(-self.wa * ((q < 1.6) & (look > .55) & (hi[:, 1] > y0 + .1) & (lo[:, 1] < y1 - .1)))[:6]:
            if q[k] >= 1.6 or look[k] <= .55 or hi[k, 1] <= y0 + .1 or lo[k, 1] >= y1 - .1:
                return None
            P = self.wp[k]
            A = np.c_[(P[:, 0] - x) * out[0] + (P[:, 2] - z) * out[1], P[:, 1], np.ones(3)]
            if abs(np.linalg.det(A)) > 1e-3:
                same = (q < 1.6) & (look > .55) & (self.wm == self.wm[k])
                return self.pics[self.wm[k]], np.linalg.solve(A, self.wuv[k]), self.wc[k], lo[same, 1].min(), hi[same, 1].max()
        return None

    def at(self, pts, below=None):
        """pts n x 2 (x, z) -> dict of arrays; hit False where there is no ground"""
        pts = np.asarray(pts, float)
        n = len(pts)
        o = dict(hit=np.zeros(n, bool), y=np.full(n, -99.), mat=np.zeros(n, int), uv=np.zeros((n, 2)), J=np.zeros((n, 2, 2)), col=np.full((n, 3), 255.))
        if not len(self.p0):
            return o
        for s in range(0, n, 48):
            q = pts[s:s + 48]
            cand = np.flatnonzero((self.hi[:, 0] >= q[:, 0].min()) & (self.lo[:, 0] <= q[:, 0].max()) & (self.hi[:, 2] >= q[:, 1].min()) & (self.lo[:, 2] <= q[:, 1].max()))
            if not len(cand):
                continue
            dx, dz = q[:, 0, None] - self.p0[cand, 0], q[:, 1, None] - self.p0[cand, 2]
            a, b, d = self.a[cand], self.b[cand], self.den[cand]
            u, v = (dx * b[:, 2] - b[:, 0] * dz) / d, (a[:, 0] * dz - dx * a[:, 2]) / d
            y = np.where((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6), self.p0[cand, 1] + u * a[:, 1] + v * b[:, 1], -99.)
            if below is not None:
                y = np.where(y > below, -99., y)
            j = y.argmax(1)
            r = np.arange(len(q))
            k = cand[j]
            i = s + r
            o["y"][i], o["hit"][i], o["mat"][i] = y[r, j], y[r, j] > -90, self.mat[k]
            U, V = u[r, j][:, None], v[r, j][:, None]
            o["uv"][i] = self.uv0[k] + U * self.ua[k] + V * self.ub[k]
            o["col"][i] = self.c0[k] + U * self.ca[k] + V * self.cb[k]
            A, B, D = self.a[k], self.b[k], self.den[k][:, None]
            o["J"][i, :, 0] = (self.ua[k] * B[:, 2:3] - self.ub[k] * A[:, 2:3]) / D
            o["J"][i, :, 1] = (self.ub[k] * A[:, 0:1] - self.ua[k] * B[:, 0:1]) / D
        return o
