"""The mouths of the game's caves, seen from outside and from inside (user 2026-12-23: a terrain expert "to look at all cave
entrances"). Rock with a deep dark opening at the end of a road or in a cliff, and daylight falling in at the way out.

  ../venv/Scripts/python -X utf8 -E tools/cave_mouths.py            build the models and put them on the maps
  ../venv/Scripts/python -X utf8 -E tools/cave_mouths.py --check    exit 1 if a map lacks its mouths
  blender -b --factory-startup -P tools/blender/cave_mouths.py -- tools/blender/_cave_mouths      (sculpt the shapes anew)

Writes native_environment/cm_*.mdl/.pm, tex/cm_*.png and the rows of native_environment/index.json: "placements" and "poolLights"
whose model or mark is ours are replaced, so it can be run again. The triggers move into the openings (map.json, the quest marker's
list of exits) and the cells under the rock become walls (_cave_walls.json, read by gen_maps.make; the .bw worlds). Where a mouth replaces an older one that is part of the
ground mesh, the ground is saved again without it (mNNN_cm_ground).

Units: world (two map cells). x east, y up, z away from the camera. A shape's front looks to the camera; yaw turns it:
+0.8 looks south-west (the end of a road that runs east), -0.8 south-east (the end of one that runs west)."""
import io
import json
from math import cos, pi, sin
from pathlib import Path
import re
import struct
import sys
import zlib

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
PROJECT = R / "_tools/rpgcobo-tool/project"
ENV = PROJECT / "resource/native_environment"
SHAPES = R / "tools/blender/_cave_mouths"
PRE = "resource/native_environment/"
_A = json.loads((PROJECT / "rtpacks/active.json").read_text(encoding="utf8"))
MADE = {}                                                                    # file -> bytes


# ------------------------------------------------------------------------------------------------ reading and writing
def read(name):
    e = _A["entries"].get(PRE + name)
    if e:
        with open(PROJECT / "rtpacks" / _A["generation"] / e[0], "rb") as f:
            f.seek(e[1])
            return zlib.decompress(f.read(e[2]))
    return (ENV / name).read_bytes()


def picture(name):
    return Image.open(io.BytesIO(MADE["tex/" + name] if "tex/" + name in MADE else read("tex/" + name)))


def save_picture(name, a):
    b = io.BytesIO()
    Image.fromarray(np.clip(a, 0, 255).astype("u1")).save(b, "PNG", optimize=True)
    MADE["tex/" + name] = b.getvalue()


TYPES = {1: (">f4", 4), 2: (">f2", 2), 3: (">u2", 2), 4: (">i2", 2), 5: ("u1", 1), 6: ("i1", 1), 7: (">u4", 4), 8: (">i4", 4)}


def write_mdl(name, P, N, UV, C, groups):
    """positions, normals (-1..1), uv, colours (0..1, four) and triangle index lists"""
    ch = [(0, 1, 0, 3, 0, P, ">f4"), (1, 4, 1, 3, 12, np.rint(N * 32767), ">i2"), (2, 5, 1, 4, 20, np.rint(np.clip(C, 0, 1) * 255), "u1"), (4, 1, 0, 2, 24, UV, ">f4")]
    d = bytearray(b"SMDL\x00\x01\x00\x00\x00") + bytes([len(ch)]) + struct.pack(">I", len(P) * 32)
    for role, kind, norm, width, off, v, dt in ch:
        d += struct.pack(">6BII", role, kind, norm, width, 32, 0, off, len(P)) + np.asarray(v).astype(dt).tobytes()
    d += bytes(4) + bytes([len(groups)])
    for ix in groups:
        kind, dt = (7, ">u4") if len(P) > 65535 or len(ix) > 65535 else (3, ">u2")
        raw = np.asarray(ix).astype(dt).tobytes()
        d += struct.pack(">4BII", 4, 0, 0, kind, len(raw), len(ix)) + raw + bytes(4)
    MADE[name + ".mdl"] = bytes(d + bytes(14))
    lo, hi = P.min(0), P.max(0)
    return [float(x) for x in np.r_[(lo + hi) / 2, np.maximum((hi - lo) / 2, .015)]]


def write_pm(name, mdl, bnd, mats):
    """mats: (name, picture, tint 0xRRGGBB, roughness, glow 0-255, see-through)"""
    rows = "\n".join('  {\n    name = "%s"\n    tec = "pbr.basic"\n    mtype = 0\n    basecol = 0x%06xff\n    rough = %.2f\n    metal = 0.0\n    mparam = 0xff%02x0000\n'
                     '    texmap = 0\n    texture0 = "tex/%s"\n    texture1 = null\n    texture2 = null\n%s  }' % (n, tint, rough, glow, tex, "    alphatest = 1\n    alpharef = 1.0\n" if clear else "")
                     for n, tex, tint, rough, glow, clear in mats)
    MADE[name + ".pm"] = ('return {\nmodeldata = "%s.mdl"\nbnd = %s\nmaterial = [\n%s\n]\n}\n' % (mdl, bnd, rows)).encode()


# ------------------------------------------------------------------------------------------------ models
#   skin: rock picture, tint, how rough, metres one picture covers; cap = what lies on the flat tops (picture, tint) or None
SKINS = {}
WARM, COOL = (255, 246, 222), (232, 244, 255)                                # daylight: summer, and over snow


def noise2(x, y, seed):
    s = np.zeros(len(x))
    for k in range(4):
        a, b, c = np.random.default_rng(seed * 10 + k).uniform(0, 6.28, 3)
        f = .55 * 1.9 ** k
        s += np.sin(x * f + a + 1.3 * np.sin(y * f * .8 + b)) * np.cos(y * f * 1.1 + c) / 1.6 ** k
    return s / 2.1


def model(shape, skin, lit=None):
    """cm_<shape>_<skin>[_lit]: lit = the opening shows daylight instead of the dark"""
    pic, tint, rough, metres, cap = SKINS[skin]
    name = "cm_%s_%s%s" % (shape, skin, "_lit" if lit else "")
    if name + ".pm" in MADE:
        return name
    a = np.load(SHAPES / (shape + ".npz"))
    P, N, UV, S, D = (a[k].astype(float) for k in ("P", "N", "UV", "S", "D"))
    mesh = "cm_%s%s%s" % (shape, "_cap" if cap else "", "_lit" if lit else "")
    face = S.reshape(-1, 3)[:, 0] > 0
    up = N[:, 1].reshape(-1, 3).mean(1)
    mid = P.reshape(-1, 3, 3).mean(1)
    top = (~face) & (up > .66 + .16 * noise2(mid[:, 0], mid[:, 2], 5)) & (mid[:, 1] > .5) if cap else np.zeros(len(face), bool)
    deep = np.clip(D, 0, 1)
    #   rock: darker towards the ground and in the hollows of the arch; the throat falls away into the dark, or grows bright
    shade = .74 + .26 * np.clip(P[:, 1] / 1.6, 0, 1) + .07 * noise2(P[:, 0] * 2, P[:, 1] * 2 + P[:, 2], 9)
    C = np.ones((len(P), 4))
    C[:, :3] = np.clip(shade, .3, 1)[:, None]
    th = S > 0
    if lit:
        g = np.clip((deep - .05) / .42, 0, 1) ** .8
        C[th, :3] = (np.array((.50, .47, .44)) * (1 - g[:, None]) + np.array(lit) / 255. * g[:, None])[th]
    else:
        C[th, :3] = (.60 * np.clip(1 - deep / .50, 0, 1) ** 1.7)[th, None]
    tri = np.arange(len(P)).reshape(-1, 3)
    if np.einsum("ij,ij->i", np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]), N[tri].mean(1)).mean() < 0:
        tri = tri[:, [0, 2, 1]]
    if not hasattr(model, "wind"):                                           # the engine shows the side the ground's triangles show
        model.wind = True
    groups, mats = [], []
    if (~face & ~top).any():
        groups.append(tri[~face & ~top].ravel())
        mats.append(("rock", pic, tint, rough, 0, False))
    if top.any():
        groups.append(tri[top].ravel())
        mats.append(("cap", cap[0], cap[1], .93, 0, False))
    if face.any():
        groups.append(tri[face].ravel())
        mats.append(("day", "cm_white.png", 0xffffff, .95, 0x58, False) if lit else ("dark", pic, tint, .97, 0, False))
    if "cm_white.png" == mats[-1][1]:
        save_picture("cm_white.png", np.full((8, 8, 3), 255))
    uv = UV / metres
    uv[:, 1] = 1 - uv[:, 1]
    bnd = write_mdl(mesh, P, N, uv, C, groups)
    write_pm(name, mesh, bnd, mats)
    return name


def sheet_model(name, pts, uvs, tris, mat, C=None):
    """a flat piece (light on the floor, scree, a path): points x, y, z with the normal up"""
    P = np.array(pts, float)
    N = np.tile((0., 1., 0.), (len(P), 1))
    write_pm(name, name, write_mdl(name, P, N, np.array(uvs, float), np.ones((len(P), 4)) if C is None else C, [np.array(tris).ravel()]), [mat])


def daylight(kind):
    """cm_day_<kind>: the light that falls in on the floor, brightest at the way out (z 0 = the edge, it reaches in to z +5 and
    runs on outside to z -4), and dissolves into the ground"""
    name = "cm_day_" + kind
    if name + ".pm" in MADE:
        return name
    col = np.array(WARM if kind == "warm" else COOL, float)
    h, w = 384, 192
    v, u = np.mgrid[0:h, 0:w]
    u, v = (u + .5) / w * 2 - 1, (v + .5) / h                                # v 0 = outside .. 1 = inside
    z = -4. + 9. * v
    rag = noise2((u * 3).ravel(), (z * 1.3).ravel(), 41).reshape(h, w)       # a ragged rim; the soft part is the lamps' work
    a = np.clip((1.5 + .55 * rag - z - 1.3 * np.abs(u) ** 2.5) / .55, 0, 1)
    a[z < .2] = np.maximum(a[z < .2], (np.abs(u[z < .2]) < .98) * 1.)
    save_picture("cm_day_%s.png" % kind, np.dstack([np.broadcast_to(col, (h, w, 3)), a * 255]))
    zs = np.linspace(-4, 5, 10)
    pts, uvs, tris = [], [], []
    for z in zs:
        for x in (-2.3, 2.3):
            pts.append((x, .03 + (.0 if z > 0 else .012 * z), z)); uvs.append((.01 + .98 * (x + 2.3) / 4.6, .006 + .988 * (z + 4) / 9.))
    for i in range(len(zs) - 1):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        tris += [(a, c, b), (b, c, d)]
    sheet_model(name, pts, uvs, tris, ("day", "cm_day_%s.png" % kind, 0xffffff, .95, 0x40, True))
    return name


def inside(kind="dark"):
    """cm_in_<kind>: the floor inside a mouth, which the high camera sees most of: gone into the dark (or the daylight) after a
    step or two"""
    name = "cm_in_" + kind
    if name + ".pm" in MADE:
        return name
    h, w = 256, 128
    v, u = np.mgrid[0:h, 0:w]
    u, z = ((u + .5) / w * 2 - 1) * 2.2, -.9 + 7.4 * (v + .5) / h
    rag = noise2((u * 1.6).ravel(), (z * 2).ravel(), 43).reshape(h, w)
    a = np.clip((z - .45 + .30 * rag + .13 * u * u) / .8, 0, 1)
    col = dict(dark=(9., 8., 12.), short=(9., 8., 12.), warm=WARM, cool=COOL)[kind]
    save_picture(name + ".png", np.dstack([np.broadcast_to(col, (h, w, 3)), a * 255]))
    pts = [(-2.2, .07, -.9), (2.2, .07, -.9), (-2.2, .07, 6.5), (3.8, .07, 6.5)]    # (the bore bends that way)
    if kind == "short":                                                      # where nothing lies behind the rock to hide its end
        pts = [(-2.2, .07, -.9), (2.2, .07, -.9), (-2.2, .07, 4.3), (2.4, .07, 4.3)]
    uv = [(.02, .01), (.98, .01), (.02, .99), (.98, .99)]
    sheet_model(name, pts, uv, [(0, 2, 1), (1, 2, 3)],
                ("in", name + ".png", 0x606060, 1., 0, True) if kind in ("dark", "short") else ("in", name + ".png", 0xffffff, .95, 0x40, True))
    return name


# ------------------------------------------------------------------------------------------------ the maps
RS_ROCK, RS_EARTH, RS_GRASS, RS_SNOW = "rs1_detail_rock.png", "rs1_detail_earth.png", "rs1_detail_meadow.png", "rs1_detail_snow.png"
SKINS.update({
    #   picture, tint, rough, metres per picture, what lies on its ledges (picture, tint)
    "autumn": (RS_ROCK, 0xc49a62, .9, 2.6, (RS_GRASS, 0xa8b848)),            # the pigeon cave's hill
    "steppe": (RS_ROCK, 0xd6a062, .9, 2.6, None),                            # the wind tunnel, the mines from inside
    "slate": (RS_ROCK, 0x7a88b4, .9, 2.6, None),                             # the jade mines' cliff
    "jade": (RS_ROCK, 0x6f82b0, .9, 2.6, (RS_GRASS, 0x5c9c58)),
    "clay": (RS_ROCK, 0xc07c5c, .9, 2.6, None),                              # inside the pigeon cave
    "ember": (RS_ROCK, 0x8c5046, .9, 2.6, None),                             # inside the mines under M382
    "ochre": (RS_ROCK, 0xc89456, .9, 2.6, None),                             # inside the jade mines
    "silk": (RS_ROCK, 0x9aa394, .9, 2.6, (RS_GRASS, 0x7da64c)),
    "tortoise": ("tortoise_cliff.png", 0xffffff, .9, 4., (RS_GRASS, 0x5f9450)),
    "yr400": ("yr400_cliff.png", 0xffffff, .9, 4., (RS_GRASS, 0x5f9444)),
    "yr400snow": ("yr400_cliff.png", 0xffffff, .9, 4., (RS_SNOW, 0xdfe6f2)),
    "isle": (RS_ROCK, 0x8f6f66, .9, 2.6, (RS_GRASS, 0xc69a4a)),
    "squid": ("white_squid_cave_rock_v1.png", 0xffffff, .9, 5., None),
    "gusai": ("gusai_green_slate.png", 0xffffff, .93, 4., None),
    "tide": ("tortoise_cave_slate.png", 0xffffff, .88, 4., None),
    "harbour": ("harbour_tunnel_rock_vivid.png", 0xffffff, .93, 5., None),
    "nezumi": ("nezumi_nests_rock_v2.png", 0xffffff, .9, 5., None),
    "hida": ("hida_caves_cobalt_relief_lit.png", 0xffffff, .87, 4., None),
    "snake": ("snake_den_veined_stone.png", 0xffffff, .92, 4., None),
    "yasuki": ("yasuki_blue_coast_slate.png", 0xffffff, .86, 4., None),
    "river": ("branch_river_slate.png", 0xffffff, .88, 4., None),
    "russet": ("branch_lion_russet_stone.png", 0xffffff, .88, 4., None),
    "zumiki": ("zumiki_blue_limestone.png", 0xffffff, .81, 4., None),
    "doji": ("doji_coastal_sandstone_coastal_daylight.png", 0xffffff, .86, 4., None),
    "phoenix": ("phoenix_hematite_cliff_coastal_daylight.png", 0xffffff, .84, 4., None),
    "coast": ("crab_ch1_limestone_escarpment.png", 0xffffff, .88, 5., (RS_GRASS, 0x7ca858)),
    "bellhill": ("crpe_bell_cliff.png", 0xffffff, .9, 4., (RS_GRASS, 0x6aa84c)),
    "tidehill": ("crpe_slate.png", 0xffffff, .9, 4., (RS_GRASS, 0x5aa880)),
    "bell": ("crpe_m181_rounded_ridge.png", 0xffffff, .9, 5., None),
    "tidestone": ("crpe_m183_rounded_ridge.png", 0xffffff, .9, 5., None),
    "dragon": ("dragon_spring_fractured_shale.png", 0xffffff, .88, 4., None),
    "beiden": ("beiden_sable_limestone.png", 0xffffff, .89, 4., None),
})
MAPS = {}


class Map:
    """what is put on one map; x and z in world units (two map cells each)"""
    def __init__(self, floor, skin):
        self.y, self.skin = floor, skin
        self.rows, self.lights, self.cuts, self.drop, self.rocks, self.lanes, self.doors, self.lands, self.bores, self.low = [], [], [], [], [], [], [], [], [], []
        self.dim = self.like = None

    def put(self, name, x, z, size=1., yaw=0., y=0.):
        self.rows.append([name, round(x, 3), round(self.y + y, 3), round(z, 3), size, round(yaw, 3)])
        return self

    def rock(self, shape, x, z, size=1., yaw=0., skin=None, y=0., lit=None, solid=True):
        self.put(model(shape, skin or self.skin, lit), x, z, size, yaw, y)
        if solid:
            self.rocks.append((shape, x, z, size, yaw, y))
        return self

    def light(self, x, z, y=1.5, reach=5.5, power=9., colour=WARM):
        self.lights.append([round(x, 3), round(self.y + y, 3), round(z, 3), reach, power, (colour[0] << 24) | (colour[1] << 16) | (colour[2] << 8) | 255])
        return self

    def mouth(self, x, z, yaw=0., size=1., shape="crag", skin=None, lit=None, y=0., floor="dark"):
        """an opening in rock: dark (from outside, or on into the next part of a cave), or lit = daylight behind it"""
        self.rock(shape, x, z, size, yaw, skin, y, lit)
        if lit:
            self.put(inside("warm" if lit == WARM else "cool"), x, z, size, yaw, y)
            for d, p in ((.7, 9.), (2.4, 6.)):
                self.light(x - d * sin(yaw), z - d * cos(yaw), y + 1.4, 5., p, lit)
        else:
            self.put(inside(floor), x, z, size, yaw, y)
        self.bores.append((shape, x, z, size, yaw, y))
        if abs(yaw) > .3:                                                    # (the passage runs east-west, only the opening is turned)
            self.lanes.append((x, z, x - 5 * (1 if yaw > 0 else -1), z, .95 * size))
        self.lanes.append((x - 5 * sin(yaw), z - 5 * cos(yaw), x + 2.6 * size * sin(yaw), z + 2.6 * size * cos(yaw), 1.45 * size))
        return self

    def south(self, x, half=1.75, z=.25, skin=None, kind="warm"):
        """the way out towards the camera: light (or, on into the next cave, the dark) lies over the floor, a stone jamb on
        either side of the cut"""
        if kind == "dark":
            self.put(inside(), x, z + 1.9, round(half / 1.95, 3), pi)
        else:
            colour = WARM if kind == "warm" else COOL
            self.put(daylight(kind), x, z, round(half / 1.95, 3))
            self.light(x, z + .3, 1.6, 5.5, 11., colour).light(x, z + 2.6, 1.8, 5., 7., colour)
        for s in (-1, 1):
            self.rock("jamb", x + s * (half + .55), z + .55, 1., .5 * s, skin, solid=False)
            self.rock("jamb", x + s * (half + .75), z + 2.1, .8, 2.1 * s, skin, solid=False)
        return self

    def cut(self, x0, x1, z0, z1, y0=-9., y1=99., only=None, keep=None, whole=False):
        """takes a piece out of the ground mesh (an older mouth): triangles whose middle is in the box, by material name;
        whole = only pieces that lie in the box altogether and hang together with nothing outside"""
        self.cuts.append((x0, x1, z0, z1, y0, y1, only, keep, whole))
        return self

    def press(self, x0, x1, z0, z1, top):
        """flattens what sticks up out of the ground mesh above top (spikes beside a passage)"""
        self.low.append((x0, x1, z0, z1, top))
        return self

    def plug(self, x, z, size=.6, y=1.5):
        """closes the slot in the rock behind a mouth, seen from above"""
        return self.rock("crag", x, z, size, pi, y=y, solid=False)

    def without(self, x0, x1, z0, z1, names=None):
        """takes away props standing in the way"""
        self.drop.append((x0, x1, z0, z1, names))
        return self

    def door(self, ev, x, z, rx=1.5, rz=.8):
        """the trigger, where the opening is (rx across the way, rz along it)"""
        self.doors.append((ev, x, z, rx, rz))
        return self

    def land(self, ev, x, z, d=None):
        """where one arrives who comes the other way (a marker event), looking away from the mouth"""
        self.lands.append((ev, x, z, d))
        return self


def plan():
    m = MAPS
    #   ---- from outside
    m["M396"] = Map(2., "autumn").cut(63.4, 71.1, 8.4, 15.6, 2.02).mouth(66.6, 12.0, .85, .95).door("#111#", 67.3, 12.2, 1.6, .7).land("#2#", 63.4, 11.8, 1)
    m["M408"] = Map(2., "steppe").cut(64.8, 72.6, 7.4, 13.1, 2.02).without(63.5, 72, 6, 13).mouth(67.2, 10.2, .85, .95).door("#2#", 67.9, 10.4, .7, 1.6)
    m["M404"] = Map(2., "steppe").cut(72.3, 80.2, 9.9, 17.6, 2.02).without(70, 80, 8, 19).mouth(75.6, 14.2, .85, .95).door("#136#", 76.3, 14.4, 1.6, .7).land("#2#", 71.6, 14.0, 1)
    m["M382"] = Map(3.5, "jade").without(79, 86, 12, 18, "rock_folds").mouth(80.6, 13.4, .7, .95).door("#118#", 81.2, 14.0, 1.6, .8).land("#2#", 78.4, 10.4, 1)
    m["M309"] = Map(2.02, "silk").without(-1, 1, -1, 1, "silk_hill_mouth").mouth(69.4, 12.4, .85, 1.).door("#78#", 70.1, 12.6, 1.6, .7).land("#2#", 66.2, 11.8, 1)
    m["M315"] = Map(2.02, "tortoise").cut(75.9, 82, 11, 18.5, 2.02, only="cliff").without(74.5, 80, 15, 19, "cairn|lantern").mouth(77.4, 15.2, .8, .95).door("#110#", 78.1, 15.3, 1.6, .7).land("#3#", 74.2, 13.5, 1)
    m["M333"] = Map(2.02, "yr400snow").cut(75.9, 82, 9.5, 16.5, 2.02, only="cliff").without(74.5, 80, 13.5, 18, "cairn|lantern").mouth(77.6, 13.2, .8, .95).door("#79#", 78.3, 13.3, 1.6, .7)
    m["M337"] = Map(2.02, "yr400").cut(71.4, 77, 11, 17, 2.02, only="cliff").without(70, 76, 11, 18, "lantern").mouth(72.0, 14.0, .8, .95).door("#91#", 72.7, 14.1, 1.6, .7).land("#1#", 69.0, 13.4, 1)
    m["M225"] = Map(5., "isle").mouth(57.0, 13.0, .75, .8, "frame", floor="short")
    m["M102"] = Map(2., "coast").put(inside(), 48.25, 14.6, .86)              # a good arch, but floor and back wall in it shone
    m["M102"].dim = "m102_(tunnel_natural_shade_recessed|egg_continuous_bore_floor)"
    m["M105"] = Map(2., "coast").put(inside(), 48.25, 14.6, .86)             # the same place by night was still old blocks
    m["M105"].like = "M102"
    m["M180"] = Map(2., "bellhill").cut(45.5, 57., 24.2, 31.7, only="bell|slate|moss", whole=True).mouth(52.15, 25.8)
    m["M182"] = Map(2., "tidehill").cut(50., 59., 15., 21.7, only="crab_rich|basalt|slate|moss|dark|mineral", whole=True).mouth(54.6, 16.1, 0., .95)
    for k, xs in (("M470", (35.25, 56.25)), ("M471", (38.25,)), ("M472", (35.25, 56.25)), ("M473", (37.25,)), ("M474", (45.2,)), ("M475", (35.25,)), ("M476", (45.25,)), ("M477", (45.25,))):
        m[k] = Map(2., "slate")                                              # good arches, but their pale back wall showed
        m[k].dim = "[a-z_]*recess"
        for x in xs:
            m[k].put(inside(), x, 12.9, .82)
    #   ---- the way out into daylight, and on into the next part
    m["M397"] = Map(1.5, "clay").south(19.25, 1.25).without(39.05, 45.15, 20.6, 28).mouth(42.25, 21.9, 0., .85, "frame").plug(42.25, 30.6).door("#85#", 42.25, 23.2, 1.5, .6)
    m["M398"] = Map(1.5, "clay").south(30.75, 1.25, kind="dark")
    m["M405"] = Map(1.5, "ochre").south(18.25, 1.25).without(40.35, 46.15, 20.6, 28).mouth(43.25, 21.9, 0., .85, "frame").plug(43.25, 30.6).door("#99#", 43.25, 23.2, 1.5, .6)
    m["M406"] = Map(1.5, "ochre").south(31.25, 1.25, kind="dark").mouth(43.25, 21.9, 0., .85, "frame").plug(43.25, 30.6).door("#113#", 43.25, 23.2, 3., .6).land("#2#", 42.5, 21.5, 3)
    m["M407"] = Map(1.5, "ochre").south(28.25, 1.25, kind="dark")
    m["M384"] = Map(1.5, "ember").south(18.25, 1.25).without(45.35, 51.15, 19.9, 28).mouth(48.25, 21.9, 0., .85, "frame").plug(48.25, 30.6).door("#88#", 48.25, 23.2, 1.5, .6)
    m["M385"] = Map(1.5, "ember").south(18.25, 1.25, kind="dark").without(42.35, 48.15, 20.6, 28).mouth(45.25, 21.9, 0., .85, "frame").plug(45.25, 30.6).door("#84#", 45.25, 23.2, 1.5, .6)
    m["M130"] = Map(1.55, "nezumi").south(30.75, 1.25).mouth(34.25, 23.9, 0., .85, "frame").plug(34.25, 31.6).door("#89#", 34.25, 25.2, 1.5, .6)
    m["M131"] = Map(1.55, "nezumi").south(30.75, 1.25, kind="dark").mouth(31.2, 24.6, 0., 1.).door("#94#", 31.2, 26., 1.6, .6).land("#2#", 30., 23.5, 3)
    m["M132"] = Map(1.55, "nezumi").south(30.75, 1.25, kind="dark").mouth(31.2, 24.6, 0., 1.).door("#91#", 31.2, 26., 1.6, .6).land("#2#", 30., 23.5, 3)
    for k in ("M131", "M132"):                                               # rock behind the broad ledge beside it
        m[k].rock("crag", 41.6, 33.6, 1., pi).rock("crag", 50.4, 33.9, 1., pi + .2)
    m["M133"] = Map(1.55, "nezumi").south(29.25, 1.25, kind="dark")
    W, E = -.6, .6
    m["M226"] = Map(1.55, "squid").mouth(14.9, 13.4, W, 1., "frame", lit=WARM).mouth(63.8, 15.2, E, 1., "frame").door("#85#", 64.4, 15.2).land("#2#", 61.6, 14.6, 1)
    m["M227"] = Map(1.55, "squid").mouth(14.9, 12.4, W, 1., "frame")
    m["M310"] = Map(1.55, "gusai").cut(13.4, 17., 7.4, 14.6, only="^(rock|arch)$").mouth(14.9, 11.2, W, .95, "frame", lit=WARM).cut(62.6, 66.6, 6.4, 13.6, only="^(rock|arch)$").mouth(65.5, 10.2, E, .95, "frame").door("#88#", 65.4, 10.0, 1.5, .4).land("#2#", 61.4, 9.8, 1).rock("jamb", 66.2, 8.3, 1.2, 1.9, solid=False)
    m["M311"] = Map(1.55, "gusai").cut(12.8, 17., 7.4, 15.6, only="^(rock|arch)$").mouth(14.6, 11.2, W, .85, "frame").cut(48., 52., 8.4, 15.8, only="^(rock|arch)$").mouth(51.5, 12.3, E, .95, "frame").door("#2#", 51.2, 12.2, 1.4, .8)
    m["M312"] = Map(1.55, "gusai").cut(13.4, 17., 5.8, 13.6, only="^(rock|arch)$").mouth(14.9, 9.8, W, .9, "frame")
    m["M318"] = Map(1.55, "tide").cut(13.8, 18.6, 8.6, 13, only="slate|recess").mouth(14.9, 10.8, W, .85, "frame", lit=WARM).press(60., 69., 11.5, 15.3, 2.3).cut(60.8, 66.6, 14.6, 19, only="slate|recess").mouth(64.6, 16.7, E, .85, "frame", floor="short").land("#2#", 62.4, 16.4, 1)
    m["M319"] = Map(1.55, "tide").without(-1, 1, -1, 1, "receiver_vault").cut(12.8, 17., 7.4, 15.6, only="^(rock|arch)$").mouth(14.6, 11.2, W, .85, "frame").cut(48., 52., 9., 17., only="^(rock|arch)$").mouth(51.5, 13.1, E, .95, "frame").door("#2#", 51.2, 13.1, 1.4, .8)
    m["M320"] = Map(1.55, "tide").cut(13.4, 17., 5.6, 13., only="^(rock|arch)$").mouth(14.9, 9.4, W, .9, "frame")
    m["M340"] = Map(1.55, "harbour").mouth(14.4, 11.0, W, 1.1, "frame", lit=WARM).mouth(63.8, 15.4, E, 1.15, "frame", lit=WARM).door("#83#", 64.4, 15.4, 1.8)
    m["M425"] = Map(1.59, "snake").mouth(69.8, 16.2, E, 1., "frame").door("#85#", 70.4, 16.2).land("#1#", 67., 14.5, 1)
    m["M426"] = Map(1.59, "snake").mouth(14.5, 8.4, W, 1., "frame").mouth(60.8, 10.8, E, 1., "frame").door("#85#", 61.4, 10.8).land("#2#", 58.4, 10.4, 1)
    m["M427"] = Map(1.59, "snake").mouth(14.5, 9.8, W, 1., "frame")
    m["M428"] = Map(1.59, "snake").mouth(14.9, 9.8, W, 1., "frame")
    m["M409"] = Map(2., "steppe").without(0, 9, 8, 14).mouth(3.4, 7.6, W, .95, lit=WARM).door("#81#", 2.8, 7.8, 1.8).without(74, 84, 8, 14).mouth(77.4, 7.6, E, .95).door("#82#", 78., 7.8, 1.8).land("#2#", 74., 7.4, 1)
    m["M410"] = Map(2., "steppe").without(0, 9, 8, 14).mouth(3.4, 7.6, W, .95).door("#82#", 2.8, 7.8, 1.8).land("#1#", 6.6, 7.4, 3)
    #   triggers as wide as the map had their middle, where the quest marker points, in solid rock far from the opening
    m["M149"] = Map(1.5, "hida").door("#85#", 30.5, 27., 1.75, .5)           # (the vaults themselves are good)
    for k, ev, x in (("M130", "#1#", 30.75), ("M131", "#93#", 30.75), ("M132", "#90#", 30.75), ("M133", "#85#", 29.25), ("M149", "#84#", 30.75), ("M384", "#87#", 18.25), ("M385", "#83#", 18.25)):
        m[k].door(ev, x, 1., 1.75, .5)
    #   ---- the ten caves of the coast and the hills: the vault over the way out hid whoever came in
    m["M386"] = Map(2., "ember").south(35.75, 1.75, kind="dark")
    m["M153"] = Map(1.53, "hida").cut(12., 21., 6., 13., whole=True).cut(43., 51., 6., 13., whole=True).cut(45.2, 49.8, 7., 12., only="cedar|rust|iron").mouth(15.2, 9.3, W, .9, "frame").mouth(47.3, 9.5, E, .9, "frame")
    m["M170"] = Map(1.53, "hida").cut(8., 13., 7., 12., whole=True).mouth(13.2, 9.5, W, .9, "frame", lit=WARM).door("#1#", 12.8, 9.4, 1.8).cut(53., 58., 7.5, 12.5, whole=True).mouth(56.6, 11.0, 0., .85, "frame", lit=COOL)
    m["M261"] = Map(1.5, "clay").put("scorp2_v_snake_den_boathouse_ladder", 15.1, 10.5, 1., 0.).light(15.1, 10., 2.6, 5., 12.).light(16.4, 9.6, 1.6, 4., 5.).put("scorp2_v_snake_den_boathouse_ladder", 37.2, 6.9, 1., 0.).light(37.2, 6.4, 2.6, 4., 9.)
    m["M364"] = Map(2.02, "clay").without(11, 13, 8.5, 10.5, "buttress").light(15., 13.2, 2.2, 4.5, 8.)
    for k, skin, kind in (("M480", "yasuki", "warm"), ("M481", "yasuki", "warm"), ("M482", "river", "warm"), ("M483", "russet", "warm"), ("M484", "russet", "warm"),
                          ("M485", "zumiki", "cool"), ("M486", "doji", "warm"), ("M487", "phoenix", "warm"), ("M488", "dragon", "warm"), ("M489", "beiden", "warm")):
        m[k] = Map(1.52, skin).cut(17.5, 28.6, -.5, 7.6, keep="cedar|cypress|iron|lacquer", whole=True).cut(21.6, 24.9, -1., 3.6, 1.54, keep="cedar|cypress|iron|lacquer").south(23.25, 1.75, kind=kind)
        m[k].rock("jamb", 20.75, 4.1, 1.15, .9, solid=False).rock("jamb", 25.75, 4.1, 1.15, -2.2, solid=False)
    for k in ("M482", "M483", "M484", "M485"):
        m[k].press(16., 22.6, 1., 9.5, 2.8).press(23.9, 30., 1., 9.5, 2.6)
    for x, z, a, k in ((20.2, 1.6, .4, 2.), (26.4, 1.7, 2.6, 2.), (28.2, 2.2, 1., 1.9), (17.4, 1.7, 1.8, 2.1), (14.8, 1.9, .2, 2.), (28.9, 3.5, 2.2, 2.2)):    # (the ice had holes beside the vault)
        m["M485"].rock("jamb", x, z, k, a, solid=False)
    m["M489"].rock("jamb", 18.9, 7.3, 1.1, .6, solid=False)                   # (a hole at the foot of the slope)
    #   ---- the Crab mines
    m["M181"] = Map(2.01, "bell").cut(17., 25., 2., 7., whole=True).cut(19.2, 23., -1., 3.4, 2.07, only="ridge").south(21.1, 1.6, 1.5)
    m["M183"] = Map(2.01, "tidestone").cut(18., 26.5, 2., 7., whole=True).cut(20.2, 24., -1., 3.4, 2.07, only="ridge").south(22.1, 1.6, 1.5)


# ------------------------------------------------------------------------------------------------ the ground: where rock now stands
def solid_cells(m):
    """map cells under our rock (between knee and head height), without the way through the opening"""
    cells = set()
    for shape, x, z, size, yaw, y in m.rocks:
        a = np.load(SHAPES / (shape + ".npz"))
        T = a["P"].astype(float).reshape(-1, 3, 3)[a["S"].reshape(-1, 3)[:, 0] == 0] * size
        c, s = cos(yaw), sin(yaw)
        T = T @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T + (x, y, z)
        T = T[(T[:, :, 1].max(1) > .35) & (T[:, :, 1].min(1) < 1.7)]
        for i in range(8):                                                   # points on each triangle
            w = np.random.default_rng(i).dirichlet((1, 1, 1))
            p = (T * w[None, :, None]).sum(1)
            cells |= set(map(tuple, np.floor(p[(p[:, 1] > .3) & (p[:, 1] < 1.7)][:, ::2] * 2).astype(int).tolist()))
    if not cells:
        return []
    #   filled from its outline: whatever the way round it cannot reach
    xs, zs = [q[0] for q in cells], [q[1] for q in cells]
    x0, x1, z0, z1 = min(xs) - 1, max(xs) + 1, min(zs) - 1, max(zs) + 1
    seen, todo = {(x0, z0)}, [(x0, z0)]
    while todo:
        a, b = todo.pop()
        for q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if x0 <= q[0] <= x1 and z0 <= q[1] <= z1 and q not in seen and q not in cells:
                seen.add(q)
                todo.append(q)
    out = [(a, b) for a in range(x0, x1 + 1) for b in range(z0, z1 + 1) if (a, b) not in seen]

    def lane(a, b):
        px, pz = a / 2 + .25, b / 2 + .25
        for ax, az, bx, bz, r in m.lanes:
            t = min(1., max(0., ((px - ax) * (bx - ax) + (pz - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)))
            if (px - ax - t * (bx - ax)) ** 2 + (pz - az - t * (bz - az)) ** 2 < r * r:
                return True
        return False
    return sorted([a, b] for a, b in out if a >= 0 and b >= 0 and not lane(a, b))


def way_cells(m):
    """map cells of the way in and a step beside it: gen_maps.make() takes the old solid trees out of them"""
    out = set()
    for ax, az, bx, bz, r in m.lanes:
        for t in np.linspace(0, 1, 40):
            x, z = ax + t * (bx - ax), az + t * (bz - az)
            for a in range(int((x - r) * 2) - 2, int((x + r) * 2) + 3):
                for b in range(int((z - r) * 2) - 2, int((z + r) * 2) + 3):
                    if a >= 0 and b >= 0 and (a / 2 + .25 - x) ** 2 + (b / 2 + .25 - z) ** 2 < (r + .8) ** 2:
                        out.add((a, b))
    return sorted(map(list, out))


BORE = {"crag": (1.85, 1.55, 1.60, 6.0, .5), "frame": (1.70, 1.35, 1.45, 4.6, .25)}      # half, side, rise, deep, bend (tools/blender/cave_mouths.py)


def hangs_together(T):
    """a number for each triangle: the same for all that touch"""
    q, inv = np.unique(np.round(T.reshape(-1, 3) * 200).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.reshape(-1, 3)
    lab = np.arange(len(q))
    while True:
        low, n = lab[inv].min(1), lab.copy()
        for i in range(3):
            np.minimum.at(n, inv[:, i], low)
        n = n[n]
        if (n == lab).all():
            return lab[inv[:, 0]]
        lab = n


def cut_ground(mid, terrain, m):
    """the ground mesh without the older mouth and without what stands in the bores of the new ones, saved as <mid>_cm_ground;
    None if there is nothing to take out"""
    pm = read(terrain + ".pm").decode()
    b = bytes(read(re.search(r'modeldata = "([^"]+)"', pm).group(1)))
    names = re.findall(r'\{\s*name = "([^"]+)"', pm)
    pos, chans = 14, []
    for _ in range(b[9]):
        h = struct.unpack(">6BII", b[pos:pos + 14])
        n = h[7] * h[3] * TYPES[h[1]][1]
        chans.append((h, np.frombuffer(b, "u1", n, pos + 14).reshape(h[7], -1)))
        if h[0] == 0:
            P = np.frombuffer(b, TYPES[h[1]][0], h[7] * h[3], pos + 14).reshape(h[7], h[3]).astype(float)
        pos += 14 + n
    mark, pos = b[pos:pos + 5], pos + 5
    groups, gone = [], 0
    for name in names:
        a, c, d, kind, raw, count = struct.unpack(">4BII", b[pos:pos + 12])
        ix = np.frombuffer(b, TYPES[kind][0], count, pos + 12).reshape(-1, 3)
        T = P[ix]
        mid3 = T.mean(1)
        bad = np.zeros(len(ix), bool)
        for x0, x1, z0, z1, y0, y1, only, keep, whole in m.cuts:
            if (only and not re.search(only, name)) or (keep and re.search(keep, name)):
                continue
            box = (mid3[:, 0] > x0) & (mid3[:, 0] < x1) & (mid3[:, 2] > z0) & (mid3[:, 2] < z1) & (mid3[:, 1] > y0) & (mid3[:, 1] < y1)
            if whole and box.any():
                lab = hangs_together(T)
                box &= (T[:, :, 1].max(1) > m.y + .2) | ~np.isin(lab, lab[~box])
                box &= ~np.isin(lab, lab[~box])
            bad |= box
        for shape, x, z, size, yaw, y in m.bores:
            half, side, rise, deep, bend = BORE[shape]
            q = mid3 - (x, m.y + y, z)
            lx, lz = (q[:, 0] * cos(yaw) - q[:, 2] * sin(yaw)) / size, (q[:, 0] * sin(yaw) + q[:, 2] * cos(yaw)) / size
            ly = q[:, 1] / size
            lx = lx - bend * np.clip(lz / deep, 0, 1) ** 2 * deep * .45
            tall = (T[:, :, 1].max(1) - m.y - y) / size                          # (a slope that starts on the floor goes as well)
            bad |= (abs(lx) < half + .2) & (lz > -.6) & (lz < deep + .4) & (tall > .07) & (ly < side + rise + .3)
        gone += int(bad.sum())
        ix = ix[~bad] if (~bad).any() else ix[:1] * 0                          # (a material may not be left without any)
        groups.append(((a, c, d, kind), ix, b[pos + 12 + raw:pos + 16 + raw]))
        pos += 16 + raw
    new = mid.lower() + "_cm_ground"
    text = pm
    if m.dim:                                                                # the back of an older mouth goes dark
        part = re.split(r'(?=\{\s*name = ")', text)
        text = "".join(re.sub(r"basecol = 0x[0-9a-f]{8}", "basecol = 0x20202aff", q) if re.match(r'\{\s*name = "[^"]*(%s)' % m.dim, q) else q for q in part)
        assert text != pm, mid
    if not gone and not m.low:
        if text == pm:
            return None, 0
        MADE[new + ".pm"] = text.encode()                                    # (the mesh stays the old one)
        return new, 0
    used, flat = np.unique(np.concatenate([g[1].ravel() for g in groups]), return_inverse=True)
    out = bytearray(b[:14])
    for h, data in chans:
        if h[0] == 0 and m.low:
            q = P.copy()
            for x0, x1, z0, z1, top in m.low:
                #   (softly: nothing changes at the rim of the box)
                f = np.clip(np.minimum.reduce([q[:, 0] - x0, x1 - q[:, 0], q[:, 2] - z0, z1 - q[:, 2]]) / .5, 0, 1)
                q[:, 1] -= np.maximum(0, q[:, 1] - top) * .9 * f
            data = np.frombuffer(q.astype(TYPES[h[1]][0]).tobytes(), "u1").reshape(len(q), -1)
        out += struct.pack(">6BII", *h[:7], len(used)) + data[used].tobytes()
    out += mark
    at = 0
    for (a, c, d, kind), ix, tail in groups:
        data = flat[at:at + ix.size].astype(TYPES[kind][0]).tobytes()
        at += ix.size
        out += struct.pack(">4BII", a, c, d, kind, len(data), ix.size) + data + tail
    out += b[pos:]
    struct.pack_into(">I", out, 10, len(used) * chans[0][0][4])
    MADE[new + ".mdl"] = bytes(out)
    MADE[new + ".pm"] = re.sub(r'modeldata = "[^"]+"', 'modeldata = "%s.mdl"' % new, text).encode()
    return new, gone


BASE = R / "tools/_cave_mouths.json"          # what each map had before (ground, props taken away, triggers), so that this can run again
WALLS = R / "tools/_cave_walls.json"          # cells under our rock; gen_maps.make() walls them in, build_worlds() writes the worlds
WORLDS = PROJECT / "data/mapdata"


def rows(ix, game):
    old = json.loads(BASE.read_text(encoding="utf8")) if BASE.exists() else {}
    for mid in [k for k in old if k not in MAPS]:
        MAPS[mid] = Map(0., None)                                            # no longer ours: put back what it had
    for mid, m in MAPS.items():
        row = ix.setdefault(mid, {"placements": []})
        was = old.setdefault(mid, {"terrain": row.get("terrain"), "gone": [], "lights": [], "events": {}})
        was.setdefault("events", {})
        row["placements"] = [p for p in row["placements"] if p not in was.get("put", [])]
        if m.like and "row" not in was:                                      # dressed like its daylight twin
            was["row"] = json.loads(json.dumps({k: v for k, v in row.items() if k != "terrain"}))
        if "row" in was:
            row.clear()
            row.update(json.loads(json.dumps(was["row"])))
            row["terrain"] = was["terrain"]
        if m.like:
            twin = json.loads(json.dumps({k: v for k, v in ix[m.like].items() if k not in ("renderPreset", "poolLights")}))
            own = [p for p in row["placements"] if re.search("crate|bench|lantern", p[0]) and not p[0].startswith("cm_")]
            row.update(twin)
            row["placements"] = [p for p in twin["placements"] if not p[0].startswith("cm_")]
            row["placements"] += [p for p in own if all(abs(p[1] - q[1]) + abs(p[3] - q[3]) > .4 for q in row["placements"])]
        row["placements"] = [p for p in row["placements"] if not p[0].startswith("cm_")] + was["gone"]
        mark = [json.dumps(q) for q in was["lights"]]
        row["poolLights"] = [q for q in row.get("poolLights", []) if json.dumps(q) not in mark]
        was["gone"] = [p for p in row["placements"] if any(a < p[1] < b and c < p[3] < d and (not n or re.search(n, p[0])) for a, b, c, d, n in m.drop)]
        row["placements"] = [p for p in row["placements"] if p not in was["gone"]] + m.rows
        was["lights"] = json.loads(json.dumps(m.lights))
        row["poolLights"] += was["lights"]
        if not row["poolLights"]:
            del row["poolLights"]
        if was["terrain"] and not m.like:
            new, n = cut_ground(mid, was["terrain"], m) if m.cuts or m.bores or m.dim or m.low else (None, 0)
            row["terrain"] = new or was["terrain"]
            if n:
                print("%s: %d triangles taken out of %s" % (mid, n, was["terrain"]))
        if row == {"placements": []}:
            del ix[mid]
        events = game[mid]["event"]
        for k, (pos, r) in was["events"].items():
            events[k]["pos"] = list(pos)
            if r:
                events[k]["mdl"]["r"] = list(r)
        was["events"] = {}
        for k, x, z, *more in m.doors + m.lands:
            e = events[k]
            was["events"][k] = [list(e["pos"]), list(e["mdl"]["r"])]
            e["pos"][0], e["pos"][2] = int(x * 2), int(z * 2)
            if len(more) == 2:
                assert "dest" in e or "\"mapid\"" in json.dumps(e), (mid, k)
                e["mdl"]["r"] = [0, 1.0, 0, more[0], 1.5, more[1]]
            elif more[0] is not None:
                e["pos"][3] = more[0]
        was["put"] = [p for p in m.rows if not p[0].startswith("cm_")]
    return {k: v for k, v in old.items() if MAPS[k].skin}


def markers(text, game):
    """the floating quest marker keeps its own list of the ways out (gen_maps.marker_pass): the ones we moved, moved there too"""
    for mid, m in MAPS.items():
        for k, x, z, *more in m.doors:
            e = game[mid]["event"][k]
            to = re.search(r'"mapid": "(M\d+)"', json.dumps(e))
            line = re.search(r"^\t%s = (\[\[.*\]\])(,?\r?)$" % mid, text, re.M)
            if not to or not line:
                continue
            row = json.loads(line[1])
            a, b = e["mdl"]["r"][3], e["mdl"]["r"][5]
            at = [e["pos"][0] / 2., e["pos"][2] / 2.] + ([b, a] if e["pos"][3] % 2 else [a, b])
            for q in row:
                if q[0] == to[1]:
                    q[1:5] = at
            text = text[:line.start(1)] + json.dumps(row) + text[line.end(1):]
    return text


def build_worlds(mids):
    """the maps' .bw worlds with the walls of WALLS in them (the game compiles them: RokuganMapGen.sk)"""
    import os
    import time
    sys.path.insert(0, str(R / "tools"))
    import engine_lock
    import gen_maps as gm
    tool = Path(gm.TOOL)
    (tool / "tmp/rt_mapgen").mkdir(parents=True, exist_ok=True)
    jobs = []
    for mid in mids:
        row = gm.make(mid)[0].write()
        row["out"] = "tmp/rt_mapgen/cm_%s.bw" % mid
        jobs.append(row)
    job, log = tool / "tmp/rt_mapgen/job.json", tool / "tmp/rt_mapgen/cave_mouths.log"
    engine_lock.wait_free()
    job.write_text(json.dumps({"maps": jobs}), encoding="utf8")
    try:
        proc = engine_lock.launch([str(tool / "rpgcobo.exe"), "-testplay", "-map", mids[0], "[25,2,10,0]"], cwd=str(tool), log=str(log))
        t0 = time.time()
        while proc.poll() is None and time.time() - t0 < 240 and "RTMAPGEN done" not in log.read_text(errors="replace"):
            time.sleep(.3)
        engine_lock.stop(proc)
    finally:
        job.unlink(missing_ok=True)
    text = log.read_text(errors="replace")
    assert "RTMAPGEN done" in text and "RTMAPGEN error" not in text, text[-2000:]
    for mid in mids:
        os.replace(tool / ("tmp/rt_mapgen/cm_%s.bw" % mid), WORLDS / (mid + ".bw"))


def main():
    plan()
    ip, mp = ENV / "index.json", PROJECT / "data/map.json"
    raw, rawmap = ip.read_text(encoding="utf8"), mp.read_text(encoding="utf8")
    ix, game = json.loads(raw), json.loads(rawmap)
    walls = {k: solid_cells(m) for k, m in MAPS.items() if m.rocks and k not in ("M180", "M182")}     # (those two worlds
    #   are not made by gen_maps; their hills were walled where the new rock stands)
    walls.update({k + " open": way_cells(MAPS[k]) for k, v in list(walls.items()) if v})
    walls = json.dumps({k: v for k, v in sorted(walls.items()) if v}, separators=(",", ":")).replace('],"', '],\n"')
    old = rows(ix, game)
    mk = PROJECT / "plugin/rokugan/RokuganMarkerData.sk"
    rawmk = mk.read_bytes().decode("utf8")
    newmk = markers(rawmk, game)
    new = json.dumps(ix, ensure_ascii=False, indent=2 if raw.startswith("{\n") else None, separators=None if raw.startswith("{\n") else (",", ":"))
    newmap = json.dumps(game, ensure_ascii=False, indent=2)
    oldwalls = WALLS.read_text(encoding="utf8") if WALLS.exists() else "{}"
    stale = [n for n, b in MADE.items() if not (ENV / n).exists() or (ENV / n).read_bytes() != b]
    if "--check" in sys.argv:
        bad = ["%d files" % len(stale)] * bool(stale) + ["index.json"] * (new != raw) + ["map.json"] * (newmap != rawmap) + ["the quest markers"] * (newmk != rawmk) + ["the walls"] * (walls != oldwalls)
        print("cave mouths differ: " + ", ".join(bad) if bad else "cave mouths are up to date (%d maps)" % len(old))
        return sys.exit(1 if bad else 0)
    clash = [n for n in MADE if PRE + n in _A["entries"]]
    assert not clash, "a packed file has this name already: %s" % clash
    for f in [*ENV.glob("cm_*"), *ENV.glob("*_cm_ground.*"), *(ENV / "tex").glob("cm_*")]:
        if f.relative_to(ENV).as_posix() not in MADE:
            f.unlink()
    for n, b in MADE.items():
        (ENV / n).write_bytes(b)
    ip.write_text(new, encoding="utf8", newline="")
    mp.write_text(newmap, encoding="utf8", newline="")
    mk.write_bytes(newmk.encode("utf8"))
    BASE.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf8", newline="")
    a, b = json.loads(oldwalls), json.loads(walls)
    changed = sorted({k[:4] for k in {*a, *b} if a.get(k) != b.get(k)})
    print("%d maps, %d files, %.1f MB; walls differ on %d maps" % (len(old), len(MADE), sum(map(len, MADE.values())) / 1e6, len(changed)))
    if changed and "--noworlds" not in sys.argv:
        WALLS.write_text(walls, encoding="utf8", newline="")
        try:
            build_worlds(changed)
        except BaseException:
            WALLS.write_text(oldwalls, encoding="utf8", newline="")          # (so that the next run builds them)
            raise


if __name__ == "__main__":
    main()
