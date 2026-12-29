"""The land beyond a map: the ground at the edge carried on outward with its own pictures and heights, roads and water too, rising
into low hills with trees and falling away behind them, so that no straight cut is ever seen."""
import re
import zlib

import numpy as np

from . import world
from .mesh import Mesh

ROAD, WATER = {194}, {8}
OUT = np.array((-.3, .7, 1.7, 3., 4.6, 6.4, 8.4, 10.6, 12.8, 14.2))            # rows of the skirt, metres from the edge
SOUTH = np.array((-.3, .6, 1.4, 2.4, 3.2))
# the engine's own ground blocks, as they look in the game (measured beside boards of known greys): picture, colour over it
LOOKS = {"34": ["meadow", [42, 56, 20]], "66": ["meadow", [84, 184, 12]], "226": ["earth", [199, 164, 78]], "291": ["rock", [150, 150, 156]], "194": ["earth", [186, 148, 104]], "259": ["paving", [152, 140, 134]],
         "2": ["rock", [76, 25, 25]], "770": ["earth", [183, 133, 98]], "1538": ["earth", [110, 62, 74]], "1826": ["snow", [136, 162, 170]], "707": ["rock", [122, 142, 168]], "227": ["earth", [96, 60, 40]]}
ONTOP = {34, 66, 259, 2, 770, 1538, 1826, 707}                              # these hide a drawn ground that lies closer than 3 cm over them


BORE = {"crag": (1.85, 1.55, 1.60, 6.0, .5), "frame": (1.70, 1.35, 1.45, 4.6, .25)}          # the opening of a cave mouth: half, side, rise, deep, bend (tools/cave_mouths.py)


def hollow(g, m):
    """keeps the dark passage behind every cave mouth of the map (cm_crag, cm_frame) free of a border mesh; -> triangles taken out"""
    gone = 0
    for p in (world.INDEX.get(m) or {}).get("placements", []):
        shape = p[0].split("_")[1] if p[0].startswith("cm_") else ""
        if shape not in BORE:
            continue
        half, side, rise, deep, bend = BORE[shape]
        x, y, z, size, yaw = p[1:6]

        def local(q):
            q = q - (x, y, z)
            lz = (q[..., 0] * np.sin(yaw) + q[..., 2] * np.cos(yaw)) / size
            lx = (q[..., 0] * np.cos(yaw) - q[..., 2] * np.sin(yaw)) / size - bend * np.clip(lz / deep, 0, 1) ** 2 * deep * .45
            return lx, q[..., 1] / size, lz
        for mat, part in g.parts.items():
            pos, nor, uv, col = (np.concatenate(v).astype(float) for v in part[:4])
            tri = np.concatenate(part[4])
            for _ in range(8):                                              # what is near is cut small first, so that the hole follows the rock
                lx, ly, lz = local(pos[tri])
                near = (lx.min(1) < half + .3) & (lx.max(1) > -half - .3) & (lz.min(1) < deep + .3) & (lz.max(1) > -.2) & (ly.max(1) > .05) & (ly.min(1) < side + rise + .3)
                e = np.stack([np.linalg.norm(pos[tri[:, k]] - pos[tri[:, (k + 1) % 3]], axis=1) for k in range(3)], 1)
                big = near & (e.max(1) > .3)
                if not big.any():
                    break
                t, k = tri[big], e[big].argmax(1)
                i = np.arange(len(t))
                a, b, c = t[i, k], t[i, (k + 1) % 3], t[i, (k + 2) % 3]
                n = np.arange(len(t)) + len(pos)
                pos, nor, uv, col = (np.concatenate((v, (v[a] + v[b]) / 2)) for v in (pos, nor, uv, col))
                tri = np.concatenate((tri[~big], np.c_[a, n, c], np.c_[n, b, c]))
            lx, ly, lz = local(pos[tri])
            mx, my, mz = lx.mean(1), ly.mean(1), lz.mean(1)
            top = side + rise * np.sqrt(np.clip(1 - (mx / (half + .1)) ** 2, 0, 1)) + .1
            bad = (abs(mx) < half + .1) & (mz > .1) & (mz < deep + .1) & (ly.max(1) > .06) & (my < top)
            if bad.any():
                gone += int(bad.sum())
                tri = tri[~bad]
                used, back = np.unique(tri, return_inverse=True)
                part[:4] = [[v[used]] for v in (pos, nor, uv, col)]
                part[4], part[5] = [back.reshape(-1, 3)], len(used)
    return gone


def rng(m, salt=0):
    return np.random.default_rng(zlib.crc32(("%s/%s" % (m, salt)).encode()))


def noise(x, z, seed, size):
    """smooth noise, 0..1, anywhere on the plane"""
    def h(i, j):
        n = (i * 374761393 + j * 668265263 + seed * 1274126177) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 65535.
    x, z = np.asarray(x, float) / size, np.asarray(z, float) / size
    i, j = np.floor(x).astype("i8"), np.floor(z).astype("i8")
    f, g = x - i, z - j
    f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


def ringblur(v, s):
    """gaussian along the closed ring, s in cells; one number or one per cell"""
    if s < .3:
        return v.copy()
    k = int(min(3 * s, len(v) // 2 - 1))
    w = np.exp(-.5 * (np.arange(-k, k + 1) / s) ** 2)
    w /= w.sum()
    e = np.concatenate((v[-k:], v, v[:k]))
    return np.convolve(e, w, "valid")


def _joined(m):
    """numbers the joined areas of a mask"""
    lab, n = np.zeros(m.shape, int), 0
    for j, i in np.argwhere(m):
        if lab[j, i]:
            continue
        n += 1
        todo = [(j, i)]
        lab[j, i] = n
        while todo:
            a, b = todo.pop()
            for u, v in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if 0 <= u < m.shape[0] and 0 <= v < m.shape[1] and m[u, v] and not lab[u, v]:
                    lab[u, v] = n
                    todo.append((u, v))
    return lab


def _far(stop):
    """distance in cells to the nearest stop (two sweeps, good enough here)"""
    d = np.where(stop, 0., 1e6)
    H, W = d.shape
    for _ in range(2):
        for j in range(H):
            if j:
                d[j] = np.minimum(d[j], d[j - 1] + 1)
            for i in range(1, W):
                d[j, i] = min(d[j, i], d[j, i - 1] + 1, (d[j - 1, i - 1] + 1.41) if j else 1e6)
        d = d[::-1, ::-1]
    return d


class Land:
    def __init__(self, m, style):
        self.m, self.st = m, style
        b = self.b = world.blocks(m)
        W, D = b["W"], b["D"]
        kit = world.INDEX.get(m) or {}
        self.kit = kit
        self.W, self.D = W / 2, D / 2
        self.drawn = bool(kit.get("terrain"))
        # the ring of edge cells: south (west to east), east, north (east to west), west; each with its way out
        self.cells = [(i, 0, 0, -1) for i in range(W)] + [(W - 1, j, 1, 0) for j in range(D)] + [(i, D - 1, 0, 1) for i in range(W - 1, -1, -1)] + [(0, j, -1, 0) for j in range(D - 1, -1, -1)]
        C = np.array(self.cells)
        self.n = len(C)
        self.cx, self.cz = (C[:, 0] + .5) / 2, (C[:, 1] + .5) / 2
        self.nx, self.nz = C[:, 2], C[:, 3]
        self.id = b["id"][C[:, 1], C[:, 0]]
        self.top, self.any = b["top"][C[:, 1], C[:, 0]] / 2., b["any"][C[:, 1], C[:, 0]] / 2.
        self.walk = b["reach"][C[:, 1], C[:, 0]]
        self.side = np.concatenate([np.full(k, i) for i, k in enumerate((W, D, W, D))])
        self.ext = np.zeros(4)                                              # how far the drawn ground already runs past the map: s e n w
        self.surf = self.sea = None
        self.wide = [False] * 4                                             # (the map's own water already reaches past what is seen)
        self.hump = None
        self.inset = np.zeros(self.n)
        self.over = [False] * 4
        self.road = np.isin(self.id, list(ROAD))
        self.water = np.isin(self.id, list(WATER))
        if self.drawn:
            self._drawn()
        else:
            self._blocks()
        if self.st.get("fade") and self.drawn:                              # (cave rock that changes its picture every step or two: one picture carries on)
            def rock(t):
                return t and not re.search("floor|path|road|sand|earth|water|paving", t) and re.search("cave|rock|scree|relief|cliff|stone", t)
            for k in range(4):
                idx = np.flatnonzero(self.side == k)
                cut = [0] + [i for i in range(1, len(idx)) if self.mat[idx[i]] != self.mat[idx[i - 1]]] + [len(idx)]
                long = [i for a, b in zip(cut, cut[1:]) if b - a >= 5 and rock(self.mat[idx[a]]) for i in range(a, b)]
                for a, b in zip(cut, cut[1:]):
                    for i in range(a, b) if b - a < 5 and long else ():
                        q, j = idx[min(long, key=lambda v: abs(v - i))], idx[i]
                        if self.mat[j] and not self.water[j] and not self.road[j] and rock(self.mat[j]) and abs(self.y[j] - self.y[q]) < 2.5:
                            self.mat[j], self.uv[j], self.J[j], self.col[j], self.flat[j] = self.mat[q], self.uv[q], self.J[q], self.col[q], self.flat[q]
                            self.ax[j], self.az[j] = self.ax[q], self.az[q]
        if self.st.get("ends"):                                             # (a garden wall that reaches the edge ends there; the ground runs on)
            i = np.arange(self.n)[:, None]
            low = self.y[(i + np.arange(-4, 5)) % self.n].min(1)
            low = low[(i + np.arange(-4, 5)) % self.n].max(1)
            for j in np.flatnonzero((self.y - low > 1.2) & ~self.water):
                q = next((j + s * k) % self.n for k in range(1, 12) for s in (1, -1) if self.y[(j + s * k) % self.n] - low[(j + s * k) % self.n] < .3)
                self.y[j], self.mat[j], self.uv[j], self.J[j], self.col[j], self.flat[j] = low[j], self.mat[q], self.uv[q], self.J[q], self.col[q], self.flat[q]
                self.ax[j], self.az[j] = self.ax[q], self.az[q]
        if self.st.get("level") is not None:                                # (a building: outside its walls lies a paved court)
            self.y[:], self.hit[:], self.water[:], self.flat[:], self.inset[:] = self.st["level"] - .3, True, False, True, 3.
            self.mat, self.col[:] = ["tex/rs1_detail_%s.png" % LOOKS["259"][0]] * self.n, LOOKS["259"][1]
            self.J[:], self.uv = ((.25, 0), (0, -.25)), np.c_[self.cx * .25, -self.cz * .25]
            self.ax, self.az = self.cx.copy(), self.cz.copy()

    # ---------------------------------------------------------------------------------------- what the edge is made of
    def _drawn(self):
        self.surf = s = world.Surface(self.kit["terrain"], (0, self.W, 0, self.D), 5.6)
        for k in range(4):
            i = np.flatnonzero(self.side == k)[::4]
            for e in (.6, 1.6, 3., 5., 7., 9., 12.):
                a = s.at(np.c_[self.cx[i] + self.nx[i] * (.25 + e), self.cz[i] + self.nz[i] * (.25 + e)])
                if a["hit"].mean() < .7:
                    break
                self.ext[k] = e
        self.ext[self.ext < 1] = 0
        for k in np.flatnonzero(self.ext >= 1.6):                           # (ground that runs on with a smeared picture is covered)
            i = np.flatnonzero(self.side == k)[::4]
            a = s.at(np.c_[self.cx[i] + self.nx[i] * 1.5, self.cz[i] + self.nz[i] * 1.5])
            J = a["J"][a["hit"]]
            v, w = np.linalg.norm(J[:, :, 0], axis=1), np.linalg.norm(J[:, :, 1], axis=1)
            out, along = (w, v) if k in (0, 2) else (v, w)
            if len(J) and np.median(out) < .15 * np.median(along):
                self.over[k], self.ext[k] = True, 0
        e = self.ext[self.side]
        self.ax, self.az = self.cx + self.nx * (e + .13), self.cz + self.nz * (e + .13)     # just inside the last of the ground
        a = s.at(np.c_[self.ax, self.az], below=self.st.get("ceiling", 99.))
        if self.kit.get("hideStockScenery"):                                # (a ragged end: the land goes on from where the drawn ground stops)
            for d in (.4, .8, 1.3, 1.9, 2.6, 3.4):
                i = np.flatnonzero(~a["hit"])
                if len(i):
                    self._inward(a, i, d, lambda q: q["hit"])
            if self.st.get("fade"):                                         # (caves: the rock stops a hand short of the edge, the floor under it doesn't)
                self._inward(a, i := np.flatnonzero((self.inset == 0) & ~self.walk), .8, lambda q, y=a["y"][i]: q["hit"] & (q["y"] > y + .25))
        self.y = np.where(a["hit"], a["y"], self.top)
        self.hit = a["hit"]
        self.mat = [s.pics[i] if h else None for i, h in zip(a["mat"], a["hit"])]
        self.uv, self.J, self.col = a["uv"], a["J"], a["col"]
        q = s.at(np.c_[self.ax - self.nx * .6, self.az - self.nz * .6], below=self.st.get("ceiling", 99.))
        same = q["hit"] & a["hit"] & (q["mat"] == a["mat"]) & (np.abs(q["y"] - a["y"]) < .5)
        self.col = np.where(same[:, None], q["col"], a["col"])               # (some grounds darken in the last hand's breadth)
        self.y = np.where(same, np.maximum(self.y, q["y"]), self.y)
        self.flat = np.linalg.norm(self.J, axis=(1, 2)) > .09                # (a tiling picture laid flat on the ground: it simply goes on)
        w = self.kit.get("water")
        self.wy = self.any - .12
        if w:
            self.sea = world.Surface(w, (0, self.W, 0, self.D), 3.)
            q = world.model(w)[0][0]
            self.wide = [-q[:, 2].min() > 6, q[:, 0].max() - self.W > 9, q[:, 2].max() - self.D > 9, -q[:, 0].min() > 9]
            q = self.sea.at(np.c_[self.cx + self.nx * .1, self.cz + self.nz * .1])
            q2 = self.sea.at(np.c_[self.cx - self.nx * .4, self.cz - self.nz * .4])
            for k in q:
                q[k] = np.where(q["hit"].reshape((-1,) + (1,) * (q[k].ndim - 1)) if k != "hit" else False, q[k], q2[k]) if k != "hit" else q[k]
            q["hit"] = q["hit"] | q2["hit"]
            self.wq = q
            self.water = q["hit"] & (q["y"] > self.y + .02)
            self.wy = np.where(self.water, q["y"], self.wy)
        elif self.kit.get("hideStockScenery"):
            self.water[:] = False
        for i in np.flatnonzero(~self.hit & ~self.water):                   # (a gap in the drawn ground: the block's own look)
            if not self.kit.get("hideStockScenery"):
                self._block(i)
        if not self.kit.get("hideStockScenery"):
            for i in np.flatnonzero(self.hit & ~self.water & np.isin(self.id, list(ONTOP - self.st.get("shown", set()))) & (self.y - self.any < .035)):
                self._block(i)

    def _inward(self, a, i, d, ok):
        x, z = self.ax[i] - self.nx[i] * d, self.az[i] - self.nz[i] * d
        q = self.surf.at(np.c_[x, z], below=self.st.get("ceiling", 99.))
        ok = ok(q)
        for key in a:
            a[key][i[ok]] = q[key][ok]
        self.ax[i[ok]], self.az[i[ok]], self.inset[i[ok]] = x[ok], z[ok], d + .13

    def _block(self, i):
        d, c = LOOKS.get(str(int(self.id[i])), ["rock", [150, 150, 150]])
        self.mat[i], self.col[i], self.flat[i] = "tex/rs1_detail_%s.png" % d, c, True
        self.J[i], self.uv[i] = ((.25, 0), (0, -.25)), (self.cx[i] * .25, -self.cz[i] * .25)

    def _blocks(self):
        self.y = np.where(self.top > 0, self.top, self.any)
        self.hit = np.ones(self.n, bool)
        self.mat, self.col = [], np.zeros((self.n, 3))
        for i, k in enumerate(self.id):
            d, c = LOOKS.get(str(int(k)), ["rock", [150, 150, 150]])
            c = [173, 107, 34] if k in (194, 226) else c                          # (golden sand where the blocks themselves are seen)
            if self.water[i]:
                d, c = LOOKS.get("226", ["earth", [220, 190, 140]])
            self.mat.append("tex/rs1_detail_%s.png" % d)
            self.col[i] = c
        self.J = np.zeros((self.n, 2, 2))
        self.J[:, 0, 0], self.J[:, 1, 1] = .25, -.25
        self.uv = np.c_[self.cx * .25, -self.cz * .25]
        self.flat = np.ones(self.n, bool)
        self.wy = self.any - .14
        self.ax, self.az = self.cx.copy(), self.cz.copy()

    # ---------------------------------------------------------------------------------------- the skirt
    def rows(self, k):
        return SOUTH if k == 0 else OUT

    OUT = OUT

    def build(self):
        st, seed = self.st, zlib.crc32(self.m.encode()) & 0xffff
        self.seed = seed
        x0, x1, z0, z1 = -self.ext[3], self.W + self.ext[1], -self.ext[0], self.D + self.ext[2]
        self.rect = x0, x1, z0, z1
        calm = (self.road | self.water).astype(float)
        calm = np.clip(ringblur(calm, 2.4) * 2.4, 0, 1)
        self.amp = (1 - calm) * st.get("hill", 1.6)
        if st.get("mound"):
            self._mound(g := Mesh(), st["mound"], seed)
        step = np.abs(np.diff(np.r_[self.y, self.y[:1]])) > .3               # a ledge between cell i and i + 1
        if self.surf is not None:                                           # (a steep slope is no ledge)
            j = np.r_[np.arange(1, self.n), 0]
            mx, mz = (self.ax + self.ax[j]) / 2, (self.az + self.az[j]) / 2
            tx, tz = (self.ax[j] - self.ax) * .22, (self.az[j] - self.az) * .22
            u, v = (self.surf.at(np.c_[mx + e * tx, mz + e * tz], below=self.st.get("ceiling", 99.)) for e in (-1, 1))
            step &= ~(u["hit"] & v["hit"] & (np.abs(u["y"] - v["y"]) < .62 * np.abs(self.y[j] - self.y)))
        self.blur = [ringblur(self.y, self.st.get("soft", .3) * d if d > 1 else 0) for d in OUT]
        south = self.walk & (self.side == 0)                                # (nothing rises in front of somebody at the south edge)
        self.blur = [np.where(south, np.minimum(v, self.y), v) for v in self.blur]
        if st.get("down") is not None:                                       # (castle hedges and walls end; the court beyond is level)
            self.blur = [np.minimum(v, st["down"]) if d > 2 else v for v, d in zip(self.blur, OUT)]
        g, sea = (g if st.get("mound") else Mesh()), Mesh()
        off = st.get("off", {})
        # breaks along each side: where the picture changes, at ledges, and every few cells
        for k in range(4):
            idx = np.flatnonzero(self.side == k)
            runs, a = [], 0
            for i in range(1, len(idx) + 1):
                if i == len(idx) or self.mat[idx[i]] != self.mat[idx[a]] or step[idx[i - 1]] or (self.flat[idx[i]] and np.abs(self.col[idx[i]] - self.col[idx[i - 1]]).max() > 40):
                    runs.append((a, i))
                    a = i
            horizontal = k in (0, 2)
            L0, L1 = (x0, x1) if horizontal else (z0, z1)
            rows = self.rows(k)
            for r, (a, b) in enumerate(runs):
                if self.id[idx[a]] in off.get(k, ()):
                    continue
                n = max(1, int(np.ceil((b - a) / st.get("cell", 3))))
                cuts = np.linspace(a, b, n + 1)
                if k in (1, 2):
                    pass
                s = cuts / 2.                                               # metres along the ring
                c = np.clip(np.round(cuts - .5).astype(int), a, b - 1)      # the cell each cut speaks for
                size = self.W if horizontal else self.D
                t = (L0 + s / size * (L1 - L0)) if k in (0, 1) else (L1 - s / size * (L1 - L0))
                cc = idx[c]
                if horizontal and r == 0:                                   # the corners belong to the south and north sides
                    e = (OUT if k == 2 else OUT)[1:][::-1]
                    t = np.r_[(t[0] - e) if k == 0 else (t[0] + e), t]
                    cc = np.r_[np.full(len(e), cc[0]), cc]
                if horizontal and r == len(runs) - 1:
                    e = OUT[1:]
                    t = np.r_[t, (t[-1] + e) if k == 0 else (t[-1] - e)]
                    cc = np.r_[cc, np.full(len(e), cc[-1])]
                self._strip(g, k, t, cc, rows, seed)
                if r:
                    self._ledge(g, k, t[0] if not (horizontal and r == 0) else t[0], idx[a - 1], idx[a], rows, seed)
            if self.water.any() and not self.wide[k]:
                self._sea(sea, k, idx)
        return g, sea

    def _mound(self, g, amp, seed):
        """the flat tops nobody can reach become hilltops: a skin over them that rises from their rim"""
        b = self.b
        t, W, D = b["top"], b["W"], b["D"]
        low = float(np.median(t[b["reach"]])) if b["reach"].any() else 4.
        ids = self.st.get("ground", (291, 1826, 34, 66, 2, 770, 1538, 226, 866, 802, 1361, 419, 72, 386, 2050, 1410, 994))
        m = ~b["reach"] & (t >= low + 5) & (np.isin(b["id"], ids) | (b["id"] > 8000))
        lab = _joined(m)
        for i in range(1, lab.max() + 1):
            q = lab == i
            if q.sum() < 60 or not (q[0].any() or q[-1].any() or q[:, 0].any() or q[:, -1].any()):
                m[q] = False
        if not m.any():
            return
        hold = ~m
        for p in self.kit.get("placements", []):
            i, j = int(p[1] * 2), int(p[3] * 2)
            if 0 <= i < W and 0 <= j < D and m[j, i] and p[2] > t[j, i] / 2 - 1.2:
                hold[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2] = True
        d = _far(hold) / 2.                                                 # metres from the rim (the map's own edge is no rim)
        jj, ii = np.arange(D + 1), np.arange(W + 1)                         # corners of the cells
        pad = np.pad(d, 1, mode="edge")
        dc = np.minimum(np.minimum(pad[:-1, :-1], pad[1:, :-1]), np.minimum(pad[:-1, 1:], pad[1:, 1:]))
        X, Z = np.meshgrid(ii / 2., jj / 2.)
        r = 1 - np.exp(-np.maximum(dc - .5, 0) / 2.2)
        H = amp * r * (.35 + 1.0 * noise(X, Z, seed + 3, 6.) + .3 * noise(X, Z, seed + 4, 2.3))
        cap = np.full(t.shape, 99.)                                         # no hilltop between the camera and somebody on the ground behind it
        see = np.where(b["reach"], t / 2. + 1. + .78 * (jj[:-1, None] / 2. + .25), 99.)
        for j in range(D - 2, -1, -1):
            cap[j] = np.minimum(cap[j + 1], see[j + 1])
        cap = np.minimum.reduce([np.roll(cap, k, 1) for k in range(-4, 5)]) - .78 * (jj[:-1, None] / 2. + .25) - t / 2.
        cap = np.pad(np.maximum(cap - .1, .12), 1, mode="edge")
        H = np.minimum(H, np.minimum(np.minimum(cap[:-1, :-1], cap[1:, :-1]), np.minimum(cap[:-1, 1:], cap[1:, 1:])))
        self.cap = cap[1:-1, 1:-1]
        if self.surf is not None:
            top = world.Surface(self.kit["terrain"], (0, self.W, 0, self.D), 99.)
        e, f = (D // 2) * 2, (W // 2) * 2                                   # a metre a cell well inside, half a metre at the rim
        big = (m & (d >= 1.4))[:e, :f].reshape(e // 2, 2, f // 2, 2)
        big = big.all((1, 3)) & (np.ptp(t[:e, :f].reshape(e // 2, 2, f // 2, 2).transpose(0, 2, 1, 3).reshape(e // 2, f // 2, 4), axis=2) == 0)
        fine = m.copy()
        fine[:e, :f] &= ~np.repeat(np.repeat(big, 2, 0), 2, 1)
        need = np.concatenate((np.argwhere(big) * 2, np.argwhere(fine)))
        S = np.r_[np.full(int(big.sum()), 2), np.full(int(fine.sum()), 1)]
        cx, cz = (need[:, 1] + S * .5) / 2, (need[:, 0] + S * .5) / 2
        if self.surf is not None:
            a = top.at(np.c_[cx, cz], below=self.st.get("ceiling", 99.))
            T0 = t[need[:, 0], need[:, 1]] / 2.
            y0 = np.where(a["hit"], a["y"], T0)
            C, mats = a["col"], [top.pics[i] if h else None for i, h in zip(a["mat"], a["hit"])]
            bid = b["id"][need[:, 0], need[:, 1]]
            for n in np.flatnonzero(~a["hit"] | (np.isin(bid, list(ONTOP - self.st.get("shown", set()))) & (y0 - T0 < .035))) if not self.kit.get("hideStockScenery") else ():
                k = LOOKS.get(str(int(bid[n])), ["rock", [150, 150, 150]])
                mats[n], C[n], a["J"][n], a["uv"][n] = "tex/rs1_detail_%s.png" % k[0], k[1], ((.25, 0), (0, -.25)), (cx[n] * .25, -cz[n] * .25)
                a["mat"][n] = -1
            corner = top.at(np.c_[np.clip(X.ravel(), .02, self.W - .02), np.clip(Z.ravel(), .02, self.D - .02)], below=self.st.get("ceiling", 99.))
            Y = np.where(corner["hit"], corner["y"], -99.).reshape(X.shape)
        else:
            y0 = t[need[:, 0], need[:, 1]] / 2.
            look = [LOOKS.get(str(int(k)), ["rock", [150, 150, 150]]) for k in b["id"][need[:, 0], need[:, 1]]]
            C, mats, Y = np.array([v[1] for v in look], float), ["tex/rs1_detail_%s.png" % v[0] for v in look], None
        want = {}
        for n, mt in enumerate(mats):
            if mt:
                want.setdefault(mt, []).append(n)
        for mt, k in want.items():
            k = np.array(k)
            J, I = need[k, 0], need[k, 1]
            s4 = S[k][:, None]
            cj, ci = J[:, None] + s4 * [0, 1, 1, 0], I[:, None] + s4 * [0, 0, 1, 1]
            yy = np.broadcast_to(y0[k][:, None], cj.shape) if Y is None else np.where(np.abs(Y[cj, ci] - y0[k][:, None]) < .8, Y[cj, ci], y0[k][:, None])
            P = np.stack((X[cj, ci], yy + H[cj, ci] + .03, Z[cj, ci]), -1).reshape(-1, 3)
            if self.surf is not None:
                e = {q: np.repeat(v[k], 4, 0) for q, v in a.items()}
                o = np.c_[np.repeat(cx[k], 4), np.repeat(cz[k], 4)]
                UV = e["uv"] + np.einsum("nij,nj->ni", e["J"], P[:, [0, 2]] - o)
            else:
                UV = P[:, [0, 2]] * (.25, -.25)
            C4 = np.repeat(C[k], 4, 0)
            if self.surf is not None:
                cc = corner["col"].reshape(X.shape + (3,))[cj, ci].reshape(-1, 3)
                C4 = np.where(corner["hit"].reshape(X.shape)[cj, ci].reshape(-1, 1) & np.repeat(a["mat"][k] >= 0, 4)[:, None], cc, C4)
            C4 = C4 * (1 + .24 * (noise(P[:, 0], P[:, 2], seed + 21, 4.3) - .5))[:, None]
            q = np.arange(len(k)) * 4
            tri = np.concatenate((np.c_[q, q + 1, q + 2], np.c_[q, q + 2, q + 3]))
            key, inv = np.unique(np.round(np.c_[P, UV, C4], 2), axis=0, return_inverse=True)
            g.tris(mt, key[:, :3], inv.reshape(-1)[tri], key[:, 3:5], key[:, 5:])
        self.hump = m, d, H
        for n, (i, j, *_x) in enumerate(self.cells):                        # the land beyond starts from the new tops
            if m[j, i]:
                self.y[n] += H[j:j + 2, i:i + 2].mean() + .03

    def place(self, k, t, d):
        x0, x1, z0, z1 = self.rect
        o = np.ones_like(np.asarray(t, float) * d)
        if k == 0:
            return t * o, z0 - d * o
        if k == 1:
            return x1 + d * o, t * o
        if k == 2:
            return t * o, z1 + d * o
        return x0 - d * o, t * o

    def height(self, x, z, base, amp, k, seed):
        """base: the ground's own height carried on; the hills rise from it, and fall behind their crest"""
        x0, x1, z0, z1 = self.rect
        d = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(z0 - z, z - z1), 0))
        south = np.maximum(z0 - z, 0)
        r = np.clip((d - .7) / 5., 0, 1)
        r = r * r * (3 - 2 * r)
        n = .30 + 1.0 * noise(x, z, seed, 7.) + .35 * (noise(x, z, seed + 5, 2.6) - .5)
        h = base + amp * r * n * np.clip(1 - south / 3., 0, 1)
        h = h + np.clip(d / 2, 0, 1) * .16 * (noise(x, z, seed + 9, 1.9) - .5) * np.clip(amp, 0, 1)
        h = h - np.maximum(d - self.st.get("crest", 9.4), 0) ** 2 * .30 + .014 * (d < 2)
        return h - np.maximum(south - 1.2, 0) ** 2 * 1.6

    def _strip(self, g, k, t, cc, rows, seed):
        R, N = len(rows), len(t)
        X, Y, Z, UV, C = (np.zeros((R, N)) for _ in range(3)), None, None, np.zeros((R, N, 2)), np.zeros((R, N, 3))
        X, Y, Z = X
        flat = self.flat[cc[0]]
        for i, d in enumerate(rows):
            x, z = self.place(k, t, d if i else d - self.inset[cc])
            b = self.blur[min(i, len(self.blur) - 1)][cc] if d > 1 else self.y[cc]
            X[i], Z[i], Y[i] = x, z, self.height(x, z, b, self.amp[cc], k, seed)
        if any(self.over):
            a = self.surf.at(np.c_[X.ravel(), Z.ravel()])
            Y = np.where(a["hit"].reshape(R, N), np.maximum(Y, a["y"].reshape(R, N) + .05), Y)
        mat = self.mat[cc[0]]
        if mat is None:
            return
        if flat:
            dx, dz = X - self.ax[cc], Z - self.az[cc]
            J, uv0, c0 = self.J[cc], self.uv[cc], self.col[cc]
            UV = uv0 + np.stack((J[:, 0, 0] * dx + J[:, 0, 1] * dz, J[:, 1, 0] * dx + J[:, 1, 1] * dz), -1)
            if N > 1 and np.ptp(J.reshape(len(J), -1), axis=0).max() < 2e-3:       # one picture laid flat: the same everywhere, no drift
                q = len(cc) // 2
                UV = uv0[q] + np.stack((J[q, 0, 0] * (X - self.ax[cc[q]]) + J[q, 0, 1] * (Z - self.az[cc[q]]),
                                        J[q, 1, 0] * (X - self.ax[cc[q]]) + J[q, 1, 1] * (Z - self.az[cc[q]])), -1)
            C[:] = c0
        else:                                                               # one big picture over the whole map: mirrored at the edge
            x0, x1, z0, z1 = self.rect
            lim = 1.7 if k == 0 else 4.6

            def fold(d):
                d = np.abs(d) % (2 * lim)
                return np.minimum(d, 2 * lim - d) + .13
            ins = np.broadcast_to(self.inset[cc], X.shape)
            x0, x1 = x0 + ins * (k == 3), x1 - ins * (k == 1)
            z0, z1 = z0 + ins * (k == 0), z1 - ins * (k == 2)
            mx = np.where(X < x0, x0 + fold(x0 - X), np.where(X > x1, x1 - fold(X - x1), np.clip(X, x0 + .13, x1 - .13)))
            mz = np.where(Z < z0, z0 + fold(z0 - Z), np.where(Z > z1, z1 - fold(Z - z1), np.clip(Z, z0 + .13, z1 - .13)))
            a = self.surf.at(np.c_[mx.ravel(), mz.ravel()])
            ok = a["hit"] & np.array([self.surf.pics[i] == mat for i in a["mat"]])
            UV = np.where(ok[:, None], a["uv"], np.broadcast_to(self.uv[cc], (R, N, 2)).reshape(-1, 2)).reshape(R, N, 2)
            C = np.where(ok[:, None], a["col"], np.broadcast_to(self.col[cc], (R, N, 3)).reshape(-1, 3)).reshape(R, N, 3)
        d = np.asarray(rows)[:, None]
        C = C * (1 + (.22 * (noise(X, Z, seed + 21, 4.3) - .5) * np.clip(d / 2, 0, 1))[..., None])
        fade = self.st.get("fade")
        if fade:                                                            # (caves: into the dark)
            C = C * np.clip(1 - d / fade, .03, 1)[..., None] ** 1.3
        pos = np.stack((X, Y, Z), -1).reshape(-1, 3)
        i, j = np.meshgrid(np.arange(R - 1), np.arange(N - 1), indexing="ij")
        q = (i * N + j).ravel()
        tri = np.concatenate((np.c_[q, q + 1, q + N + 1], np.c_[q, q + N + 1, q + N]))
        a, b, c = pos[tri[0]]
        if np.cross(b - a, c - a)[1] < 0 or (abs(np.cross(b - a, c - a)[1]) < 1e-9):
            tri = tri[:, ::-1]
        g.tris(mat, pos, tri, UV.reshape(-1, 2), C.reshape(-1, 3))

    def _ledge(self, g, k, t, ia, ib, rows, seed):
        """the face of a ledge running outward between two cells of different height"""
        rows = np.asarray(rows)
        up = []
        for c in (ia, ib):
            x, z = self.place(k, np.full(len(rows), float(t)), np.r_[rows[0] - self.inset[c], rows[1:]])
            b = np.array([(self.blur[min(i, len(self.blur) - 1)][c] if d > 1 else self.y[c]) for i, d in enumerate(rows)])
            up.append(np.c_[x, self.height(x, z, b, self.amp[c], k, seed), z])
        A, B = up
        hi = ia if self.y[ia] > self.y[ib] else ib
        mat = self.st.get("face") or self.mat[hi]
        if mat is None:
            return
        n = len(rows)
        pos = np.concatenate((A, B))
        i = np.arange(n - 1)
        tri = np.concatenate((np.c_[i, i + 1, i + n + 1], np.c_[i, i + n + 1, i + n]))
        want = np.array((self.cx[ib] - self.cx[ia], 0, self.cz[ib] - self.cz[ia])) * (1 if self.y[ia] > self.y[ib] else -1)
        f = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
        if (f @ want).sum() < 0:
            tri = tri[:, ::-1]
        turn = (A[:, 1] - B[:, 1]) * (self.y[ia] - self.y[ib]) < -.02           # (further out the other side may be the higher one)
        if turn.any():
            tri = np.concatenate((tri, tri[(turn[:-1] | turn[1:])[np.r_[i, i]]][:, ::-1]))
        s = .25
        uv = np.c_[np.r_[rows, rows] * s, -pos[:, 1] * s]
        col = np.asarray(self.st.get("facecol", self.col[hi]), float) * .82
        C = np.tile(col, (2 * n, 1))
        if self.surf is not None and not self.st.get("face"):               # the map's own face runs on
            out = ((0, -1), (1, 0), (0, 1), (-1, 0))[k]
            w = self.surf.wall(A[0, 0], A[0, 2], *sorted((self.y[ia], self.y[ib])), out, want[[0, 2]] / max(np.linalg.norm(want), 1e-9))
            if w:
                mat, M, c, lo, hi = w
                o = (pos[:, [0, 2]] - A[0, [0, 2]]) @ np.array(out, float) % 3.6
                uv = np.c_[-np.minimum(o, 3.6 - o), np.clip(pos[:, 1], lo, hi), np.ones(2 * n)] @ M
                C = np.tile(c, (2 * n, 1))
        if self.st.get("fade"):
            C = C * np.clip(1 - np.r_[rows, rows] / self.st["fade"], .03, 1)[:, None] ** 1.3
        g.tris(mat, pos, tri, uv, C)

    def _sea(self, g, k, idx):
        """the water runs on to where the eye ends"""
        w = self.water[idx]
        far = (7., 26., 15., 26.)[k]
        i = 0
        x0, x1, z0, z1 = self.rect
        while i < len(idx):
            if not w[i]:
                i += 1
                continue
            j = i
            while j < len(idx) and w[j]:
                j += 1
            size, L0, L1 = (self.W, x0, x1) if k in (0, 2) else (self.D, z0, z1)
            s = np.array((i, j)) / 2. / size
            t = (L0 + s * (L1 - L0)) if k in (0, 1) else (L1 - s * (L1 - L0))
            if k in (0, 2):                                                 # corners
                if i == 0:
                    t[0] += -26. if k == 0 else 26.
                if j == len(idx):
                    t[1] += 26. if k == 0 else -26.
            c = idx[(i + j) // 2]
            y = np.median(self.wy[idx[i:j]])
            P = []
            for d in (0., far):
                x, z = self.place(k, t, d)
                P += [(x[0], y, z[0]), (x[1], y, z[1])]
            P = np.array(P)[[0, 1, 3, 2]]
            if self.sea is not None:
                q = self.wq
                J, u0, px, pz = q["J"][c], q["uv"][c], self.cx[c] - self.nx[c] * .4, self.cz[c] - self.nz[c] * .4
                p2 = self.sea.at([(px, pz)])
                if p2["hit"][0]:
                    J, u0 = p2["J"][0], p2["uv"][0]
                uv = u0 + (P[:, [0, 2]] - (px, pz)) @ J.T
                mat = self.sea.pics[0]
            else:
                uv, mat = P[:, [0, 2]] / 6. * (1, -1), "sea"
            tri = np.array(((0, 1, 2), (0, 2, 3)))
            if np.cross(P[1] - P[0], P[2] - P[0])[1] < 0:
                tri = tri[:, ::-1]
            g.tris(mat, P, tri, uv, (255, 255, 255) if mat != "sea" else (14, 36, 112))
            i = j

    # ---------------------------------------------------------------------------------------- what grows on it
    def grow(self, kinds, dense=1., reach=(2.6, 8.8), size=(.85, 1.25)):
        """trees and rocks beyond the west, north and east edges: [(model, weight, size), ...] -> placements"""
        if not kinds:
            return []
        r = rng(self.m, "grow")
        x0, x1, z0, z1 = self.rect
        out, seed = [], zlib.crc32(self.m.encode()) & 0xffff
        area = (x1 - x0 + 20) * 9 + (z1 - z0) * 18
        w = np.array([k[1] for k in kinds], float)
        for _ in range(int(area / 3.2 * dense)):
            x, z = r.uniform(x0 - 10, x1 + 10), r.uniform(z0 + .5, z1 + reach[1])
            dx, dz = max(x0 - x, x - x1, 0), max(z - z1, 0)
            d = np.hypot(dx, dz)
            if d < reach[0] or d > reach[1] + (2 if dz == 0 else 0) or noise(x, z, seed + 40, 6.) < .42:
                continue
            c = int(np.argmin((self.cx - np.clip(x, .2, self.W - .2)) ** 2 + (self.cz - np.clip(z, .2, self.D - .2)) ** 2))
            if self.amp[c] < .35 * self.st.get("hill", 1.6) or self.id[c] in self.st.get("off", {}).get(int(self.side[c]), ()):
                continue
            if any((x - p[1]) ** 2 + (z - p[3]) ** 2 < 2.1 ** 2 for p in out):
                continue
            i = np.searchsorted(OUT, d)
            i = min(i, len(OUT) - 1)
            base = self.blur[i][c] if d > 1 else self.y[c]
            y = float(self.height(np.array([x]), np.array([z]), np.array([base]), np.array([self.amp[c]]), 0, seed)[0])
            kd = kinds[int(r.choice(len(kinds), p=w / w.sum()))]
            out.append([kd[0], round(x, 2), round(y - .1, 2), round(z, 2), round(kd[2] * r.uniform(*size), 2), round(r.uniform(0, 6.28), 2)])
        if self.hump is not None:                                           # and on the hilltops inside the map
            m, far, H = self.hump
            own = [(p[1], p[3]) for p in self.kit.get("placements", [])]
            for _ in range(int(m.sum() / 4 / 6 * dense)):
                j, i = np.argwhere(m)[int(r.integers(m.sum()))]
                x, z = (i + r.random()) / 2, (j + r.random()) / 2
                if far[j, i] < 2.4 or self.cap[j, i] < 3.6 or any((x - p[1]) ** 2 + (z - p[3]) ** 2 < 2.3 ** 2 for p in out) or any((x - a) ** 2 + (z - b) ** 2 < 2.2 ** 2 for a, b in own):
                    continue
                y0 = self.surf.at([(x, z)])["y"][0] if self.surf is not None else -99
                y = (y0 if abs(y0 - self.b["top"][j, i] / 2) < 1.5 else self.b["top"][j, i] / 2) + H[j, i]
                kd = kinds[int(r.choice(len(kinds), p=w / w.sum()))]
                out.append([kd[0], round(x, 2), round(float(y) - .08, 2), round(z, 2), round(kd[2] * r.uniform(*size), 2), round(r.uniform(0, 6.28), 2)])
        return out
