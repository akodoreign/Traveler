"""Wall-to-floor contact audit for interior maps.

python -E wall_floor_audit.py [M123 ...] [--all] [--json out.json] [--detail] [--staged DIR ...]

For every interior map (Rokugan.MK_INTERIORS in RokuganCompassData.sk) with a native environment row, the terrain
mesh is read the way the game reads it (loose asset first, then the active pack; never the stage folders) and
checked for three kinds of break between walls and floors:

  A wall is a near-vertical face (|normal.y| < 0.25) that continues >= 1 m above its foot in its own plane;
  shorter boxes (benches, chests, steps, trim) are not walls.

  float  A wall face whose bottom edge is not continued below by another wall face in its plane
         (or a face up to 15 cm behind it) and whose floor in front (3 cm out) lies lower than the edge by more than
         TOL_Y (2 cm). The gap is the uncovered height between the edge and that floor: a slit of light/void under
         the wall. A closed (capped) bottom higher than 15 cm, or an open one higher than 1 m, is an intended raised
         piece (lintel, beam, upper storey) and not counted.
  short  The wall bottom touches floor height, but the floor top in front of it only starts more than TOL_XZ
         (1.5 cm) away from the face: a slit between floor edge and wall, seen from above.
  footing  (listed, not counted) a post hovering over a floor that runs on under it, resting on an inset
         footing stone: a deliberate post-on-stone detail.
  slit   A vertical side edge, at least 1 m tall and starting at the floor, of a wall face with no coplanar
         continuation, another wall face in the same plane
         within 15 cm sideways, and nothing within 40 cm behind the gap: a see-through seam between wall pieces.

Wall faces whose front has no floor within 3 m below (outer faces of a room shell facing the void) are skipped.
Bottom edges are sampled every 5 cm, 2 cm in from the ends. A finding is reported per edge with its length (m) and
its largest gap (m). Maps are ranked by length x gap, summed.
"""
from collections import defaultdict
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scorpion-rework"))
import env_io  # noqa: E402

env_io.DT.setdefault(5, ("u1", 1))     # colour stream (normalised ubytes) in route-style grounds
env_io.DT.setdefault(2, ("i1", 1))

REPO = HERE.parents[3]
PROJ = REPO / "_tools/rpgcobo-tool/project"
TOL_Y = .02          # vertical gap tolerance (m)
TOL_XZ = .015        # horizontal floor-edge tolerance (m)
STEP = .05           # sample spacing along edges
WALL_NY = .25        # |n.y| below this: a wall face
TOP_NY = .6          # n.y above this: a floor/top
CELL = 1.0           # spatial hash cell (m)
MIN_WALL_H = .3      # triangles shorter than this are not wall pieces
WALL_RISE = 1.0      # a wall continues at least this high above its foot in its own plane (else: furniture, trim)
CAPPED_MAX = .15     # a closed (capped) box hovering higher than this is a raised piece (shelf, beam, lintel)
OPEN_MAX = 1.0       # an open-bottomed face hovering higher than this is an upper shell piece, not a wall foot


def interiors():
    sk = (PROJ / "plugin/rokugan/RokuganCompassData.sk").read_text(encoding="utf-8")
    blk = sk[sk.index("MK_INTERIORS"):]
    return re.findall(r"(M\d+) = true", blk[:blk.index("}")])


STAGED = []          # --staged DIR: read candidate builds from these folders before the installed assets


def _read(rel):
    for d in STAGED:
        p = Path(d) / Path(rel).name
        if p.is_file():
            return p.read_bytes()
    return env_io.read(env_io.ENV + rel, stage_first=False)


def load(name):
    """-> (V Nx3, F Kx3) of the installed model (or a --staged candidate)."""
    model_file, _mats = env_io.parse_pm(_read(name + ".pm").decode("utf-8", "replace"))
    ch, groups = env_io.parse_smdl(_read(model_file))
    V = ch[0].astype(np.float64)
    F = np.concatenate([g.reshape(-1, 3) for g in groups]) if groups else np.zeros((0, 3), int)
    return V, F


class Mesh:
    def __init__(self, V, F):
        self.V, self.F = V, F
        T = V[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        area = np.linalg.norm(n, axis=1)
        ok = area > 1e-8
        self.T, self.N = T[ok], n[ok] / area[ok, None]
        self.top = self.N[:, 1] > TOP_NY
        self.under = self.N[:, 1] < -TOP_NY
        self.unders = None
        self.wall = np.abs(self.N[:, 1]) < WALL_NY
        self.tops = self._hash(np.nonzero(self.top)[0])
        self.walls = self._hash(np.nonzero(self.wall)[0])
        self.anyt = self._hash(np.arange(len(self.T)))

    def _hash(self, idx):
        h = defaultdict(list)
        for i in idx:
            t = self.T[i]
            x0, z0 = np.floor(t[:, [0, 2]].min(0) / CELL).astype(int)
            x1, z1 = np.floor(t[:, [0, 2]].max(0) / CELL).astype(int)
            for cx in range(x0, x1 + 1):
                for cz in range(z0, z1 + 1):
                    h[(cx, cz)].append(i)
        return {k: np.asarray(v) for k, v in h.items()}

    def _cand(self, h, x, z):
        return h.get((int(np.floor(x / CELL)), int(np.floor(z / CELL))), np.zeros(0, int))

    def floor_at(self, x, z, below, margin=.05):
        """Highest top surface at (x,z) not above below+margin; None if none within 3 m."""
        idx = self._cand(self.tops, x, z)
        if not len(idx):
            return None
        T = self.T[idx]
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        v0, v1 = (b - a)[:, [0, 2]], (c - a)[:, [0, 2]]
        p = np.array([x, z]) - a[:, [0, 2]]
        den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
        den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        u = (p[:, 0] * v1[:, 1] - p[:, 1] * v1[:, 0]) / den
        v = (v0[:, 0] * p[:, 1] - v0[:, 1] * p[:, 0]) / den
        inside = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1 + 1e-4)
        y = a[:, 1] + u * (b - a)[:, 1] + v * (c - a)[:, 1]
        y = y[inside & (y <= below + margin) & (y >= below - 3.0)]
        return float(y.max()) if len(y) else None

    def capped(self, p, nh):
        """Is there an underside (downward face) at the wall's foot, just behind the face: a closed box bottom."""
        if self.unders is None:
            self.unders = self._hash(np.nonzero(self.under)[0])
        q = p - nh * .02
        idx = self._cand(self.unders, q[0], q[2])
        if not len(idx):
            return False
        T = self.T[idx]
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        v0, v1 = (b - a)[:, [0, 2]], (c - a)[:, [0, 2]]
        r = np.array([q[0], q[2]]) - a[:, [0, 2]]
        den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
        den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        u = (r[:, 0] * v1[:, 1] - r[:, 1] * v1[:, 0]) / den
        v = (v0[:, 0] * r[:, 1] - v0[:, 1] * r[:, 0]) / den
        y = a[:, 1] + u * (b - a)[:, 1] + v * (c - a)[:, 1]
        return bool(np.any((u >= -1e-3) & (v >= -1e-3) & (u + v <= 1 + 1e-3) & (np.abs(y - p[1]) < .015)))

    def covered(self, p, n, back=.15, front=.02, idx=None, tol=.003):
        """Is point p (on a wall plane with horizontal normal n) covered by a wall face in that plane or <=back behind."""
        if idx is None:
            idx = self._cand(self.walls, p[0], p[2])
        if not len(idx):
            return False
        N = self.N[idx]
        idx = idx[N @ n > .9]
        if not len(idx):
            return False
        T = self.T[idx]
        d = ((p - T[:, 0]) * self.N[idx]).sum(1)          # + in front of that face
        keep = (d <= front) & (d >= -back)
        T, Nn, d = T[keep], self.N[idx][keep], d[keep]
        if not len(T):
            return False
        q = p[None] - d[:, None] * Nn                      # project onto each plane
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        v0, v1, v2 = b - a, c - a, q - a
        d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1)
        d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01
        den = np.where(np.abs(den) < 1e-14, 1e-14, den)
        v = (d11 * d20 - d01 * d21) / den
        w = (d00 * d21 - d01 * d20) / den
        e = tol / np.sqrt(np.maximum(np.minimum(d00, d11), 1e-8))
        return bool(np.any((v >= -e) & (w >= -e) & (v + w <= 1 + e)))

    def hit_behind(self, p, n, depth=.4):
        """Any triangle crossed by the segment p -> p - n*depth (looking through a slit)."""
        best = False
        for s in np.linspace(0, depth, 5):
            q = p - n * s
            idx = self._cand(self.anyt, q[0], q[2])
            if len(idx):
                best = True
                break
        if not best:
            return False
        idx = np.unique(np.concatenate([self._cand(self.anyt, (p - n * s)[0], (p - n * s)[2])
                                        for s in np.linspace(0, depth, 5)]))
        T, N = self.T[idx], self.N[idx]
        o, dvec = p + n * .005, -n
        den = N @ dvec
        ok = np.abs(den) > 1e-6
        t = ((T[:, 0] - o) * N).sum(1) / np.where(ok, den, 1)
        ok &= (t > 0) & (t < depth)
        if not ok.any():
            return False
        T, t = T[ok], t[ok]
        q = o[None] + t[:, None] * dvec
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        v0, v1, v2 = b - a, c - a, q - a
        d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1)
        d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01
        den = np.where(np.abs(den) < 1e-14, 1e-14, den)
        v = (d11 * d20 - d01 * d21) / den
        w = (d00 * d21 - d01 * d20) / den
        return bool(np.any((v >= -1e-3) & (w >= -1e-3) & (v + w <= 1 + 1e-3)))


def audit_mesh(V, F):
    m = Mesh(V, F)
    finds = []
    for i in np.nonzero(m.wall)[0]:
        t, nn = m.T[i], m.N[i]
        nh = np.array([nn[0], 0., nn[2]])
        nh /= max(np.linalg.norm(nh), 1e-9)
        ymin = t[:, 1].min()
        tall = np.ptp(t[:, 1]) >= MIN_WALL_H
        for k in range(3):
            a, b = t[k], t[(k + 1) % 3]
            L = np.linalg.norm(b - a)
            if L < .04:
                continue
            horiz = abs(a[1] - b[1]) < .01
            vert = np.hypot(*(b - a)[[0, 2]]) < .01
            if horiz and tall and abs(a[1] - ymin) < .01:
                # bottom edge
                ts = np.arange(.02, L - .02 + 1e-9, STEP) / L
                run = []
                for s in ts:
                    p = a + (b - a) * s
                    if m.covered(p - np.array([0, .03, 0]), nh):
                        continue
                    if not m.covered(p + np.array([0, WALL_RISE, 0]), nh, back=.02):
                        continue                                 # not a wall: bench, shelf, step, trim
                    best = None
                    for off in (.005, .015, .03, .06, .1, .2):
                        q = p + nh * off
                        fy = m.floor_at(q[0], q[2], p[1])
                        if fy is not None and fy >= p[1] - TOL_Y:
                            best = ("short", off) if off > TOL_XZ else ("ok", 0)
                            break
                    if best is None:
                        q = p + nh * .03
                        fy = m.floor_at(q[0], q[2], p[1])
                        if fy is None:
                            continue                             # faces the void
                        # uncovered height between edge and floor
                        y, gap = p[1] - .03, .03
                        while y > fy + .01 and not m.covered(np.array([p[0], y, p[2]]), nh):
                            y -= .02
                            gap += .02
                        gap = float(min(gap, p[1] - fy))
                        limit = CAPPED_MAX if m.capped(p, nh) else OPEN_MAX
                        if TOL_Y < gap <= limit:
                            best = ("float", gap)
                            under = m.floor_at(*(p - nh * .005)[[0, 2]], p[1])
                            rests = any((lambda f: f is not None and f >= p[1] - TOL_Y)(
                                m.floor_at(*(p - nh * d)[[0, 2]], p[1])) for d in (.03, .06, .1, .15))
                            if rests and under is not None and abs(under - fy) < TOL_Y:
                                # floor runs on under the piece, which stands on an inset footing stone
                                best = ("footing", gap)
                    if best and best[0] != "ok":
                        run.append((best, p))
                if run:
                    kinds = defaultdict(list)
                    for (kd, g), p in run:
                        kinds[kd].append((g, p))
                    for kd, lst in kinds.items():
                        g = max(x[0] for x in lst)
                        finds.append(dict(kind=kd, gap=round(g, 3), length=round(len(lst) * STEP, 2),
                                          at=[round(float(v), 2) for v in lst[0][1]], normal=[round(float(nh[0]), 2),
                                                                                              round(float(nh[2]), 2)]))
            elif vert:
                # side edge: outward direction in plane
                c = t[(k + 2) % 3]
                along = np.cross(nh, [0, 1, 0])
                if (c - a) @ along > 0:
                    along = -along
                lo, hi = min(a[1], b[1]), max(a[1], b[1])
                fq = np.array([a[0], lo, a[2]]) + nh * .03
                fy = m.floor_at(fq[0], fq[2], lo)
                if hi - lo < WALL_RISE or fy is None or lo - fy > .05:
                    continue                  # a light leak runs from the floor up; window lattices and trim do not
                widths = []
                for y in np.arange(lo + .05, hi - .05 + 1e-9, .1):
                    p = np.array([a[0], y, a[2]])
                    if m.covered(p + along * .01, nh, back=.02):
                        continue
                    w = None
                    for off in (.03, .06, .1, .15):
                        if m.covered(p + along * off, nh, back=.02, front=.02):
                            w = off
                            break
                    if w is None:
                        continue
                    if m.hit_behind(p + along * (w / 2), nh):
                        continue
                    widths.append(w)
                if widths:
                    finds.append(dict(kind="slit", gap=round(max(widths), 3), length=round(len(widths) * .1, 2),
                                      at=[round(float(a[0]), 2), round(float(lo), 2), round(float(a[2]), 2)],
                                      normal=[round(float(nh[0]), 2), round(float(nh[2]), 2)]))
    return finds, len(m.T)


def merge(finds):
    """Edges split into many triangles: merge findings of the same kind on the same line."""
    out = defaultdict(lambda: dict(length=0., gap=0.))
    for f in finds:
        key = (f["kind"], tuple(f["normal"]), round(f["at"][1], 1),
               round(f["at"][0] * f["normal"][0] + f["at"][2] * f["normal"][1], 1))
        o = out[key]
        o["kind"], o["normal"] = f["kind"], f["normal"]
        o["length"] = round(o["length"] + f["length"], 2)
        if f["gap"] > o["gap"]:
            o["gap"], o["at"] = f["gap"], f["at"]
    return sorted(out.values(), key=lambda f: -f["gap"] * f["length"])


def audit(mid, idx):
    row = idx.get(mid)
    if not isinstance(row, dict) or not row.get("terrain"):
        return None
    V, F = load(row["terrain"])
    parts = [row["terrain"]]
    for pl in row.get("placements", []):
        # map-specific shells (route_buildings towns/keep rooms, clan castle floors) belong to the room
        if isinstance(pl, list) and str(pl[0]).startswith(mid.lower() + "_"):
            v, f = load(pl[0])
            x, y, z, sc, rot = (list(pl[1:6]) + [1., 0.])[:5]
            c, s_ = np.cos(rot), np.sin(rot)
            v = v * sc
            v = np.stack([v[:, 0] * c + v[:, 2] * s_, v[:, 1], -v[:, 0] * s_ + v[:, 2] * c], 1) + [x, y, z]
            F = np.concatenate([F, f + len(V)])
            V = np.concatenate([V, v])
            parts.append(pl[0])
    finds, ntri = audit_mesh(V, F)
    finds = merge(finds)
    score = sum(f["gap"] * f["length"] for f in finds if f["kind"] != "footing")
    return dict(mid=mid, terrain=row["terrain"], parts=parts, tris=ntri, score=round(score, 4),
                maxgap=max((f["gap"] for f in finds if f["kind"] != "footing"), default=0),
                length={k: round(sum(f["length"] for f in finds if f["kind"] == k), 2) for k in ("float", "short", "slit", "footing")},
                finds=finds)


def main():
    args = sys.argv[1:]
    idx = json.loads((PROJ / "resource/native_environment/index.json").read_bytes())
    mids = [a for a in args if re.fullmatch(r"M\d+", a)]
    while "--staged" in args:
        i = args.index("--staged")
        STAGED.append(args[i + 1])
        del args[i:i + 2]
    if "--all" in args or not mids:
        mids = [m for m in interiors() if m in idx]
    res = []
    for mid in mids:
        try:
            r = audit(mid, idx)
        except Exception as e:                                  # noqa: BLE001
            print(mid, "ERROR", e, flush=True)
            continue
        if r is None:
            continue
        res.append(r)
        print(f"{mid} {r['terrain']:40s} tris={r['tris']:6d} score={r['score']:.3f} max={r['maxgap']:.3f} "
              f"float={r['length']['float']} short={r['length']['short']} slit={r['length']['slit']} "
              f"footing={r['length']['footing']}", flush=True)
        if "--detail" in args:
            for f in r["finds"][:12]:
                print("    ", f)
    res.sort(key=lambda r: -r["score"])
    if "--json" in args:
        Path(args[args.index("--json") + 1]).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
