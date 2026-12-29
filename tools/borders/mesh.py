"""Meshes for the map borders: positions, normals, one picture per part and a colour per corner, written in the engine's own
model format (SMDL v1). World units: x east, y up, z north, one metre each; faces are wound so that their cross product points outside (as in the shipped models)."""
from math import cos, pi, sin
import struct

import numpy as np

WHITE = (255, 255, 255)


class Mesh:
    def __init__(self):
        self.parts = {}                                                     # material -> [positions, normals, uvs, colours, triangles]

    def tris(self, mat, pos, tri, uv, col=WHITE, nor=None):
        """pos n x 3, tri k x 3 (counter-clockwise from outside), uv n x 2 (v down), col one colour or n x 3"""
        pos, tri = np.asarray(pos, float).reshape(-1, 3), np.asarray(tri, int).reshape(-1, 3)
        if nor is None:
            f = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
            nor = np.zeros_like(pos)
            for k in range(3):
                np.add.at(nor, tri[:, k], f)
        nor = np.asarray(nor, float)
        nor = nor / np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-9)
        c = np.broadcast_to(np.asarray(col, float), pos.shape) if np.ndim(col) < 2 else np.asarray(col, float)
        p = self.parts.setdefault(mat, [[], [], [], [], [], 0])
        for i, v in enumerate((pos, nor, np.asarray(uv, float).reshape(-1, 2), np.clip(c, 0, 255))):
            p[i].append(v)
        p[4].append(tri + p[5])
        p[5] += len(pos)

    def quad(self, mat, p, uv=None, col=WHITE):
        """four corners, counter-clockwise from outside; uv defaults to metres"""
        p = np.asarray(p, float)
        if uv is None:
            uv = (0, 0), (1, 0), (1, 1), (0, 1)
        self.tris(mat, p, ((0, 1, 2), (0, 2, 3)), uv, col)

    def box(self, mat, x0, x1, y0, y1, z0, z1, s=2., col=WHITE, faces="nsewt"):
        X, Y, Z = x1 - x0, y1 - y0, z1 - z0
        f = {"s": ([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], [(0, Y), (0, 0), (X, 0), (X, Y)]),
             "n": ([(x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, y0, z1)], [(0, Y), (0, 0), (X, 0), (X, Y)]),
             "w": ([(x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0)], [(0, Y), (0, 0), (Z, 0), (Z, Y)]),
             "e": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], [(0, Y), (0, 0), (Z, 0), (Z, Y)]),
             "t": ([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], [(0, Z), (0, 0), (X, 0), (X, Z)]),
             "b": ([(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)], [(0, Z), (0, 0), (X, 0), (X, Z)])}
        for k in faces:
            p, uv = f[k]
            self.quad(mat, p, np.asarray(uv, float) / s, col)

    def tube(self, mat, a, b, r, k=8, col=WHITE, s=1., caps=True, squash=1.):
        """a round beam from a to b"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        L = np.linalg.norm(d)
        d /= L
        u = np.cross((0, 1, 0), d)
        u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array((1., 0, 0))
        v = np.cross(d, u) * squash
        t = np.arange(k + 1) * 2 * pi / k
        ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * v
        pos = np.concatenate((a + ring * r, b + ring * r))
        i = np.arange(k)
        tri = np.concatenate((np.c_[i, i + 1, i + k + 2], np.c_[i, i + k + 2, i + k + 1]))
        uv = np.concatenate((np.c_[np.zeros(k + 1), t / pi], np.c_[np.full(k + 1, L / s), t / pi]))
        n = np.concatenate((ring, ring))
        f = np.cross(pos[tri[0, 1]] - pos[tri[0, 0]], pos[tri[0, 2]] - pos[tri[0, 0]])
        if f @ n[tri[0, 0]] < 0:
            tri = tri[:, ::-1]
        self.tris(mat, pos, tri, uv, col, n)
        if caps:
            for c, o, w in ((a, 0, -d), (b, k + 1, d)):
                q = np.concatenate((c[None], pos[o:o + k + 1]))
                tr = np.c_[np.zeros(k, int), i + 1, i + 2]
                f = np.cross(q[1] - q[0], q[2] - q[0])
                self.tris(mat, q, tr if f @ w > 0 else tr[:, ::-1], np.full((k + 2, 2), .5), col)

    def add(self, other, mat=None, at=(0, 0, 0), yaw=0.):
        c, s = cos(yaw), sin(yaw)
        M = np.array(((c, 0, -s), (0, 1, 0), (s, 0, c)))                    # rows: x' = x c + z s (heading as the game turns models)
        for k, (p, n, u, co, t, _) in other.parts.items():
            for a, b, d, e, f in zip(p, n, u, co, _split(t, p)):
                self.tris((mat or {}).get(k, k), a @ M + np.asarray(at, float), f, d, e, b @ M)

    def count(self):
        return sum(sum(len(t) for t in p[4]) for p in self.parts.values())


def _split(t, p):
    o, out = 0, []
    for tri, pos in zip(t, p):
        out.append(tri - o)
        o += len(pos)
    return out


def smdl(mesh, order):
    P, N, U, C, G, o = [], [], [], [], [], 0
    for m in order:
        p = mesh.parts[m]
        for a, b in zip((P, N, U, C), p):
            a.append(np.concatenate(b))
        G.append(np.concatenate(p[4]).reshape(-1) + o)
        o += p[5]
    P, N, U, C = (np.concatenate(a) for a in (P, N, U, C))
    P, U = np.round(P * 128) / 128, np.round(U * 512) / 512                 # (even steps: a quarter of the size once packed, nothing to see)
    n = (np.rint(N * 48) * 682).astype(">i2")
    C = np.minimum(np.rint(C / 3) * 3, 255)
    c = np.concatenate((C, np.full((len(C), 1), 255)), 1).astype("u1")
    ch = ((0, 1, 0, 3, 0, P.astype(">f4")), (1, 4, 1, 3, 12, n), (4, 1, 0, 2, 20, U.astype(">f4")), (2, 5, 1, 4, 28, c))
    d = bytearray(b"SMDL\x00\x01\x00\x00\x00") + bytes([len(ch)]) + struct.pack(">I", len(P) * 32)
    for role, kind, norm, width, off, v in ch:
        d += struct.pack(">6BII", role, kind, norm, width, 32, 0, off, len(P)) + v.tobytes()
    d += bytes(4) + bytes([len(G)])
    for g in G:
        kind, dt = (7, ">u4") if len(P) > 65535 or len(g) > 65535 else (3, ">u2")
        raw = g.astype(dt).tobytes()
        d += struct.pack(">4BII", 4, 0, 0, kind, len(raw), len(g)) + raw + bytes(4)
    return bytes(d + bytes(14)), P.min(0), P.max(0)


def pm(mdl, lo, hi, mats):
    """mats: [(name, picture, roughness)]"""
    b = [round(float(v), 4) for v in np.concatenate(((lo + hi) / 2, np.maximum((hi - lo) / 2, .02)))]
    rows = "\n".join('  { name = "%s" tec = "pbr.basic" mtype = 0 basecol = 0xffffffff rough = %.2f metal = 0.0 mparam = 0xff000000 '
                     'texmap = 0 texture0 = "tex/%s" texture1 = null texture2 = null }' % m for m in mats)
    return 'return {\nmodeldata = "%s.mdl"\nbnd = %s\nmaterial = [\n%s\n]\n}\n' % (mdl, b, rows)
