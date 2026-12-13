"""Placement audit: find native-environment props that are misplaced against each map's world (user 2026-12-12:
"go through looking for misplaced objects and arrange them").

Native props have no collision (the .bw world does), so a prop standing in a corridor, on a portal or through an NPC
is a visual lie the player walks through. For every map row in resource/native_environment/index.json this rebuilds the
world in memory (tools/gen_maps.py make(mid): heights, blocks, fills; events from data/map.json), reads each placement's
model bounds (scorpion-rework/env_io.py, live files only) and reports:

  floating     base more than FLOAT_TOL above every surface under its low footprint (terrain mesh, large set-piece
               meshes, collision tops, the boxes of other props it could stand on). Hanging pieces are exempt.
  sunk         the visual/collision ground at its centre is more than max(SINK_ABS, SINK_REL * height) above its base
               (rock, roots and walk-through cover are exempt).
  in_wall      it stands inside solid collision (a fill/building/cliff column) that rises above its own top.
  in_building  its centre is inside a generated building footprint, at the building's floor level.
  roof_tree    a tree's trunk inside, or more than ROOF_TREE_FRAC of its canopy over, a building footprint.
  water        a land prop (tree, lamp, furniture, stall) centred on water / tar with nothing under it.
  void         centred on an empty (block 0) cell or outside the map grid.
  door         a solid prop in the approach box of a registered door (index row "doors").
  event        a solid prop's low footprint covers a portal, NPC, clerk or chest cell.
  path         as a solid body it would cut a route between the map's portals / landings / NPCs / chests, or lengthen
               it by PATH_DETOUR cells or more.
  duplicate    the same model within DUP_DIST of another copy at the same height.
  overlap      two solid props whose low footprints overlap by OVERLAP_FRAC of the smaller one at the same height.

python -E placement_audit.py [MID ...] [--out report.json] [--plan plan.json] [--skip M206-M280,M635]
  (default: every map row with placements). --plan also proposes fixes for placement_fix.py: duplicates and strays
  off the drawn map are removed, floating / sunk props are re-seated on the ground under them, and anything in a
  wall, a doorway, on an event or across a route takes the smallest nudge (0.25 m rings out to 2 m) to a level,
  dry spot on the same tier that is clear of walls, events, door approaches, other props and the routes. Props
  with no clean spot are listed in <plan>.left.json.
Writes route-style/receipts/placement-audit.json (or --out) and prints per-map counts.
"""
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import struct
import sys

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, shortest_path
from scipy.spatial import ConvexHull, QhullError

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
PROJ = REPO / "_tools/rpgcobo-tool/project"
INDEX = PROJ / "resource/native_environment/index.json"
MAPJSON = PROJ / "data/map.json"
sys.path[:0] = [str(REPO / "tools"), str(HERE.parent / "scorpion-rework")]
import gen_maps as gm      # noqa: E402
import env_io              # noqa: E402

env_io.DT.setdefault(2, ("i1", 1))          # (vertex colour streams: route-style grounds carry normalised ubytes)
env_io.DT.setdefault(5, ("u1", 1))
env_io.DT.setdefault(6, (">i4", 4))

ENV = "resource/native_environment/"
CELL = .5                  # one world block, metres
HF = .25                   # heightfield sample, metres
LOWBAND = 1.0              # the body a walker would bump: model vertices up to this height above its base
SOLID_H = .45              # shorter props are stepped over / walked through
FLOAT_TOL = .22
SINK_ABS, SINK_REL = .35, .35
ROOF_TREE_FRAC = .40
DUP_DIST = .30
DISPLAY = ("altar", "table", "shelf", "counter", "grave", "stand", "rack", "desk", "tray", "shrine", "hokora", "stall")
OVERLAP_FRAC = .55
PATH_DETOUR = 6            # cells (3 m)
STEP = 2                   # walkcheck: neighbours connect when floors differ by at most 2 blocks (the X jump)
SETPIECE_SPAN = 9.0        # a placement wider than this is a set-piece: a surface, not a prop

TOKENS_HANGING = {"mon", "crest", "kamon", "plaque", "tablet_hang"}


def has(name, words):
    return any(w in name for w in words)


HANGING = ("banner", "ensign", "pennon", "hanging", "porchtail", "porch_cloth", "cloth", "sign", "curtain", "noren",
           "flag", "flap", "awning", "eave", "streak", "perch", "rope", "net", "bell", "chime", "lid", "_leaf",
           "standard", "ribbon", "garland", "shimenawa", "festoon", "wind_", "bird", "crow", "gull", "smoke", "steam",
           "mist", "glow", "ray", "spark", "ember", "fog", "cloud", "crystal_curtain", "icicle", "vine", "moss_hang",
           "screen_story", "drape", "paper_fish", "koinobori", "windsock", "kite", "lamp_hang", "chain", "beam", "rafter", "roof", "fitting", "ridge")
WALKTHROUGH = ("grass", "bracken", "seedling", "shoot", "sprout", "flower", "reed", "iris", "poppy", "herb", "lil",
               "moss", "pebble", "petal", "_mat", "tatami", "leaf", "leaves", "litter", "puddle", "decal", "rug",
               "clover", "fern", "weed", "kelp", "algae", "scatter", "spatter", "foam", "ripple", "shadow", "ground",
               "terrain", "camellia", "tuft", "fish", "koi", "lotus", "water", "stream", "ford", "drift", "snowbank",
               "rice", "paddy", "poison", "film")
ROCKISH = ("rock", "boulder", "crag", "slab", "buttress", "talus", "spire", "organ", "shelf", "outcrop", "calcite",
           "crystal", "shale", "seam", "fold", "cave_", "ridge", "shard", "scored", "scree", "cliff", "stones",
           "basalt", "crust", "lava", "obsidian", "ore", "cairn", "ledge", "column", "stalag", "vault", "egg",
           "garden_stone", "stone_", "tamori", "fill", "drain", "bank", "formation", "root", "stump", "bones")
TREE = ("matsu", "cedar", "pine", "maple", "birch", "willow", "cherry", "juniper", "zelkova", "mulberry", "bamboo",
        "tree", "sakura", "plum", "oak", "ginkgo", "cypress", "yew", "ash_tree", "elm")
WATER_OK = ("reed", "lotus", "lil", "boat", "barge", "skiff", "sampan", "dock", "pier", "pile", "post", "bridge",
            "raft", "buoy", "ford", "stepping", "koi", "fish", "water", "net", "crab", "weed", "kelp", "wreck",
            "mooring", "sluice", "float", "tide", "pool", "spring", "lava", "magma", "ice", "rice", "paddy", "seedling",
            "shoot", "sprout", "willow", "trap", "basket", "pond", "river", "stream", "canal", "harbour", "harbor",
            "jetty", "quay", "reed_bank", "wharf", "lantern_float", "toro", "slab", "stone", "rock", "boulder", "crag", "talus",
            "spire", "shard", "crust", "shelf", "bank", "scored", "cliff", "buttress", "fold", "cave_", "egg",
            "calcite", "crystal", "fill", "root", "tamori", "cairn", "cannon", "deck", "hull", "junk", "ship")
DOOR_PARTS = ("jamb", "hatch", "cellar", "trapdoor", "ladder", "stair", "door", "stoop", "jamb", "portal", "frame", "lintel", "threshold", "step", "gate", "torii")
BIG_STATIC = ("camp_", "canopy", "awning", "hall", "house", "keep", "wall", "tower", "castle_rs1", "rs1_", "_b_", "hut", "cottage", "pagoda",
              "pavilion", "shrine", "temple", "gate", "torii", "bridge", "dock", "pier", "deck", "fence", "rail",
              "screen", "shoji", "shelter", "tent", "stall", "storehouse", "kura", "mill", "dovecote", "pigeon_house")
BARRICADE = ("crate", "barrel", "cask", "sack", "bale", "chest", "box", "keg")

_LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    _LOG.append(s)
    print(s, flush=True)


# ---------------------------------------------------------------- models
@lru_cache(None)
def geom(name):
    """-> (positions Nx3, triangles Kx3) of a live native model (loose, else the active pack; never the stage)."""
    model_file, _ = env_io.parse_pm(env_io.read(ENV + name + ".pm", stage_first=False).decode("utf-8", "replace"))
    ch, groups = env_io.parse_smdl(env_io.read(ENV + model_file, stage_first=False))
    pos = ch[0].astype(np.float64)
    tri = np.concatenate([g.reshape(-1, 3) for g in groups]) if groups else np.zeros((0, 3), np.int64)
    return pos, tri


@lru_cache(None)
def info(name):
    try:
        pos, _ = geom(name)
    except (FileNotFoundError, KeyError, AssertionError, struct.error, ValueError, AttributeError):
        return None
    if not len(pos):
        return None
    lo, hi = pos.min(0), pos.max(0)
    rng = np.random.default_rng(7)
    sub = pos if len(pos) <= 6000 else pos[rng.choice(len(pos), 6000, replace=False)]
    return {"lo": lo, "hi": hi, "pts": sub}



def rot(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def hull2(pts):
    """xz points -> convex hull polygon (Mx2) or None."""
    if len(pts) < 3:
        return None
    try:
        h = ConvexHull(pts)
        return pts[h.vertices]
    except QhullError:
        lo, hi = pts.min(0), pts.max(0)
        if (hi - lo).max() < 1e-3:
            return None
        return np.array([[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]])


def contains(poly, pts):
    """Points (Nx2) inside a convex polygon (any winding)."""
    pts = np.asarray(pts, float).reshape(-1, 2)
    a, b = poly, np.roll(poly, -1, 0)
    cr = (b[:, 0] - a[:, 0])[None] * (pts[:, 1:2] - a[:, 1][None]) - (b[:, 1] - a[:, 1])[None] * (pts[:, 0:1] - a[:, 0][None])
    return (cr >= -1e-9).all(1) | (cr <= 1e-9).all(1)


def poly_area(p):
    if p is None:
        return 0.0
    x, y = p[:, 0], p[:, 1]
    return .5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))


class Prop:
    def __init__(self, i, row, kind="placement"):
        self.i, self.row, self.kind = i, row, kind
        self.name = row[0]
        self.x, self.y, self.z = float(row[1]), float(row[2]), float(row[3])
        self.s = float(row[4]) if len(row) > 4 else 1.0
        self.yaw = float(row[5]) if len(row) > 5 else 0.0
        inf = info(self.name)
        self.ok = inf is not None
        if not self.ok:
            return
        R = rot(self.yaw)
        w = inf["pts"] * self.s @ R.T + [self.x, self.y, self.z]
        self.base = self.y + inf["lo"][1] * self.s
        self.top = self.y + inf["hi"][1] * self.s
        self.h = self.top - self.base
        self.alo, self.ahi = w.min(0), w.max(0)
        self.span = max(self.ahi[0] - self.alo[0], self.ahi[2] - self.alo[2])
        band = w[w[:, 1] <= self.base + LOWBAND]
        self.low = hull2(band[:, [0, 2]]) if len(band) >= 3 else None
        self.full = hull2(w[:, [0, 2]])
        n = self.name.lower()
        self.hanging = has(n, HANGING) or bool(TOKENS_HANGING & set(n.split("_")))
        self.walk = has(n, WALKTHROUGH) and not has(n, ("lantern", "andon", "stall", "table", "crate", "barrel"))
        self.rock = has(n, ROCKISH) and not has(n, ("lantern", "andon", "lamp"))
        self.tree = has(n, TREE) and not self.rock
        self.big = has(n, BIG_STATIC) or self.span > 4.5
        # a span past SETPIECE_SPAN, or a mesh baked in map coordinates and placed at the origin
        self.setpiece = self.span > SETPIECE_SPAN or (abs(self.x) < .01 and abs(self.z) < .01 and abs(self.y) < .01)
        self.doorpart = has(n, DOOR_PARTS)
        self.radius = .5 * float(np.linalg.norm(self.low.max(0) - self.low.min(0))) if self.low is not None else .1
        self.solid = (self.h >= SOLID_H and not self.walk and not self.hanging and not self.setpiece
                      and self.low is not None)

    def entry(self):
        return {"i": self.i, "row": self.row}


# ---------------------------------------------------------------- surfaces
class Surfaces:
    """Every walkable / standable surface: per HF cell, the heights of terrain / set-piece faces and collision tops."""
    M = 24.0                   # metres of margin around the map: backdrop scenery stands out there

    def __init__(self, W, D):
        self.nx, self.nz = int(math.ceil((W + 2 * self.M) / HF)) + 1, int(math.ceil((D + 2 * self.M) / HF)) + 1
        self.keys, self.ys = [], []

    def add_mesh(self, pos, tri, rng):
        if not len(tri):
            return
        a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
        n = np.cross(b - a, c - a)
        ar = .5 * np.linalg.norm(n, axis=1)
        keep = (ar > 1e-6) & (np.abs(n[:, 1]) > .35 * 2 * np.maximum(ar, 1e-9))
        a, b, c, ar = a[keep], b[keep], c[keep], ar[keep]
        k = np.clip(np.ceil(ar / (HF * HF * .35)).astype(np.int64), 1, 600)
        rep = np.repeat(np.arange(len(a)), k)
        u, v = rng.random(len(rep)), rng.random(len(rep))
        f = u + v > 1
        u[f], v[f] = 1 - u[f], 1 - v[f]
        p = a[rep] + u[:, None] * (b[rep] - a[rep]) + v[:, None] * (c[rep] - a[rep])
        p = np.concatenate([p, a, b, c])
        self.add_points(p)

    def add_points(self, p):
        gx = np.floor((p[:, 0] + self.M) / HF).astype(np.int64)
        gz = np.floor((p[:, 2] + self.M) / HF).astype(np.int64)
        ok = (gx >= 0) & (gx < self.nx) & (gz >= 0) & (gz < self.nz)
        self.keys.append(gz[ok] * self.nx + gx[ok])
        self.ys.append(p[ok, 1])

    def finish(self):
        k = np.concatenate(self.keys) if self.keys else np.zeros(0, np.int64)
        y = np.concatenate(self.ys) if self.ys else np.zeros(0)
        o = np.lexsort((y, k))
        self.k, self.y = k[o], y[o]

    def at(self, x, z):
        gx, gz = int(math.floor((x + self.M) / HF)), int(math.floor((z + self.M) / HF))
        if not (0 <= gx < self.nx and 0 <= gz < self.nz):
            return self.y[:0]
        key = gz * self.nx + gx
        a, b = np.searchsorted(self.k, key), np.searchsorted(self.k, key, "right")
        return self.y[a:b]


# ---------------------------------------------------------------- the world
def collision(m):
    """walkcheck.floors, also returning the solid column grid (blocks)."""
    d, w = m.d, m.w
    H = 64
    solid = np.zeros((d, w, H), bool)
    yy = np.arange(H)[None, None, :]
    solid |= yy <= np.maximum(m.hgt.astype(int), -1)[:, :, None]
    water = (m.blk & 31) == 8
    for o in m.objs:
        if o["t"] == "fill":
            x0, z0, y0 = o["x"], o["z"], o["y"]
            xs, zs = slice(max(0, x0), max(0, min(w, x0 + o["w"]))), slice(max(0, z0), max(0, min(d, z0 + o["d"])))
            ys = slice(max(0, y0), max(0, min(H, y0 + o["h"])))
            solid[zs, xs, ys] = (o["blk"] != gm.VOID)
            if (o["blk"] & 31) == 8:
                water[zs, xs] = True
        elif o["t"] == "blk" and (o["blk"] & 31) != 11 and 0 <= o["z"] < d and 0 <= o["x"] < w:
            if 0 <= o["y"] < H:
                solid[o["z"], o["x"], o["y"]] = True
    # floor: highest solid with 3 free above
    free3 = np.ones_like(solid)
    for k in range(1, 4):
        sh = np.zeros_like(solid)
        sh[:, :, :-k] = solid[:, :, k:]
        free3 &= ~sh
    cand = solid & free3
    cand[:, :, H - 4:] = False
    any_ = cand.any(2)
    top = H - 1 - np.argmax(cand[:, :, ::-1], axis=2)
    fl = np.where(any_, top + 1, -1).astype(np.int32)
    blocked = water | (m.blk == 0)
    for x, z in m.walls:
        if 0 <= z < d and 0 <= x < w:
            blocked[z, x] = True
    for o in m.objs:
        if o["t"] == "fb":
            x, z = o["x"], o["z"]
            if o["fbtype"] == 2 and o["fbparam"] == 7:
                cells = [(x + i, z + j) for i in (-2, -1, 0, 1) for j in (-1, 0, 1)]
            elif o["fbtype"] == 4 and o["fbparam"] in (5, 7, 8, 9, 10, 11):
                cells = [(x, z), (x + 1, z)]
            else:
                cells = [(x, z)]
            for cx, cz in cells:
                if 0 <= cz < d and 0 <= cx < w:
                    blocked[cz, cx] = True
        if o["t"] == "asset" and 0 <= o["z"] < d and 0 <= o["x"] < w:
            blocked[o["z"], o["x"]] = True
    return solid, fl, blocked, water


def building_boxes(m):
    """Generated building footprints (metres): gen_maps MapSpec.buildings (padded here) and roofed fill groups."""
    import voxel_to_parts as v2p
    try:
        cl = v2p.building_clusters(m)
    except Exception:          # noqa: BLE001  (an odd map: no buildings rather than no audit)
        return []
    return [(c[0] * CELL, c[1] * CELL, c[2] * CELL, c[3] * CELL, (c[4]) * CELL) for c in cl]


def events_of(mid, catalog):
    out = []
    for key, e in (catalog.get(mid, {}).get("event") or {}).items():
        if "pos" not in e:
            continue
        role, mdl, name = e.get("role"), e.get("mdlid") or "", e.get("name", "")
        pages = e.get("page") or []
        memo = pages[0].get("memo") if pages else None
        if role == "portal" or name.startswith("*portal") or memo == "landing":
            kind = "portal"
        elif role in ("villager", "clerk", "hotel"):
            kind = "npc"
        elif role == "itemchest":
            kind = "chest"
        elif role == "custom" and mdl and not mdl.startswith("CE"):
            kind = "barricade" if e.get("memo") == "barricade" else "figure"
        else:
            continue
        if "G293" in str(e.get("reqs0")):          # hirelings parked until hired
            continue
        p = e["pos"]
        out.append({"id": key.strip("#"), "kind": kind, "name": name, "bx": int(round(p[0])), "bz": int(round(p[2])),
                    "y": p[1] * CELL,
                    "x": p[0] * CELL + .25, "z": p[2] * CELL + .25})
    return out


def cells_in(poly, w, d, grow=0.0):
    """Block cells whose centre is inside the polygon (metres), optionally grown by `grow` metres."""
    if poly is None:
        return np.zeros((0, 2), np.int64)
    if grow:
        c = poly.mean(0)
        v = poly - c
        n = np.linalg.norm(v, axis=1, keepdims=True)
        poly = c + v * (1 + grow / np.maximum(n, 1e-6))
    lo, hi = poly.min(0), poly.max(0)
    x0, x1 = max(0, int(lo[0] / CELL)), min(w - 1, int(hi[0] / CELL))
    z0, z1 = max(0, int(lo[1] / CELL)), min(d - 1, int(hi[1] / CELL))
    if x1 < x0 or z1 < z0:
        return np.zeros((0, 2), np.int64)
    xs, zs = np.meshgrid(np.arange(x0, x1 + 1), np.arange(z0, z1 + 1))
    pts = np.stack([xs.ravel() * CELL + .25, zs.ravel() * CELL + .25], 1)
    inside = contains(poly, pts)
    return np.stack([xs.ravel()[inside], zs.ravel()[inside]], 1)



def inside(poly, x, z, grow=0.0):
    if poly is None:
        return False
    if grow:
        c = poly.mean(0)
        v = poly - c
        n = np.linalg.norm(v, axis=1, keepdims=True)
        poly = c + v * (1 + grow / np.maximum(n, 1e-6))
    return bool(contains(poly, [(x, z)])[0])


def overlap_frac(a, b, w, d):
    """Fraction of the smaller hull's area covered by the other (sampled on a 0.1 m grid)."""
    if a is None or b is None:
        return 0.0
    lo = np.maximum(a.min(0), b.min(0))
    hi = np.minimum(a.max(0), b.max(0))
    if (hi <= lo).any():
        return 0.0
    small = a if poly_area(a) <= poly_area(b) else b
    other = b if small is a else a
    slo, shi = small.min(0), small.max(0)
    step = max(.05, min(.12, (shi - slo).max() / 20))
    xs, zs = np.meshgrid(np.arange(slo[0], shi[0], step) + step / 2, np.arange(slo[1], shi[1], step) + step / 2)
    pts = np.stack([xs.ravel(), zs.ravel()], 1)
    ins = contains(small, pts)
    if not ins.any():
        return 0.0
    both = contains(other, pts[ins])
    return float(both.mean())


# ---------------------------------------------------------------- audit one map
def graph(fl, ok):
    """4-neighbour walk graph over cells `ok` (floors within STEP)."""
    d, w = fl.shape
    idx = -np.ones((d, w), np.int64)
    n = int(ok.sum())
    idx[ok] = np.arange(n)
    rows, cols = [], []
    for dz, dx in ((0, 1), (1, 0)):
        a = ok[:d - dz, :w - dx] & ok[dz:, dx:]
        a &= np.abs(fl[:d - dz, :w - dx].astype(int) - fl[dz:, dx:].astype(int)) <= STEP
        zz, xx = np.nonzero(a)
        i, j = idx[zz, xx], idx[zz + dz, xx + dx]
        rows += [i, j]
        cols += [j, i]
    r = np.concatenate(rows) if rows else np.zeros(0, np.int64)
    c = np.concatenate(cols) if cols else np.zeros(0, np.int64)
    g = csr_matrix((np.ones(len(r), np.int8), (r, c)), shape=(n, n))
    return g, idx


def audit_map(mid, row, catalog, propose=False):
    m, _ = gm.make(mid)
    size = (catalog.get(mid) or {}).get("size")
    if size and (size[0] != m.w or size[2] != m.d):
        return {"mid": mid, "skipped": "world %dx%d != map.json %s" % (m.w, m.d, size)}
    bw = PROJ / "data/mapdata" / (mid + ".bw")
    if bw.exists() and bw.stat().st_size < 2000:
        return {"mid": mid, "skipped": "scene-only map (.bw %d bytes): no walkable world to test against" % bw.stat().st_size}
    W, D = m.w * CELL, m.d * CELL
    solid, fl, blocked, water = collision(m)
    flm = fl * CELL
    rng = np.random.default_rng(11)
    surf = Surfaces(W, D)          # collision tops
    vis = Surfaces(W, D)           # what is drawn: terrain, water, set-pieces, large pieces, stoops (+ voxels)
    # collision tops: every solid block with air above
    tops = solid & ~np.concatenate([solid[:, :, 1:], np.zeros_like(solid[:, :, :1])], 2)
    zz, xx, yy = np.nonzero(tops)
    for ox in (.125, .375):
        for oz in (.125, .375):
            pts = np.stack([xx * CELL + ox, (yy + 1) * CELL, zz * CELL + oz], 1)
            surf.add_points(pts)
            gz_, gx_ = np.nonzero(m.hgt >= 0)                  # the natural ground under fills (stalls, plinths)
            surf.add_points(np.stack([gx_ * CELL + ox, (m.hgt[gz_, gx_] + 1) * CELL, gz_ * CELL + oz], 1))
            if not row.get("hideStockScenery"):
                vis.add_points(pts)          # (the engine still draws the voxel ground)
    for key in ("terrain", "water"):
        if row.get(key) and isinstance(row[key], str):
            try:
                p, t = geom(row[key])
                vis.add_mesh(p, t, rng)
            except (FileNotFoundError, KeyError):
                pass
    props = [Prop(i, r) for i, r in enumerate(row.get("placements") or [])]
    extra = []
    for k, dr in enumerate(row.get("doors") or []):
        if dr.get("stoop"):
            extra.append(Prop(-1 - k, [dr["stoop"], dr["x"], dr["grade"], dr["z"], 1.0, 0.0], "stoop"))
        mods = dr.get("models") or ["town_door_frame", "town_door_leaf"]
        extra.append(Prop(-1 - k, [mods[0], dr["x"], dr["y"], dr["z"], 1.0, 0.0], "door"))
    missing = sorted({p.name for p in props if not p.ok})
    props_ok = [p for p in props if p.ok]
    for p in props_ok + [e for e in extra if e.ok]:
        if p.setpiece or p.big or p.kind != "placement":
            pos, tri = geom(p.name)
            vis.add_mesh(pos * p.s @ rot(p.yaw).T + [p.x, p.y, p.z], tri, rng)
    surf.finish()
    vis.finish()

    def ground(x, z):
        """Surface heights at x, z: the drawn ones (3 x 3 samples around), else the collision tops."""
        ys = np.concatenate([vis.at(x, z), surf.at(x, z)])   # (a terrain mesh may leave a hole under a building
        if not len(ys):                                        #  mesh; collision tops count as ground too)
            ys = np.concatenate([vis.at(x + dx, z + dz) for dx in (-HF, 0, HF) for dz in (-HF, 0, HF)])
        return ys
    boxes = building_boxes(m)
    evs = events_of(mid, catalog)
    flags = []

    from scipy.ndimage import label as _label
    _own = {}

    def own_collision(p, by):
        """True when the solid region at p is about p's own size: a voxel tree trunk, shrine, house or post the
        prop was converted from (its collision), not a wall it is stuck in."""
        bx, bz = int(p.x // CELL), int(p.z // CELL)
        if not (0 <= by < 64):
            return False
        if by not in _own:
            _own[by] = _label(solid[:, :, by])
        lab, _ = _own[by]
        k = lab[bz, bx]
        if not k:
            return False
        zs, xs = np.nonzero(lab == k)
        x0, x1, z0, z1 = xs.min() * CELL, (xs.max() + 1) * CELL, zs.min() * CELL, (zs.max() + 1) * CELL
        lo, hi = p.alo, p.ahi
        return x0 >= lo[0] - .6 and x1 <= hi[0] + .6 and z0 >= lo[2] - .6 and z1 <= hi[2] + .6

    def flag(p, cat, **kw):
        kw.update({"cat": cat, "i": p.i, "name": p.name, "row": p.row,
                   "base": round(p.base, 3), "h": round(p.h, 3)})
        flags.append(kw)

    supporters = [q for q in props_ok + [e for e in extra if e.ok] if not q.walk]

    def support_gap(p, pts):
        """Smallest gap from p.base down to the surface under the sample points (metres); 0 when a surface meets
        its body (base - FLOAT_TOL .. base + most of its height: it stands on or in the ground there)."""
        best = math.inf
        for x, z in pts:
            ys = ground(x, z)
            if len(ys[(ys >= p.base - FLOAT_TOL) & (ys <= p.base + max(.1, .9 * p.h))]):
                return 0.0
            below = ys[ys < p.base]
            if len(below):
                best = min(best, p.base - below.max())
            for q in supporters:
                if q is p or q.setpiece or q.big:
                    continue
                if q.alo[0] - .05 <= x <= q.ahi[0] + .05 and q.alo[2] - .05 <= z <= q.ahi[2] + .05 \
                        and q.base - .05 <= p.base <= q.top + .15:
                    best = min(best, max(0.0, p.base - q.top))
        return best

    for p in props_ok:
        if p.setpiece:
            continue
        bx, bz = int(p.x // CELL), int(p.z // CELL)
        inmap = 0 <= bx < m.w and 0 <= bz < m.d
        # ---- outside / void
        if not inmap:
            ys = vis.at(p.x, p.z)
            if (p.x < -1.0 or p.z < -1.0 or p.x > W + 1.0 or p.z > D + 1.0) and not p.hanging and \
                    not len(ys[np.abs(ys - p.base) < max(.6, .5 * p.h)]):
                flag(p, "void", why="outside the %.1f x %.1f m map with no ground drawn under it" % (W, D))
            continue
        if m.blk[bz, bx] == 0 and not p.hanging:
            ys = vis.at(p.x, p.z)
            if not len(ys[np.abs(ys - p.base) < max(.6, .5 * p.h)]):
                flag(p, "void", why="empty cell (block 0), nothing drawn under it")
                continue
        # ---- sample points of the low footprint
        if p.low is not None:
            c = p.low.mean(0)
            pts = [(p.x, p.z)] + [tuple(c + (v - c) * .55) for v in p.low[:: max(1, len(p.low) // 6)]]
        else:
            pts = [(p.x, p.z)]
        # ---- floating
        wet = bool(water[bz, bx]) and (has(p.name.lower(), WATER_OK) or p.walk)
        if not p.hanging and not wet and not p.rock:
            gap = support_gap(p, pts)
            if gap > FLOAT_TOL and not (p.walk and gap < .45):
                flag(p, "floating", gap=round(gap, 3) if gap != math.inf else None)
        # ---- sunk: the ground at its centre above its base
        if not (p.rock or p.walk or p.hanging or p.big or p.doorpart or wet):
            ys = ground(p.x, p.z)
            above = ys[(ys > p.base) & (ys < p.base + .9 * p.h + .05)]
            dep = above.max() - p.base if len(above) else 0.0
            if dep > max(SINK_ABS, SINK_REL * p.h):
                flag(p, "sunk", depth=round(float(dep), 3))
        # ---- inside solid collision that rises above the prop
        if not (p.rock or p.big or p.hanging or p.walk or p.doorpart) and p.h >= SOLID_H:
            y0 = int(math.floor((p.base + .35) / CELL))
            y1 = int(math.floor((p.top + .25) / CELL))
            col = solid[bz, bx]
            if 0 <= y0 < 64 and col[y0:min(64, y1 + 1)].all() and (y1 + 1 >= 64 or col[min(63, y1 + 1)]) \
                    and not own_collision(p, y0):
                flag(p, "in_wall", why="solid collision from %.1f m to above its top %.1f m" % (p.base + .3, p.top))
        # ---- buildings
        for x0, z0, x1, z1, by in boxes:
            if p.big or p.hanging or p.doorpart or p.walk:
                break
            if x0 + .3 < p.x < x1 - .3 and z0 + .3 < p.z < z1 - .3 and abs(p.base - by) < 1.6 and not p.tree \
                    and abs(flm[bz, bx] - p.base) > .35 \
                    and solid[bz, bx, min(63, max(0, int(math.floor((p.base + .35) / CELL))))] \
                    and not own_collision(p, int(math.floor((p.base + .3) / CELL))):   # (not on a floor you can stand on)
                flag(p, "in_building", box=[x0, z0, x1, z1])
                break
            if p.tree and p.full is not None and p.h > 2.0:
                trunk_in = x0 - .2 < p.x < x1 + .2 and z0 - .2 < p.z < z1 + .2
                box = np.array([[x0, z0], [x1, z0], [x1, z1], [x0, z1]])
                fr = overlap_frac(p.full, box, m.w, m.d) if not trunk_in else 1.0
                # overlap_frac is relative to the smaller; we want the canopy share
                if not trunk_in and poly_area(p.full) > poly_area(box):
                    fr = fr * poly_area(box) / max(poly_area(p.full), 1e-6)
                if trunk_in or fr > ROOF_TREE_FRAC:
                    flag(p, "roof_tree", box=[x0, z0, x1, z1], canopy_over=round(fr, 2), trunk_in=trunk_in)
                    break
        # ---- water
        if water[bz, bx] and not has(p.name.lower(), WATER_OK) and not p.walk and not p.hanging:
            ys = vis.at(p.x, p.z)
            if not len(ys[np.abs(ys - p.base) < .25]) or p.tree:
                flag(p, "water")
        # ---- doors
        if p.solid and not p.doorpart and not p.big:
            for k, dr in enumerate(row.get("doors") or []):
                mx, dz = dr["x"] + .5, dr["z"]
                pb = (mx - .55, dz - 1.3, mx + .55, dz + .1)
                if p.low is not None:
                    lo, hi = p.low.min(0), p.low.max(0)
                    if lo[0] < pb[2] and hi[0] > pb[0] and lo[1] < pb[3] and hi[1] > pb[1] and \
                            abs(p.base - dr.get("grade", dr["y"])) < 1.2:
                        flag(p, "door", door=k, door_event=dr.get("event"), door_xz=[mx, dz])
        # ---- events
        if p.solid and not p.big and not p.doorpart:
            for e in evs:
                if e["kind"] in ("barricade", "figure"):      # (a story figure's prop stands at its own spot)
                    continue
                if not (p.base - .6 < e["y"] < p.top):            # (above or below it: a wall-top skull, a cellar)
                    continue
                if inside(p.low, e["x"], e["z"], .12):
                    flag(p, "event", event=e["id"], ev_kind=e["kind"], ev_name=e["name"],
                         ev_xz=[e["x"], e["z"]])
    # ---- duplicates and overlaps
    sol = [p for p in props_ok if not p.setpiece]
    for a in range(len(sol)):
        p = sol[a]
        for b in range(a + 1, len(sol)):
            q = sol[b]
            if abs(p.x - q.x) > 3 or abs(p.z - q.z) > 3:
                continue
            dist = math.hypot(p.x - q.x, p.z - q.z)
            if p.name == q.name and dist < max(.06, min(DUP_DIST, .35 * max(p.radius, q.radius))) \
                    and abs(p.base - q.base) < .3 and abs(p.s - q.s) < .25 * max(p.s, q.s):
                flag(q, "duplicate", of=p.i, dist=round(dist, 3))
                continue
            if not (p.solid and q.solid) or p.rock or q.rock or p.big or q.big or p.doorpart or q.doorpart:
                continue
            if abs(p.base - q.base) > .3:
                continue
            if p.tree and q.tree:
                if dist < .45:
                    flag(q, "overlap", of=p.i, of_name=p.name, frac=1.0, dist=round(dist, 3))
                continue
            fr = overlap_frac(p.low, q.low, m.w, m.d)
            generic = has(q.name, ("scorp2_f_",)) or has(p.name, ("scorp2_f_",))
            if (has(p.name, DISPLAY) or has(q.name, DISPLAY)) and not (generic and dist < .1):
                continue                                   # (an offering on its altar, an andon on its rack)
            if fr >= OVERLAP_FRAC:
                flag(q, "overlap", of=p.i, of_name=p.name, frac=round(fr, 2), dist=round(dist, 3))
    # ---- walk routes
    ok = (fl >= 0) & ~blocked
    keys = []
    for e in evs:
        x, z = e["bx"], e["bz"]
        if e["kind"] == "barricade" or not (0 <= x < m.w and 0 <= z < m.d):
            continue
        cand = [(x + dx, z + dz) for dx, dz in ((0, 0), (0, -1), (-1, 0), (1, 0), (0, 1))]
        for cx, cz in cand:
            if 0 <= cx < m.w and 0 <= cz < m.d and fl[cz, cx] >= 0 and not (water[cz, cx] or m.blk[cz, cx] == 0):
                keys.append((cx, cz, e))
                break
    okk = ok.copy()
    for cx, cz, _ in keys:
        okk[cz, cx] = True                              # NPC / chest cells: their own cell is the goal
    keycells = {(cx, cz) for cx, cz, _ in keys}
    route = {}
    if len(keys) >= 2:
        g, idx = graph(fl, okk)
        kidx = np.array([idx[cz, cx] for cx, cz, _ in keys])
        route["base"] = shortest_path(g, unweighted=True, indices=kidx)[:, kidx]

    def body_cells(p, hull):
        if not p.solid or p.big or p.rock or p.doorpart or hull is None:
            return []
        cs = cells_in(hull, m.w, m.d)
        return [(cx, cz) for cx, cz in cs if okk[cz, cx] and (cx, cz) not in keycells
                and abs(flm[cz, cx] - p.base) < .6]

    def path_effect(cs):
        """Blocking these cells: (pairs cut, worst detour in cells, the worst pair)."""
        if "base" not in route or not cs:
            return 0, 0.0, None
        o2 = okk.copy()
        for cx, cz in cs:
            o2[cz, cx] = False
        g2, idx2 = graph(fl, o2)
        k2 = np.array([idx2[cz, cx] for cx, cz, _ in keys])
        d2 = shortest_path(g2, unweighted=True, indices=k2)[:, k2]
        base_d = route["base"]
        fin = np.isfinite(base_d)
        cut = fin & ~np.isfinite(d2)
        with np.errstate(invalid="ignore"):
            longer = np.where(fin & np.isfinite(d2), d2 - base_d, 0)
        a, b = np.unravel_index(np.argmax(np.where(cut, 1e9, longer)), cut.shape)
        return int(cut.sum() // 2), float(longer.max()), (keys[a][2], keys[b][2])

    if "base" in route:
        for p in props_ok:
            if p.base > fl.max() * CELL + 1:
                continue
            cs = body_cells(p, p.low)
            if not cs:
                continue
            cuts, detour, pair = path_effect(cs)
            if cuts or detour >= PATH_DETOUR:
                flag(p, "path", cells=len(cs), cuts=cuts, detour=detour,
                     between=[pair[0]["kind"] + "#" + pair[0]["id"], pair[1]["kind"] + "#" + pair[1]["id"]])
    res = {"mid": mid, "name": (catalog.get(mid) or {}).get("name"), "placements": len(props),
           "missing_models": missing, "flags": flags}
    if not propose:
        return res

    # ------------------------------------------------------------ proposals
    by = {}
    for f in flags:
        by.setdefault(f["i"], []).append(f)
    plan, left = [], []
    removed = set()
    moved = {}                       # i -> new low hull (so later nudges keep clear of earlier ones)
    door_boxes = [(dr["x"] + .5 - .6, dr["z"] - 1.35, dr["x"] + .5 + .6, dr["z"] + .1, dr.get("grade", dr["y"]))
                  for dr in row.get("doors") or []]
    blockers = [e for e in evs if e["kind"] in ("portal", "npc", "chest")]

    def level_ground(x, z, near):
        ys = ground(x, z)
        if not len(ys):
            return None
        return float(ys[np.argmin(np.abs(ys - near))])

    def fits(p, dx, dz, cats):
        """-> new base height if p moved by dx, dz is clean, else None."""
        hull = p.low + [dx, dz] if p.low is not None else None
        x, z = p.x + dx, p.z + dz
        bx, bz = int(x // CELL), int(z // CELL)
        if not (0 <= bx < m.w and 0 <= bz < m.d) or m.blk[bz, bx] == 0:
            return None
        g0 = level_ground(x, z, p.base)
        if g0 is None or abs(g0 - p.base) > .6:
            return None
        pts = [(x, z)] + ([tuple(v) for v in hull] if hull is not None else [])
        gs = [level_ground(a, b, g0) for a, b in pts]
        if any(v is None for v in gs) or max(gs) - min(gs) > .3 or max(abs(v - g0) for v in gs) > .3:
            return None
        cells = cells_in(hull, m.w, m.d, .05) if hull is not None else np.array([[bx, bz]])
        if not len(cells):
            cells = np.array([[bx, bz]])
        yb = int(math.floor((g0 + .3) / CELL))
        wet_ok = has(p.name.lower(), WATER_OK)
        for cx, cz in cells:
            if m.blk[cz, cx] == 0 or (water[cz, cx] and not wet_ok):
                return None
            if 0 <= yb < 64 and solid[cz, cx, yb]:
                return None                                   # into a wall / building / cliff
        if p.solid:
            for e in blockers:
                if g0 - .6 < e["y"] < g0 + p.h and inside(hull, e["x"], e["z"], .3):
                    return None
            if hull is not None:
                lo, hi = hull.min(0), hull.max(0)
                for x0, z0, x1, z1, gy in door_boxes:
                    if lo[0] < x1 and hi[0] > x0 and lo[1] < z1 and hi[1] > z0 and abs(g0 - gy) < 1.2:
                        return None
            for q in props_ok:
                if q is p or q.i in removed or not q.solid or q.big or q.rock or abs(q.base - g0) > .4:
                    continue
                qh = moved.get(q.i, q.low)
                if abs(qh.mean(0)[0] - x) > 4 or abs(qh.mean(0)[1] - z) > 4:
                    continue
                if overlap_frac(hull, qh, m.w, m.d) > .2:
                    return None
            if "base" in route:
                cuts, detour, _ = path_effect(body_cells(p, hull))
                if cuts or detour >= PATH_DETOUR:
                    return None
        if p.tree:
            for x0, z0, x1, z1, _ in boxes:
                if x0 - .2 < x < x1 + .2 and z0 - .2 < z < z1 + .2:
                    return None
        return g0

    def seat(p, g):
        """New y putting the base on ground g, keeping a little of its original set-in (roots)."""
        off = min(.05, max(-.15, p.base - (level_ground(p.x, p.z, p.base) or p.base)))
        return round(p.y + (g + off - p.base), 3)

    def edit(p, x, y, z, why):
        after = list(p.row)
        after[1], after[2], after[3] = round(x, 3), y, round(z, 3)
        if max(abs(after[k] - p.row[k]) for k in (1, 2, 3)) < .02:
            return
        plan.append({"mid": mid, "i": p.i, "before": p.row, "after": after, "why": why})

    byi = {p.i: p for p in props_ok}
    for i in sorted(by):
        p = byi[i]
        fs = by[i]
        cats = {f["cat"] for f in fs}
        why = "; ".join(sorted("%s %s" % (f["cat"], {k: v for k, v in f.items()
                                                       if k in ("gap", "depth", "event", "ev_kind", "door", "of",
                                                                "dist", "cuts", "detour", "why")}) for f in fs))
        dup = [f for f in fs if (f["cat"] == "duplicate" and not p.walk) or (f["cat"] == "overlap" and
               f.get("dist", 1) < .1 and f.get("frac", 0) >= .9 and (f["name"] == f.get("of_name") or p.tree
                                                                     or has(f["name"], ("scorp2_f_",))))]
        if cats <= {"duplicate"} and not dup:
            continue
        if dup and dup[0].get("of") not in removed:
            plan.append({"mid": mid, "i": i, "before": p.row, "after": None, "why": "remove: " + why})
            removed.add(i)
            continue
        if "void" in cats:
            plan.append({"mid": mid, "i": i, "before": p.row, "after": None, "why": "remove stray: " + why})
            removed.add(i)
            continue
        if cats <= {"floating"}:
            f = fs[0]
            if f.get("gap"):
                gnew = p.base - f["gap"]
                edit(p, p.x, round(p.y - f["gap"], 3), p.z, "re-seat on the ground: " + why)
            else:
                left.append({"mid": mid, "i": i, "name": p.name, "why": why, "reason": "no ground under it"})
            continue
        if cats <= {"sunk"} and (p.tree or p.h > 2.5):
            left.append({"mid": mid, "i": i, "name": p.name, "why": why,
                         "reason": "a tree / tall piece on a slope or against a bank: its roots are meant to be set in"})
            continue
        if cats <= {"sunk"}:
            g = fits(p, 0.0, 0.0, cats)
            if g is not None:
                edit(p, p.x, seat(p, g), p.z, "re-seat on the ground: " + why)
                continue
        # move: the smallest clean nudge (search 0.25 m rings out to 2 m)
        best = None
        for r in np.arange(.25, 2.01, .25):
            for k in range(16):
                a = k * math.pi / 8
                dx, dz = r * math.cos(a), r * math.sin(a)
                g = fits(p, dx, dz, cats)
                if g is not None:
                    best = (dx, dz, g)
                    break
            if best:
                break
        if best:
            dx, dz, g = best
            edit(p, p.x + dx, seat(p, g), p.z + dz, "nudge %.2f m: %s" % (math.hypot(dx, dz), why))
            if p.low is not None:
                moved[i] = p.low + [dx, dz]
        else:
            left.append({"mid": mid, "i": i, "name": p.name, "why": why, "reason": "no clean spot within 2 m"})
    res["plan"], res["left"] = plan, left
    return res


def main():
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else HERE / "receipts/placement-audit.json"
    idx = json.loads(INDEX.read_text(encoding="utf-8"))
    catalog = json.loads(MAPJSON.read_text(encoding="utf-8"))
    mids = [a for a in args if re.fullmatch(r"M\d+", a)] or sorted(m for m, r in idx.items()
                                                                     if isinstance(r, dict) and r.get("placements"))
    plan_out = Path(args[args.index("--plan") + 1]) if "--plan" in args else None
    skip = set()
    if "--skip" in args:                               # e.g. maps another agent is rebuilding right now
        for tok in args[args.index("--skip") + 1].split(","):
            lo, _, hi = tok.partition("-")
            skip |= {"M%d" % k for k in range(int(lo[1:]), int((hi or lo)[1:]) + 1)}
    mids = [m for m in mids if m not in skip]
    res = []
    for mid in mids:
        try:
            r = audit_map(mid, idx[mid], catalog, propose=plan_out is not None)
        except Exception as e:      # noqa: BLE001
            r = {"mid": mid, "skipped": "%s: %s" % (type(e).__name__, e)}
        res.append(r)
        if "skipped" in r:
            log(mid, "SKIP", r["skipped"])
        else:
            from collections import Counter
            c = Counter(f["cat"] for f in r["flags"])
            log(mid, r["name"], r["placements"], dict(c), ("missing " + ",".join(r["missing_models"][:4]))
                if r["missing_models"] else "")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    if plan_out:
        plan = [f for r in res for f in r.get("plan", [])]
        left = [f for r in res for f in r.get("left", [])]
        plan_out.write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
        plan_out.with_suffix(".left.json").write_text(json.dumps(left, indent=1, ensure_ascii=False), encoding="utf-8")
        log("PLAN", len(plan), "fixes,", sum(f["after"] is None for f in plan), "removals;", len(left), "left")
    from collections import Counter
    tot = Counter(f["cat"] for r in res for f in r.get("flags", []))
    log("TOTAL", dict(tot), "maps", len(res), "skipped", sum("skipped" in r for r in res))


if __name__ == "__main__":
    main()
