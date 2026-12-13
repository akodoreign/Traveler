"""The title screen's harbour city on a slow dusk bay (map M000).

The user (2026-12-12): "design a new title screen - let's use [a] slow water bay ... should be grand and animated, nice to
just kinda stare at while at start menu." An original harbour city in the spirit of a hand-painted map: a calm bay
with junks and sampans under tan sails, long piers, canals under arched bridges, walled districts of dark kawara
roofs (the Crab-town recipe: plaster, dark timber, fitted kawara) climbing to a castle and a temple hill, pagoda
watchtowers at the water's edge, a torii standing in the water, and pine hills fading into haze.

Run with the Comfy 3D Python:
    C:/AI/comfy-3d/venv/Scripts/python.exe -E build_title_harbour.py            # build into ./stage
    C:/AI/comfy-3d/venv/Scripts/python.exe -E build_title_harbour.py --install  # build, then install (see README)

Design coordinates are local (bay centre near the origin); OFFSET moves everything onto M000's 64 x 64 m map.
"""
from hashlib import sha256
from math import atan2, cos, pi, radians, sin, tan
import json
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

import harbour_mesh as hm
from harbour_mesh import Mesh, PREFIX, STAGE, LIVE, smoothstep

OFFSET = np.array([32.0, 0.0, 32.0])
RNG = np.random.default_rng(20261212)
ROOT = hm.REPO

# ------------------------------------------------------------------ the land raster (1 m)
X0, X1, Z0, Z1 = -320, 320, -220, 640
XS = np.arange(X0, X1 + 1, 1.0)
ZS = np.arange(Z0, Z1 + 1, 1.0)
GX, GZ = np.meshgrid(XS, ZS)                      # [iz, ix]


def seg_dist(px, pz, a, b):
    ax, az = a
    bx, bz = b
    vx, vz = bx - ax, bz - az
    t = np.clip(((px - ax) * vx + (pz - az) * vz) / (vx * vx + vz * vz), 0, 1)
    return np.hypot(px - ax - t * vx, pz - az - t * vz)


def poly_dist(px, pz, pts):
    return np.min([seg_dist(px, pz, pts[i], pts[i + 1]) for i in range(len(pts) - 1)], axis=0)


def shore_west(z):
    return -60 - 26 * smoothstep(-30, 130, z) + 7 * np.sin(z / 31.) + 3 * np.sin(z / 9. + 1.)


def shore_north(x):
    return 120 + 8 * np.sin(x / 27.) + 4 * np.sin(x / 10. + 2.) - 10 * smoothstep(40, 120, x)


HEADLAND = [(96, 8), (112, 40), (138, 92), (190, 150), (300, 190)]
WEST_CANALS = [(2.0, 4.2), (74.0, 4.2)]           # (z, half width) running west from the shore
NORTH_CANAL = (-24.0, 4.2)                        # (x, half width) running north from the shore
ISLET = (52.0, 36.0, 11.0)
BREAKWATER = [(-66, -16), (-30, -22)]


def land_mask():
    west = GX < shore_west(GZ)
    north = (GZ > shore_north(GX)) & (GX < 160)
    head = poly_dist(GX, GZ, HEADLAND) < 30 + 6 * np.sin(GZ / 17.)
    east = (GX > 170) & (GZ > 120)
    isle = np.hypot(GX - ISLET[0], GZ - ISLET[1]) < ISLET[2] + 1.5 * np.sin(np.arctan2(GZ - ISLET[1], GX - ISLET[0]) * 3)
    mole = poly_dist(GX, GZ, BREAKWATER) < 3.5
    land = west | north | head | east | isle | mole
    canal = np.zeros_like(land)
    for zc, hw in WEST_CANALS:
        canal |= (np.abs(GZ - zc) < hw) & (GX > -205) & (GX < -40)
    xc, hw = NORTH_CANAL
    canal |= (np.abs(GX - xc) < hw) & (GZ < 245) & (GZ > 80)
    return land & ~canal, canal, isle, mole


def districts():
    """Masks: c = city (terraced, paved), wild = hills, and which city each cell belongs to."""
    w = (GX < -40) & (GZ > -200) & (GZ < 190) & (GX > -250)
    n = (GZ > 90) & (GZ < 345) & (GX > -150) & (GX < 140)
    return w, n


def heightfield():
    land, canal, isle, mole = land_mask()
    dl = distance_transform_edt(land)               # distance into the land
    dw = distance_transform_edt(~land)              # distance out over the water
    wdist, ndist = districts()
    rng = np.random.default_rng(7)
    n1 = fbm(GX.shape, 38, rng)
    n2 = fbm(GX.shape, 9, rng)
    # terraced city: quays at 1.9 m, then 3 m terraces with stone faces
    slope = np.where(ndist & ~wdist, .14, .11)
    t = np.maximum(dl - 13, 0) * slope
    q = t / 3.2
    terr = 1.9 + 3.2 * (np.floor(q) + smoothstep(.86, 1.0, q - np.floor(q)))
    # wild hills behind the city and on the headland
    hills = 1.9 + np.maximum(dl - 6, 0) * .22 + 7 * n1 * smoothstep(10, 60, dl)
    north_rise = np.maximum(GZ - 330, 0) / 280.
    mountains = north_rise ** 1.4 * 150 * (1 + .22 * n1) + 16 * smoothstep(300, 420, GZ) * (1 + .3 * n2)
    west_rise = (np.maximum(-GX - 235, 0) / 85.) ** 1.3 * 70 * (1 + .2 * n1)
    head_hill = 34 * np.exp(-((GX - 150) ** 2 + (GZ - 112) ** 2) / (2 * 42. ** 2)) + 26 * np.exp(-((GX - 230) ** 2 + (GZ - 200) ** 2) / (2 * 60. ** 2))
    city = (wdist | ndist).astype(float)
    city = gaussian_filter(city, 6)
    h = city * terr + (1 - city) * hills
    h = h + mountains + west_rise + head_hill * (1 - city)
    # the castle mound and the temple hill
    castle = (58.0, 286.0)
    temple = (-150.0, 238.0)
    for (cx, cz), r, top in ((castle, 34, 34.0), (temple, 30, 30.0)):
        d = np.hypot(GX - cx, GZ - cz)
        h = np.maximum(h, top - np.clip(d - r, 0, None) * .8)
    # islet hill, breakwater, steep headland cliffs
    di = np.hypot(GX - ISLET[0], GZ - ISLET[1])
    h = np.where(isle, 1.6 + 5.5 * smoothstep(ISLET[2], 2, di), h)
    h = np.where(mole & ~isle, 2.1, h)
    # under water: shelving bed
    bed = -np.minimum(1.2 + dw * .10 + .8 * n2, 9.0)
    h = np.where(land, np.maximum(h, 1.0), bed)
    # canals: stone-walled channels
    h = np.where(canal, -1.6, h)
    return h, land, canal, dl, dw, wdist, ndist, isle, mole, n1, n2, castle, temple


def fbm(shape, scale, rng):
    return hm.fbm(shape, scale, rng)


def sample(field, x, z):
    """Bilinear sample of a raster at design coordinates."""
    fx = (np.asarray(x, float) - X0)
    fz = (np.asarray(z, float) - Z0)
    return map_coordinates(field, [np.atleast_1d(fz), np.atleast_1d(fx)], order=1, mode="nearest")


# ------------------------------------------------------------------ palette (sRGB targets, deep and saturated)
PAL = {
    "paving": (172, 142, 104), "street": (128, 98, 74), "garden": (58, 92, 40), "quay": (74, 84, 106), "wall": (62, 72, 98),
    "turf": (60, 104, 40), "turf_lit": (92, 128, 44), "forest": (34, 66, 34), "rock": (104, 78, 68),
    "cliff": (82, 70, 84), "sand": (196, 160, 104), "bed": (40, 70, 70), "mountain": (44, 78, 58),
    "mountain_rock": (70, 74, 112),
}


def grid_axis(lo, hi, dense_lo, dense_hi, step, far_step):
    """Variable-spacing axis: `step` inside the dense band, growing to `far_step` outside."""
    pts = [dense_lo]
    while pts[-1] < dense_hi:
        pts.append(pts[-1] + step)
    a = pts[-1]
    s = step
    while a < hi:
        s = min(far_step, s * 1.25)
        a += s
        pts.append(a)
    b = dense_lo
    s = step
    while b > lo:
        s = min(far_step, s * 1.25)
        b -= s
        pts.insert(0, b)
    return np.array(pts)


# district street grids: (origin x, z), yaw, (extent u, v), (block u, v)
PLANS = [
    ((-150, 30), radians(4), (200, 330), (30, 22)),
    ((-15, 220), radians(-3), (280, 230), (28, 21)),
]


def street_mask(x, z, wdist, ndist):
    """1 on the district streets (the block edges of PLANS), 0 in the block interiors (gardens and yards)."""
    out = np.zeros(np.shape(x))
    for k, ((ox, oz), yaw, (eu, ev), (bu, bv)) in enumerate(PLANS):
        c, s = cos(yaw), sin(yaw)
        dx, dz = x - ox, z - oz
        u = c * dx - s * dz + eu / 2
        v = s * dx + c * dz + ev / 2
        du = np.abs(((u + bu / 2) % bu) - bu / 2)
        dv = np.abs(((v + bv / 2) % bv) - bv / 2)
        inside = (u > -3) & (u < eu + 3) & (v > -3) & (v < ev + 3)
        st = np.minimum(du, dv) < 2.4
        mask = (wdist if k == 0 else ndist)
        out = np.maximum(out, (st & inside & (mask > .5)).astype(float))
    return out


def build_land(H):
    h, land, canal, dl, dw, wdist, ndist, isle, mole, n1, n2, castle, temple = H
    xs = grid_axis(X0, X1, -210, 200, 2.0, 12.0)
    zs = grid_axis(Z0, Z1, -60, 360, 2.0, 12.0)
    xs = xs[(xs >= X0) & (xs <= X1)]
    zs = zs[(zs >= Z0) & (zs <= Z1)]
    GXg, GZg = np.meshgrid(xs, zs)
    hg = sample(h, GXg.ravel(), GZg.ravel()).reshape(GXg.shape)
    landg = sample(land.astype(float), GXg.ravel(), GZg.ravel()).reshape(GXg.shape)
    cityg = sample((wdist | ndist).astype(float), GXg.ravel(), GZg.ravel()).reshape(GXg.shape)
    n1g = sample(n1, GXg.ravel(), GZg.ravel()).reshape(GXg.shape)
    n2g = sample(n2, GXg.ravel(), GZg.ravel()).reshape(GXg.shape)
    dlg = sample(dl, GXg.ravel(), GZg.ravel()).reshape(GXg.shape)
    # slope
    gz_, gx_ = np.gradient(hg, zs, xs)
    slope = np.degrees(np.arctan(np.hypot(gx_, gz_)))
    # colour field
    col = np.zeros(hg.shape + (3,))
    turf = np.array(PAL["turf"], float)
    lit = np.array(PAL["turf_lit"], float)
    t = np.clip(.5 + .35 * n2g, 0, 1)[..., None]
    base = turf * (1 - t) + lit * t
    forest = np.array(PAL["forest"], float)
    fmask = np.clip((hg - 8) / 10, 0, 1) * (1 - cityg) * np.clip(.6 + .5 * n1g, 0, 1)
    base = base * (1 - fmask[..., None]) + forest * fmask[..., None]
    mount = np.clip((hg - 40) / 60, 0, 1)[..., None]
    base = base * (1 - mount) + np.array(PAL["mountain"], float) * mount
    street = np.array(PAL["paving"], float) * (1 + .06 * n2g[..., None])
    stg = street_mask(GXg, GZg, sample(wdist.astype(float), GXg.ravel(), GZg.ravel()).reshape(GXg.shape),
                      sample(ndist.astype(float), GXg.ravel(), GZg.ravel()).reshape(GXg.shape))
    stg = np.maximum(stg, (dlg < 12) * 1.0)
    garden = np.array(PAL["garden"], float) * (1 + .10 * n1g[..., None]) + np.array((14, 8, -6)) * n2g[..., None]
    city_col = garden * (1 - stg[..., None]) + street * stg[..., None]
    citym = np.clip(cityg * 1.0, 0, 1)[..., None]
    col = base * (1 - citym) + city_col * citym
    steep = np.where(cityg > .5, smoothstep(28, 42, slope), smoothstep(44, 60, slope))[..., None]
    rockc = np.where((cityg > .5)[..., None], np.array(PAL["wall"], float), np.array(PAL["rock"], float))
    rockc = np.where((hg > 40)[..., None], np.array(PAL["mountain_rock"], float), rockc)
    col = col * (1 - steep) + rockc * steep
    beach = (landg > .5) & (hg < 2.6) & (cityg < .3)
    col[beach] = np.array(PAL["sand"], float) * (1 + .05 * n2g[beach][..., None])
    quay = (landg > .5) & (cityg > .5) & (dlg < 3.5)
    col[quay] = np.array(PAL["quay"], float)
    under = landg < .5
    depth = np.clip(-hg, 0, 9)[..., None]
    col[under] = (np.array([96, 112, 84], float) * (1 - depth / 9) + np.array(PAL["bed"], float) * (depth / 9))[under]
    # contact shade at the feet of slopes (darker toward the bottom of each step)
    grey = col.mean(-1, keepdims=True)                       # deepen: push the field away from grey (user: never washed out)
    col = np.clip(grey + (col - grey) * 1.35, 0, 255)
    foot = gaussian_filter(np.clip(slope - 30, 0, 30) / 30, 1.2)
    col *= (1 - .22 * np.clip(foot, 0, 1))[..., None]
    # materials
    mat = np.full(hg.shape, "turf", dtype=object)
    mat[(citym[..., 0] > .5) & (stg > .5)] = "paving"
    mat[steep[..., 0] > .5] = "rock"
    mat[beach | under] = "earth"
    mat[quay] = "paving"
    mesh = Mesh()
    nz, nx = hg.shape
    reps = {"turf": 7.0, "paving": 5.0, "rock": 9.0, "earth": 8.0}
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            pts = [(xs[ix], hg[iz, ix], zs[iz]), (xs[ix + 1], hg[iz, ix + 1], zs[iz]),
                   (xs[ix + 1], hg[iz + 1, ix + 1], zs[iz + 1]), (xs[ix], hg[iz + 1, ix], zs[iz + 1])]
            if max(p[1] for p in pts) < -2.5 and min(p[0] for p in pts) > -60 and max(p[0] for p in pts) < 200 \
                    and zs[iz] < 115:
                pass                                                 # (bed under the open bay is still drawn)
            m = mat[iz, ix]
            r = reps[m]
            if m == "rock":
                # wall faces: map along the dominant horizontal axis so stone courses run level
                uv = [(p[0] / r + p[2] / r, p[1] / r) for p in pts]
            else:
                uv = [(p[0] / r, p[2] / r) for p in pts]
            c = np.array([col[iz, ix], col[iz, ix + 1], col[iz + 1, ix + 1], col[iz + 1, ix]]) / hm.MEAN
            mesh.quad(pts, uv, c, m, out=(0, 1, 0))
    return mesh, (xs, zs, hg)


# ------------------------------------------------------------------ water
def build_water(H):
    h = H[0]
    mesh = Mesh()
    xs = grid_axis(-1400, 1400, -240, 260, 6.0, 120.0)
    zs = grid_axis(-1400, 1400, -200, 260, 6.0, 120.0)
    deep = np.array([4, 38, 84], float)
    mid = np.array([4, 70, 100], float)
    shallow = np.array([14, 110, 108], float)
    glint = np.array([226, 160, 92], float)
    def colour(x, z):
        inside = (x > X0) & (x < X1) & (z > Z0) & (z < Z1)
        d = np.where(inside, -sample(h, np.clip(x, X0, X1), np.clip(z, Z0, Z1)), 12.0)
        d = np.clip(d, 0, 12)
        a = np.clip(d / 4.0, 0, 1)[..., None]
        b = np.clip((d - 4) / 6.0, 0, 1)[..., None]
        c = shallow * (1 - a) + mid * a
        c = c * (1 - b) + deep * b
        # the low sun's road on the water: a soft band from the west, toward the eye
        band = np.exp(-((z - (60 + .18 * x)) / 70.) ** 2) * smoothstep(240, -120, x) * .30
        c = c * (1 - band[..., None]) + glint * band[..., None]
        far = smoothstep(320, 900, np.hypot(x, z - 60))[..., None]
        return c * (1 - far) + np.array([168, 150, 150], float) * far      # into the amber haze, not a dark rim
    GXw, GZw = np.meshgrid(xs, zs)
    cg = colour(GXw.ravel(), GZw.ravel()).reshape(GXw.shape + (3,))
    tile = 18.0
    for iz in range(len(zs) - 1):
        for ix in range(len(xs) - 1):
            x0, x1, z0, z1 = xs[ix], xs[ix + 1], zs[iz], zs[iz + 1]
            # skip cells fully above the land (well inland)
            if (x0 > X0 and x1 < X1 and z0 > Z0 and z1 < Z1):
                hs = sample(h, [x0, x1, x1, x0, (x0 + x1) / 2], [z0, z0, z1, z1, (z0 + z1) / 2])
                if hs.min() > 1.0:
                    continue
            pts = [(x0, 0.0, z0), (x1, 0.0, z0), (x1, 0.0, z1), (x0, 0.0, z1)]
            uv = [(p[0] / tile, p[2] / tile) for p in pts]
            c = np.array([cg[iz, ix], cg[iz, ix + 1], cg[iz + 1, ix + 1], cg[iz + 1, ix]]) / .80
            mesh.quad(pts, uv, c, "bay", out=(0, 1, 0))
    return mesh


# ------------------------------------------------------------------ buildings (the Crab-town recipe)
ROOFS = [(22, 46, 104), (26, 36, 72), (34, 40, 66), (34, 36, 100), (18, 54, 112), (44, 48, 70), (24, 42, 88)]
PLASTERS = [(215, 173, 116), (222, 186, 132), (206, 160, 104), (228, 206, 166), (210, 178, 136)]
WOODS = [(43, 34, 43), (58, 40, 32), (50, 34, 28), (38, 30, 34)]
STONE = (62, 74, 100)
KURA_WHITE = (232, 226, 210)
VERMILION = (176, 46, 30)
LAMP = (255, 176, 92)


def tint(c, k=.08, rng=RNG):
    return np.clip(np.asarray(c, float) * (1 + rng.uniform(-k, k, 3) * .5 + rng.uniform(-k, k)), 0, 255)


def roof(mesh, x0, z0, y, width, depth, rise, woodc, tilec, courses=5, rafter=.0):
    """Gable kawara roof, ridge along x over [x0, x0+width], eaves at z0 and z0+depth (build_clan_castles.roof, with
    fewer courses and no per-rafter boxes for a distant city)."""
    half = depth / 2
    zc = z0 + half
    course = half / courses

    def height(d):
        t = d / half
        return y + rise * (t ** 1.64) - .095 * sin(pi * t) * (depth / 6)
    for side in (-1, 1):
        for row in range(courses):
            a, b = row * course, (row + 1) * course
            za, zb = zc + side * (half - a), zc + side * (half - b)
            ra, rb = .22 * (1 - a / half), .22 * (1 - b / half)
            ya, yb = height(a), height(b)
            pts = [(x0 - ra, ya, za), (x0 + width + ra, ya, za), (x0 + width + rb, yb, zb), (x0 - rb, yb, zb)]
            uv = [(p[0] / 2.4, k / 6.0) for k, p in zip((0, 0, 1, 1), pts)]
            mesh.quad(pts, uv, tilec / hm.MEAN, "kawara", out=(0, 1, 0))
            mesh.box((x0 - ra, ya - .05, za - .05 if side > 0 else za - .03), (width + 2 * ra, .09, .08),
                     tilec * .72 / hm.MEAN, "kawara", 1.2, skip=("-y",))
        eave = zc + side * half
        mesh.box((x0 - .26, y - .22, eave - .09), (width + .52, .16, .18), woodc / hm.MEAN, "wood", 1.5)
    ry = y + rise
    mesh.box((x0 - .3, ry - .06, zc - .14), (width + .6, .24, .28), tilec * .62 / hm.MEAN, "kawara", 1.4)
    for end in (x0 - .34, x0 + width + .14):
        mesh.box((end, ry + .02, zc - .17), (.2, .34, .34), tilec * .55 / hm.MEAN, "kawara", 1.1)
    # gable ends: plaster triangles under the roof (as two quads, the apex one degenerate)
    for gx, out in ((x0, -1), (x0 + width, 1)):
        pts = [(gx, y, z0 + .05), (gx, y, z0 + depth - .05), (gx, ry - .1, zc + .001), (gx, ry - .1, zc)]
        mesh.quad(pts, [(0, 0), (1, 0), (.5, 1), (.5, 1)], woodc * 1.4 / hm.MEAN, "wood", out=(out, 0, 0))


def hip_roof(mesh, x0, z0, y, w, d, rise, woodc, tilec, courses=5):
    """Hipped kawara roof over [x0, x0+w] x [z0, z0+d] (overhang included), ridge along the longer side, a concave
    profile (steep at the ridge, flattening to the eaves), course lines from the texture, fascia, ridge and end tiles."""
    if d > w:                                                      # build along x, then turn
        sub = Mesh()
        hip_roof(sub, 0, 0, 0, d, w, rise, woodc, tilec, courses)
        mesh.extend(sub.transformed(-pi / 2, np.array([x0 + w, y, z0])))
        return
    rl = max(w - d * .9, w * .22)
    zc = z0 + d / 2
    rings = []
    for k in range(courses + 1):
        s = k / courses
        ix = s * (w - rl) / 2
        iz = s * d / 2 * .97
        hgt = y + rise * s ** 1.55
        rings.append((x0 + ix, x0 + w - ix, z0 + iz, z0 + d - iz, hgt))
    tc = np.asarray(tilec, float) / hm.MEAN
    for k in range(courses):
        a0, a1, b0, b1, ha = rings[k]
        c0, c1, e0, e1, hb = rings[k + 1]
        v0, v1 = 0.0, 1 / 6
        shade = 1 - .05 * (courses - k) / courses
        mesh.quad([(a0, ha, b0), (a1, ha, b0), (c1, hb, e0), (c0, hb, e0)],
                  [(a0 / 2.4, v0), (a1 / 2.4, v0), (c1 / 2.4, v1), (c0 / 2.4, v1)], tc * shade, "kawara", out=(0, 1, -1))
        mesh.quad([(a0, ha, b1), (a1, ha, b1), (c1, hb, e1), (c0, hb, e1)],
                  [(a0 / 2.4, v0), (a1 / 2.4, v0), (c1 / 2.4, v1), (c0 / 2.4, v1)], tc * shade, "kawara", out=(0, 1, 1))
        mesh.quad([(a0, ha, b0), (a0, ha, b1), (c0, hb, e1), (c0, hb, e0)],
                  [(b0 / 2.4, v0), (b1 / 2.4, v0), (e1 / 2.4, v1), (e0 / 2.4, v1)], tc * shade * .96, "kawara", out=(-1, 1, 0))
        mesh.quad([(a1, ha, b0), (a1, ha, b1), (c1, hb, e1), (c1, hb, e0)],
                  [(b0 / 2.4, v0), (b1 / 2.4, v0), (e1 / 2.4, v1), (e0 / 2.4, v1)], tc * shade * .96, "kawara", out=(1, 1, 0))
    # fascia under the eaves, the ridge cap with raised end tiles, and dark hip lines
    wc = np.asarray(woodc, float) / hm.MEAN
    mesh.box((x0, y - .24, z0), (w, .2, .12), wc, "wood", 1.5, skip=("+y",))
    mesh.box((x0, y - .24, z0 + d - .12), (w, .2, .12), wc, "wood", 1.5, skip=("+y",))
    mesh.box((x0, y - .24, z0), (.12, .2, d), wc, "wood", 1.5, skip=("+y",))
    mesh.box((x0 + w - .12, y - .24, z0), (.12, .2, d), wc, "wood", 1.5, skip=("+y",))
    r0, r1 = rings[-1][0], rings[-1][1]
    ry = rings[-1][4]
    mesh.box((r0 - .1, ry - .08, zc - .16), (r1 - r0 + .2, .3, .32), tc * .6, "kawara", 1.2)
    for ex in (r0 - .3, r1 + .02):
        mesh.box((ex, ry - .04, zc - .2), (.28, .5, .4), tc * .5, "kawara", 1.0)


def house(kind, w, d, rng):
    """A building in local coordinates: footprint [0,w] x [0,d], street front at z=0 (faces -z)."""
    m = Mesh()
    woodc = tint(WOODS[rng.integers(len(WOODS))], .1, rng)
    tilec = tint(ROOFS[rng.integers(len(ROOFS))], .12, rng)
    plaster = tint(PLASTERS[rng.integers(len(PLASTERS))], .06, rng)
    stone = tint(STONE, .1, rng)
    plinth = .5
    if kind == "kura":
        plaster = tint(KURA_WHITE, .03, rng)
        tilec = tint((34, 40, 56), .1, rng)
    floors = 2 if kind in ("kura", "tall") else 1
    wall_h = 2.7 * floors + (.4 if kind == "kura" else 0)
    m.box((-.2, -1.5, -.2), (w + .4, plinth + 1.5, d + .4), stone / hm.MEAN, "stone", 1.4, skip=("-y",))
    m.box((0, plinth, 0), (w, wall_h, d), plaster / hm.MEAN, "plaster", 2.0, skip=("-y", "+y"))
    if kind == "kura":                                                  # namako skirt: dark tile panels
        m.box((-.04, plinth, -.04), (w + .08, 1.1, d + .08), np.array((70, 76, 92)) / hm.MEAN, "stone", .7,
              skip=("-y", "+y"))
    else:                                                               # timber frame: posts and a top beam
        nposts = max(2, int(round(w / 1.8)) + 1)
        for k in range(nposts):
            px = k * (w - .22) / (nposts - 1)
            for pz in (-.05, d - .17):
                m.box((px, plinth, pz), (.22, wall_h, .22), woodc / hm.MEAN, "wood", .8, skip=("-y", "+y"))
        for pz in (-.07, d - .15):
            m.box((-.05, plinth + wall_h - .32, pz), (w + .1, .3, .22), woodc / hm.MEAN, "wood", 1.0)
        m.box((-.05, plinth + .02, -.08), (w + .1, 1.0, .1), woodc * 1.1 / hm.MEAN, "wood", .6)   # koshi lattice
        if floors == 2:
            m.box((-.06, plinth + 2.7, -.1), (w + .12, .22, .24), woodc / hm.MEAN, "wood", 1.0)
    lit = rng.random() < .62
    for face_z, out in ((-.03, -1), (d + .03, 1)):
        n = max(1, int(w / 2.6))
        for k in range(n):
            if rng.random() < .25:
                continue
            cx = (k + .5) * w / n
            y0 = plinth + (1.15 if kind != "kura" else 3.2)
            hgt = .95 if kind != "kura" else .6
            pts = [(cx - .5, y0, face_z), (cx + .5, y0, face_z), (cx + .5, y0 + hgt, face_z), (cx - .5, y0 + hgt, face_z)]
            if lit and kind != "kura":
                m.quad(pts, [(0, 0), (1, 0), (1, 1), (0, 1)], np.array(LAMP) * rng.uniform(.8, 1.0), "glow", out=(0, 0, out))
            else:
                m.quad(pts, [(0, 0), (1, 0), (1, 1), (0, 1)], np.array((214, 200, 170)) / hm.MEAN, "paper", out=(0, 0, out))
            if floors == 2 and kind != "kura":
                p2 = [(p[0], p[1] + 2.7, p[2]) for p in pts]
                m.quad(p2, [(0, 0), (1, 0), (1, 1), (0, 1)],
                       (np.array(LAMP) * .9) if (lit and rng.random() < .6) else np.array((214, 200, 170)) / hm.MEAN,
                       "glow" if (lit and rng.random() < .6) else "paper", out=(0, 0, out))
    top = plinth + wall_h
    rise = min(d * .36, 2.6) if kind != "kura" else d * .32
    if kind == "kura" or rng.random() < .28:
        roof(m, 0, -.45, top, w, d + .9, rise, woodc, tilec, courses=4 if d < 7 else 5)
    else:
        hip_roof(m, -.55, -.55, top, w + 1.1, d + 1.1, rise * 1.05, woodc, tilec, courses=5)
    if floors == 2 and kind != "kura":                                 # a pent eave (hisashi) over the shopfront
        y = plinth + 2.75
        pts = [(-.3, y - .55, -1.0), (w + .3, y - .55, -1.0), (w + .3, y, .02), (-.3, y, .02)]
        m.quad(pts, [(p[0] / 2.4, k) for k, p in zip((0, 0, 1, 1), pts)], tilec / hm.MEAN, "kawara", out=(0, 1, -.4))
        m.box((-.3, y - .62, -1.06), (w + .6, .1, .1), woodc / hm.MEAN, "wood", 1.0)
    return m


def hall(w, d, rng, vermilion=False, tiers=1, plinth=1.2, copper=False):
    """A temple or keep hall: stone podium, posts, plaster, a big roof; tiers > 1 stacks set-back storeys."""
    m = Mesh()
    woodc = np.array(VERMILION if vermilion else (48, 34, 30), float)
    tilec = np.array((46, 108, 92) if copper else (30, 44, 70), float)
    stone = np.array(STONE, float)
    m.box((-.8, -2, -.8), (w + 1.6, plinth + 2, d + 1.6), stone / hm.MEAN, "stone", 1.6, skip=("-y",))
    y = plinth
    for t in range(tiers):
        inset = t * min(w, d) * .14
        ww, dd = w - 2 * inset, d - 2 * inset
        hgt = 4.2 if t == 0 else 3.4
        m.box((inset, y, inset), (ww, hgt, dd), np.array((226, 204, 160)) / hm.MEAN, "plaster", 2.0, skip=("-y", "+y"))
        n = max(2, int(ww / 2.2) + 1)
        for k in range(n):
            px = inset + k * (ww - .34) / (n - 1)
            for pz in (inset - .1, inset + dd - .24):
                m.box((px, y, pz), (.34, hgt, .34), woodc / hm.MEAN, "wood", .8, skip=("-y",))
        for k in range(n - 1):
            cx = inset + (k + .5) * (ww - .34) / (n - 1) + .17
            pts = [(cx - .7, y + 1.0, inset - .05), (cx + .7, y + 1.0, inset - .05), (cx + .7, y + 2.6, inset - .05),
                   (cx - .7, y + 2.6, inset - .05)]
            m.quad(pts, [(0, 0), (1, 0), (1, 1), (0, 1)], np.array(LAMP) * .85, "glow", out=(0, 0, -1))
        y += hgt
        hip_roof(m, inset - 1.3, inset - 1.3, y, ww + 2.6, dd + 2.6, min(dd * .42, 5.0), woodc * .8, tilec, courses=6)
        y += min(dd * .34, 4.4) * .55
    return m


def wall_run(mesh, a, b, y, height=2.2, rng=RNG):
    """A compound wall: stone base, plaster, kawara cap, from a to b (x, z) at base height y."""
    ax, az = a
    bx, bz = b
    L = np.hypot(bx - ax, bz - az)
    yaw = -atan2(bz - az, bx - ax)
    seg = Mesh()
    seg.box((0, -1.0, -.35), (L, 1.6, .7), np.array(STONE) / hm.MEAN, "stone", 1.2, skip=("-y",))
    seg.box((0, .6, -.25), (L, height - .6, .5), np.array((226, 206, 168)) / hm.MEAN, "plaster", 2.0, skip=("-y",))
    seg.box((-.05, height, -.5), (L + .1, .12, 1.0), np.array((32, 44, 70)) / hm.MEAN, "kawara", 1.2)
    seg.box((-.05, height + .12, -.14), (L + .1, .2, .28), np.array((26, 34, 54)) / hm.MEAN, "kawara", 1.2)
    mesh.extend(seg.transformed(yaw, np.array([ax, y, az])))


def bridge(mesh, cx, cz, span, yaw, width=3.4, arch=1.6, vermilion=True, deck_y=1.9):
    """An arched (taiko) bridge across x from -span/2 to span/2 at (cx, cz)."""
    b = Mesh()
    col = np.array(VERMILION if vermilion else (70, 48, 36), float)
    deck = np.array((120, 84, 58), float)
    n = 10
    xs = np.linspace(-span / 2, span / 2, n + 1)
    ys = deck_y - .1 + arch * (1 - (2 * xs / span) ** 2)
    for i in range(n):
        x0, x1, y0, y1 = xs[i], xs[i + 1], ys[i], ys[i + 1]
        b.quad([(x0, y0, -width / 2), (x1, y1, -width / 2), (x1, y1, width / 2), (x0, y0, width / 2)],
               [(x0 / 2, 0), (x1 / 2, 0), (x1 / 2, 1), (x0 / 2, 1)], deck / hm.MEAN, "deck", out=(0, 1, 0))
        b.quad([(x0, y0 - .45, -width / 2), (x1, y1 - .45, -width / 2), (x1, y1 - .45, width / 2), (x0, y0 - .45, width / 2)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], deck * .6 / hm.MEAN, "deck", out=(0, -1, 0))
        for side in (-1, 1):
            z = side * width / 2
            b.quad([(x0, y0 - .45, z), (x1, y1 - .45, z), (x1, y1, z), (x0, y0, z)], [(0, 0), (1, 0), (1, 1), (0, 1)],
                   col / hm.MEAN, "wood", out=(0, 0, side))
            b.quad([(x0, y0 + .85, z - .06 * side), (x1, y1 + .85, z - .06 * side), (x1, y1 + .97, z - .06 * side),
                    (x0, y0 + .97, z - .06 * side)], [(0, 0), (1, 0), (1, 1), (0, 1)], col / hm.MEAN, "wood", out=(0, 0, side))
            b.box((x0 - .07, y0, z - .07 - .06 * side), (.14, .97, .14), col / hm.MEAN, "wood", .5)
    for x in (xs[0], xs[-1]):
        for side in (-1, 1):
            b.box((x - .2, -1.5, side * width / 2 - .2), (.4, deck_y + 1.6, .4), col * .8 / hm.MEAN, "wood", .5)
    mesh.extend(b.transformed(yaw, np.array([cx, 0, cz])))


def pier(mesh, a, b, width=3.6, y=1.35, head=None):
    """A wooden pier on piles from a to b (x, z); head: (length, width) of a T-head at b."""
    ax, az = a
    bx, bz = b
    L = np.hypot(bx - ax, bz - az)
    yaw = -atan2(bz - az, bx - ax)
    p = Mesh()
    deck = np.array((132, 92, 62), float)
    piles = np.array((58, 44, 36), float)
    p.box((0, y - .25, -width / 2), (L, .25, width), deck / hm.MEAN, "deck", 1.2)
    for k in np.arange(0, L, 3.0):
        for side in (-1, 1):
            p.box((k, -2.5, side * (width / 2 - .1) - .16), (.32, y + 2.3, .32), piles / hm.MEAN, "wood", .5, skip=("-y",))
    if head:
        hl, hw = head
        p.box((L - hw / 2, y - .25, -hl / 2), (hw, .25, hl), deck / hm.MEAN, "deck", 1.2)
        for k in np.arange(-hl / 2, hl / 2 + .1, 3.0):
            for dx in (L - hw / 2, L + hw / 2 - .3):
                p.box((dx, -2.5, k - .16), (.32, y + 2.3, .32), piles / hm.MEAN, "wood", .5, skip=("-y",))
    mesh.extend(p.transformed(yaw, np.array([ax, 0, az])))
    return yaw, L


# ------------------------------------------------------------------ forest canopy (cheap crowns for distant hills)
def crown(mesh, x, y, z, r, hgt, col, rng):
    k = 7
    a0 = rng.uniform(0, 2 * pi)
    ring1 = [(x + r * cos(a0 + 2 * pi * i / k), y + hgt * .28, z + r * sin(a0 + 2 * pi * i / k)) for i in range(k)]
    ring2 = [(x + r * .62 * cos(a0 + .4 + 2 * pi * i / k), y + hgt * .70, z + r * .62 * sin(a0 + .4 + 2 * pi * i / k))
             for i in range(k)]
    top = (x, y + hgt, z)
    base = (x, y - .2, z)
    dark = col * .55
    for i in range(k):
        j = (i + 1) % k
        mesh.quad([ring1[i], ring1[j], ring2[j], ring2[i]], [(0, 0), (1, 0), (1, 1), (0, 1)],
                  np.array([col * .8, col * .8, col, col]) / hm.MEAN, "foliage",
                  out=(ring1[i][0] + ring1[j][0] - 2 * x, 0, ring1[i][2] + ring1[j][2] - 2 * z))
        mesh.quad([ring2[i], ring2[j], top, top], [(0, 0), (1, 0), (.5, 1), (.5, 1)],
                  np.array([col, col, col * 1.12, col * 1.12]) / hm.MEAN, "foliage",
                  out=(ring2[i][0] + ring2[j][0] - 2 * x, 1.5, ring2[i][2] + ring2[j][2] - 2 * z))
        mesh.quad([base, base, ring1[j], ring1[i]], [(.5, 0), (.5, 0), (1, 1), (0, 1)],
                  np.array([dark, dark, col * .8, col * .8]) / hm.MEAN, "foliage",
                  out=(ring1[i][0] + ring1[j][0] - 2 * x, -1, ring1[i][2] + ring1[j][2] - 2 * z))


# ------------------------------------------------------------------ boats (original, with tan battened sails)
def hull(m, L, beam, depth, woodc, trim, rng):
    """A junk hull along +x (bow at +x): square transom stern, raked bow, sheer rising to both ends."""
    n = 9
    xs = np.linspace(-L / 2, L / 2, n)
    t = (xs + L / 2) / L
    half = beam / 2 * np.clip(np.sin(np.clip(t, 0, 1) * pi * .92 + .22), .18, 1.0)
    half[-1] = .08
    sheer = depth * .55 + .55 * ((2 * t - 1) ** 2) * depth * .6
    keel = -depth * .45 * np.sin(np.clip(t, .03, .97) * pi) ** .5
    for i in range(n - 1):
        for side in (-1, 1):
            p = [(xs[i], keel[i], 0), (xs[i + 1], keel[i + 1], 0), (xs[i + 1], sheer[i + 1], side * half[i + 1]),
                 (xs[i], sheer[i], side * half[i])]
            mid = [(xs[i], keel[i] * .4 + sheer[i] * .0, side * half[i] * .92), (xs[i + 1], keel[i + 1] * .4, side * half[i + 1] * .92)]
            q1 = [p[0], p[1], mid[1], mid[0]]
            q2 = [mid[0], mid[1], p[2], p[3]]
            m.quad(q1, [(xs[i] / 2, 0), (xs[i + 1] / 2, 0), (xs[i + 1] / 2, .5), (xs[i] / 2, .5)], woodc * .7 / hm.MEAN,
                   "wood", out=(0, -.5, side))
            m.quad(q2, [(xs[i] / 2, .5), (xs[i + 1] / 2, .5), (xs[i + 1] / 2, 1), (xs[i] / 2, 1)], woodc / hm.MEAN,
                   "wood", out=(0, .1, side))
            # gunwale trim strip
            m.quad([(xs[i], sheer[i] - .18, side * half[i] * 1.01), (xs[i + 1], sheer[i + 1] - .18, side * half[i + 1] * 1.01),
                    (xs[i + 1], sheer[i + 1] + .02, side * half[i + 1] * 1.01), (xs[i], sheer[i] + .02, side * half[i] * 1.01)],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], trim / hm.MEAN, "wood", out=(0, 0, side))
        deck_y = min(sheer[i], sheer[i + 1]) - .15
        m.quad([(xs[i], deck_y, -half[i] * .95), (xs[i + 1], deck_y, -half[i + 1] * .95), (xs[i + 1], deck_y, half[i + 1] * .95),
                (xs[i], deck_y, half[i] * .95)], [(xs[i] / 1.5, 0), (xs[i + 1] / 1.5, 0), (xs[i + 1] / 1.5, 1), (xs[i] / 1.5, 1)],
               np.array((128, 92, 62)) / hm.MEAN, "deck", out=(0, 1, 0))
    # transom
    m.quad([(xs[0], keel[0], 0), (xs[0], keel[0], 0), (xs[0], sheer[0], half[0]), (xs[0], sheer[0], -half[0])],
           [(0, 0), (1, 0), (1, 1), (0, 1)], woodc * .9 / hm.MEAN, "wood", out=(-1, 0, 0))
    return xs, sheer, half


def sail(m, x, y0, hgt, width, rake, col, rng, panels=6, belly=.25):
    """A battened lug sail in the xy plane at mast x, double-sided, with a gentle belly toward +z."""
    for k in range(panels):
        v0, v1 = k / panels, (k + 1) / panels
        w0 = width * (.82 + .3 * v0)
        w1 = width * (.82 + .3 * v1)
        ya, yb = y0 + hgt * v0, y0 + hgt * v1
        xa = x + rake * v0 - w0 * .30
        xb = x + rake * v1 - w1 * .30
        bz0 = belly * sin(pi * (v0 * .9 + .05))
        bz1 = belly * sin(pi * (v1 * .9 + .05))
        pts = [(xa - w0 * .7, ya, bz0 * .3), (xa + w0 * .3, ya, bz0), (xb + w1 * .3, yb, bz1), (xb - w1 * .7, yb, bz1 * .3)]
        pts = [(p[0], p[1], p[2]) for p in pts]
        uv = [(0, v0), (1, v0), (1, v1), (0, v1)]
        m.quad(pts, uv, col, "sail", out=(0, 0, 1))
        m.quad(pts, uv, col * .9, "sail", out=(0, 0, -1))
    m.box((x - .09, y0 - 1.2, -.09), (.18, hgt + 1.6, .18), np.array((60, 44, 34)) / hm.MEAN, "wood", .4)


SAILS = [(255, 236, 200), (246, 214, 170), (236, 196, 150), (220, 150, 110), (250, 226, 190)]


def junk(kind, rng):
    m = Mesh()
    woodc = tint((78, 52, 36), .12, rng)
    trim = tint(rng.choice([(150, 44, 32), (40, 60, 98), (180, 140, 60), (60, 40, 30)]), .1, rng)
    sc = np.array(SAILS[rng.integers(len(SAILS))], float)
    if kind == "junk":
        L, beam, depth = 15.0, 4.4, 2.6
        xs, sheer, half = hull(m, L, beam, depth, woodc, trim, rng)
        y = sheer.min()
        # stern castle and cabin
        m.box((-L / 2 + .2, y - .2, -1.7), (3.8, 1.9, 3.4), tint((70, 50, 36)) / hm.MEAN, "wood", 1.0)
        roof(m, -L / 2 + .1, -2.0, y + 1.7, 4.0, 4.0, .9, woodc * .8, np.array((40, 48, 66)), courses=3)
        sail(m, .6, y + 1.2, 9.5, 5.4, -.6, sc, rng, panels=7)
        sail(m, 4.6, y + 1.0, 6.2, 3.6, -.4, sc * .97, rng, panels=5)
        sail(m, -4.2, y + 1.6, 4.4, 2.6, -.3, sc * .95, rng, panels=4)
    elif kind == "fisher":
        L, beam, depth = 8.5, 2.6, 1.4
        xs, sheer, half = hull(m, L, beam, depth, woodc, trim, rng)
        y = sheer.min()
        m.box((-L / 2 + .4, y - .1, -.9), (2.2, 1.1, 1.8), np.array((150, 120, 80)) / hm.MEAN, "deck", .8)   # mat awning
        sail(m, 1.0, y + .7, 5.6, 3.2, -.4, sc, rng, panels=5, belly=.18)
    else:                                                                       # "skiff": a small sail sampan
        L, beam, depth = 5.5, 1.6, .9
        xs, sheer, half = hull(m, L, beam, depth, woodc, trim, rng)
        y = sheer.min()
        sail(m, .6, y + .4, 3.4, 1.9, -.2, sc, rng, panels=4, belly=.12)
    return m


# ------------------------------------------------------------------ the scene plan
def place_town(H, rng):
    h, land, canal, dl, dw, wdist, ndist, isle, mole, n1, n2, castle, temple = H
    town = Mesh()
    lights = []
    lantern_spots = []
    count = {"house": 0, "tall": 0, "kura": 0}

    def ground_ok(cx, cz, w, d, yaw):
        c, s = cos(yaw), sin(yaw)
        xs, zs = [], []
        for u in (0, .5, 1):
            for v in (0, .5, 1):
                lx, lz = (u - .5) * w, (v - .5) * d
                xs.append(cx + c * lx + s * lz)
                zs.append(cz - s * lx + c * lz)
        hs = sample(h, xs, zs)
        lm = sample(land.astype(float), xs, zs)
        dls = sample(dl, xs, zs)
        if lm.min() < .99 or dls.min() < 6.0:
            return None
        if hs.max() - hs.min() > 1.1:
            return None
        return float(hs.max())

    occupied = np.zeros(GX.shape, bool)

    def free(cx, cz, w, d):
        r = int(max(w, d) / 2 + 1.2)
        ix, iz = int(cx - X0), int(cz - Z0)
        win = occupied[max(iz - r, 0):iz + r + 1, max(ix - r, 0):ix + r + 1]
        return not win.any()

    def claim(cx, cz, w, d):
        r = int(max(w, d) / 2 + .6)
        ix, iz = int(cx - X0), int(cz - Z0)
        occupied[max(iz - r, 0):iz + r + 1, max(ix - r, 0):ix + r + 1] = True

    def put(kind, cx, cz, w, d, yaw):
        y = ground_ok(cx, cz, w, d, yaw)
        if y is None or not free(cx, cz, w, d):
            return False
        b = house(kind, w, d, rng)
        c, s = cos(yaw), sin(yaw)
        lx, lz = -w / 2, -d / 2
        org = np.array([cx + c * lx + s * lz, y - .05, cz - s * lx + c * lz])
        town.extend(b.transformed(yaw, org))
        claim(cx, cz, w, d)
        count[kind if kind in count else "house"] += 1
        return True

    # landmarks first: castle, temple, islet shrine
    cx, cz = castle
    y = float(sample(h, cx, cz)[0])
    base = Mesh()
    base.box((-17, -8, -14), (34, 8 + 5.5, 28), np.array((70, 80, 104)) / hm.MEAN, "stone", 2.2, skip=("-y",))
    town.extend(base.transformed(0, np.array([cx, y, cz])))
    keep = hall(16, 12, rng, tiers=3, plinth=.8)
    town.extend(keep.transformed(0, np.array([cx - 8, y + 5.5, cz - 6])))
    for tx, tz in ((-15, -12), (15, -12), (-15, 12), (15, 12)):
        turret = hall(5, 5, rng, tiers=2, plinth=.4)
        town.extend(turret.transformed(0, np.array([cx + tx - 2.5, y + 5.5, cz + tz - 2.5])))
    for a, b in (((-30, -24), (30, -24)), ((30, -24), (30, 26)), ((-30, -24), (-30, 26))):
        wall_run(town, (cx + a[0], cz + a[1]), (cx + b[0], cz + b[1]), y - .2, rng=rng)
    claim(cx, cz, 64, 54)
    lights.append([cx, y + 9, cz - 8, 9.0, 2.6])
    tx, tz = temple
    y = float(sample(h, tx, tz)[0])
    main = hall(14, 10, rng, vermilion=True, copper=True, plinth=1.4)
    town.extend(main.transformed(0, np.array([tx - 7, y, tz - 2])))
    for a, b in (((-24, -18), (24, -18)), ((24, -18), (24, 22)), ((-24, 22), (24, 22)), ((-24, -18), (-24, 22))):
        wall_run(town, (tx + a[0], tz + a[1]), (tx + b[0], tz + b[1]), y - .2, rng=rng)
    claim(tx, tz, 52, 44)
    lights.append([tx, y + 3, tz - 4, 8.0, 2.4])
    ix_, iz_, ir = ISLET
    y = float(sample(h, ix_, iz_)[0])
    shrine = hall(5.5, 4.2, rng, vermilion=True, copper=True, plinth=.6)
    town.extend(shrine.transformed(0, np.array([ix_ - 2.75, y - .3, iz_ - 1.5])))
    lights.append([ix_, y + 2, iz_ - 3, 6.0, 2.2])

    # districts: rotated street grids
    for (ox, oz), yaw, (eu, ev), (bu, bv) in PLANS:
        c, s = cos(yaw), sin(yaw)
        for gu in np.arange(-eu / 2, eu / 2, bu):
            for gv in np.arange(-ev / 2, ev / 2, bv):
                # two rows of houses per block, fronts facing the streets on both long sides
                for row, face in ((0, 0.0), (1, pi)):
                    u = gu + 2.2
                    while u < gu + bu - 4:
                        w = rng.uniform(5.0, 8.6)
                        d = rng.uniform(5.6, 7.4)
                        kind = "tall" if rng.random() < .3 else "house"
                        lv = gv + 2.2 + d / 2 if row == 0 else gv + bv - 2.2 - d / 2
                        lu = u + w / 2
                        cx = ox + c * lu + s * lv
                        cz = oz - s * lu + c * lv
                        if rng.random() < .96:
                            put(kind, cx, cz, w, d, yaw + face)
                        u += w + rng.uniform(.2, .9)
    # quayside kura rows facing the water: walk the shore, warehouses set back 8-10 m
    edge = (land & (dl < 1.5)) & (wdist | ndist) & ~isle & ~mole
    ez, ex = np.nonzero(edge[::3, ::3])
    order = rng.permutation(len(ez))
    gz, gx = np.gradient(gaussian_filter(dl, 3))
    for k in order:
        x, z = XS[ex[k] * 3], ZS[ez[k] * 3]
        ixx, izz = int(x - X0), int(z - Z0)
        nx_, nz_ = gx[izz, ixx], gz[izz, ixx]
        if nx_ == 0 and nz_ == 0:
            continue
        ln = np.hypot(nx_, nz_)
        nx_, nz_ = nx_ / ln, nz_ / ln                                # into the land
        cx, cz = x + nx_ * 9.5, z + nz_ * 9.5
        w, d = rng.uniform(7, 11), rng.uniform(5.5, 7)
        if put("kura", cx, cz, w, d, yaw_toward(nx_, nz_)):
            lantern_spots.append((x + nx_ * 3.0, z + nz_ * 3.0))
    print("buildings:", count, "lantern spots", len(lantern_spots))
    return town, lights, lantern_spots, occupied


def yaw_toward(nx_, nz_):
    """Yaw that turns a building's front (local -z) to face away from (nx, nz), i.e. toward the water when (nx, nz)
    points into the land. Local -z after rotation by yaw is (-sin yaw, -cos yaw) in this convention."""
    # want (-sin y, -cos y) = (-nx, -nz)  ->  sin y = nx, cos y = nz
    return atan2(nx_, nz_)


def place_wharves(H, rng):
    h, land, canal, dl, dw, wdist, ndist, isle, mole, n1, n2, castle, temple = H
    w = Mesh()
    moor = []
    lanterns = []

    def shore_point(x, z, dx, dz, maxd=60):
        """Walk from (x, z) along (dx, dz) until land; returns the last water point."""
        for k in range(int(maxd)):
            if sample(land.astype(float), x + dx * k, z + dz * k)[0] > .5:
                return x + dx * (k - 1), z + dz * (k - 1)
        return None

    # west quay piers running east into the bay
    for z in (-36, 24, 46, 96, 112):
        p = shore_point(-20, z, -1, 0, 90)
        if not p:
            continue
        sx, sz = p
        L = rng.uniform(26, 42)
        a, b = (sx + 2.0, sz), (sx + L, sz)
        pier(w, a, b, head=(10, 3.6) if rng.random() < .6 else None)
        moor.append((a, b))
        lanterns += [(sx + 2 + k, sz + 2.2) for k in np.arange(6, L, 11)]
    # north quay piers running south
    for x in (-60, 0, 40, 84):
        p = shore_point(x, 60, 0, 1, 90)
        if not p:
            continue
        sx, sz = p
        L = rng.uniform(24, 38)
        a, b = (sx, sz + 2.0), (sx, sz - L)
        pier(w, a, b, head=(9, 3.6) if rng.random() < .6 else None)
        moor.append((a, b))
        lanterns += [(sx + 2.2, sz - k) for k in np.arange(6, L, 11)]
    # bridges over the canals
    for zc, hw in WEST_CANALS:
        for x in np.arange(-190, -60, 34):
            if sample(canal.astype(float), x, zc)[0] > .5:
                y = float(max(sample(h, x, zc - hw - 2)[0], sample(h, x, zc + hw + 2)[0]))
                bridge(w, x, zc, 2 * hw + 3.0, -pi / 2, deck_y=y, vermilion=rng.random() < .5)
    xc, hw = NORTH_CANAL
    for z in np.arange(140, 240, 30):
        if sample(canal.astype(float), xc, z)[0] > .5:
            y = float(max(sample(h, xc - hw - 2, z)[0], sample(h, xc + hw + 2, z)[0]))
            bridge(w, xc, z, 2 * hw + 3.0, 0.0, deck_y=y, vermilion=rng.random() < .5)
    # the long arched bridge to the islet
    bridge(w, ISLET[0] - 2, ISLET[1] + 18, 16.0, -pi / 2, width=2.8, arch=2.4, vermilion=True, deck_y=1.6)
    return w, moor, lanterns


def forest(H, occupied, rng):
    h, land, canal, dl, dw, wdist, ndist, isle, mole, n1, n2, castle, temple = H
    m = Mesh()
    n = 0
    tries = 0
    while n < 5200 and tries < 90000:
        tries += 1
        x = rng.uniform(-300, 300)
        z = rng.uniform(-200, 600)
        ix, iz = int(x - X0), int(z - Z0)
        if not land[iz, ix] or occupied[iz, ix]:
            continue
        y = h[iz, ix]
        city = wdist[iz, ix] or ndist[iz, ix]
        dens = .25 + .75 * np.clip((y - 6) / 14, 0, 1)
        if city:
            dens = .55
        if dl[iz, ix] < 4:
            dens *= .1
        if y > 150:
            dens *= .3
        if rng.random() > dens * (.6 + .5 * n1[iz, ix]):
            continue
        r = rng.uniform(2.2, 4.2) * (1 + .5 * smoothstep(100, 400, z))
        hgt = r * rng.uniform(1.3, 1.9)
        palette = [(30, 66, 34), (38, 76, 36), (26, 58, 38), (46, 84, 40), (34, 70, 46)]
        if city:
            r *= .62
            hgt = r * rng.uniform(1.1, 1.5)
            palette = [(44, 88, 40), (56, 98, 42), (150, 52, 36), (36, 78, 44), (176, 96, 120), (48, 92, 52)]
        col = tint(palette[rng.integers(len(palette))], .1, rng)
        crown(m, x, y + rng.uniform(.5, 1.5), z, r, hgt, col, rng)
        n += 1
    print("crowns", n)
    return m


def boats_plan(moor, rng):
    """Moored boats along the piers, anchored junks in the roads, and a few sailing slow loops round the bay."""
    rows = []
    moored = ["tortoise_prop_sampan", "yr400_prop_sampan", "floating_flowers_work_skiff", f"{PREFIX}_skiff",
              f"{PREFIX}_fisher"]
    for a, b in moor:
        ax, az = a
        bx, bz = b
        L = np.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        yaw = atan2(-uz, ux)                                          # bow along the pier (+x local -> (ux, uz))
        for k in np.arange(6, L - 3, rng.uniform(5.5, 8)):
            for side in (-1, 1):
                if rng.random() < .45:
                    continue
                off = 3.6 if side else 0
                nx, nz = -uz * side, ux * side
                model = moored[rng.integers(len(moored))]
                sc = 1.0
                x, z = ax + ux * k + nx * off, az + uz * k + nz * off
                rows.append([model, x, 0.0, z, sc, yaw + (pi if rng.random() < .5 else 0) + rng.uniform(-.08, .08),
                             .05, .035, rng.uniform(4.5, 6.5), rng.uniform(0, 2 * pi)])
    # boats at anchor scattered over the roads (the reference's many small junks and sampans)
    kinds = ["junk", "fisher", "fisher", "skiff", "skiff", "skiff"]
    spots = 0
    while spots < 26:
        x, z = rng.uniform(-50, 130), rng.uniform(-70, 105)
        if sample(LAND_F, x, z)[0] > .01 or sample(DW_F, x, z)[0] < 6:
            continue
        if np.hypot(x - ISLET[0], z - ISLET[1]) < 20:
            continue
        kind = kinds[rng.integers(len(kinds))]
        rows.append([f"{PREFIX}_{kind}", x, 0.0, z, 1.0, rng.uniform(0, 2 * pi), .07, .045, rng.uniform(5.5, 8),
                     rng.uniform(0, 2 * pi)])
        spots += 1
    # anchored junks and fishers in the roads
    for x, z, kind, sc in ((-22, 64, "junk", 1.0), (14, 92, "junk", 1.0), (62, 84, "fisher", 1.0), (-36, 2, "fisher", 1.0),
                           (78, 2, "junk", .9), (30, -2, "skiff", 1.0), (-8, 34, "skiff", 1.0), (90, 50, "fisher", 1.0),
                           (-46, 82, "skiff", 1.0), (110, -20, "junk", 1.1), (24, 120 - 20, "skiff", 1.0)):
        rows.append([f"{PREFIX}_{kind}", x, 0.0, z, sc, rng.uniform(0, 2 * pi), .07, .045, rng.uniform(5.5, 8),
                     rng.uniform(0, 2 * pi)])
    # the big Crane junk at the head of the main pier, and two Mantis-built junks
    rows.append(["crane_junk_story_deck", -36, 0.0, 44, .62, pi * .5, .05, .02, 9.0, 1.0])
    rows.append(["crane_sea_junk", 46, 0.0, 60, 2.7, .7, .06, .03, 7.5, 2.0])
    rows.append(["crane_sea_junk", -10, 0.0, -6, 2.5, 2.6, .06, .03, 7.0, 3.0])
    # sailing loops: [cx, cz, rx, rz, seconds per loop, phase]
    for kind, orbit in (("junk", [16, 48, 62, 40, 420, 0.0]), ("fisher", [16, 48, 46, 28, -300, 2.2]),
                        ("skiff", [0, 20, 30, 18, 200, 4.0]), ("junk", [30, 40, 110, 70, -640, 3.6]),
                        ("fisher", [10, 60, 80, 52, 520, 1.1])):
        rows.append([f"{PREFIX}_{kind}", 0.0, 0.0, 0.0, 1.0, 0.0, .06, .04, rng.uniform(5.5, 7.5), rng.uniform(0, 2 * pi),
                     orbit])
    return rows


def sky_panorama(path):
    """The painted dusk backdrop behind the city (resource/mapbg): rows run top to bottom of the screen."""
    W, Hh = 2048, 1024
    y = np.linspace(0, 1, Hh)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    top = np.array([150, 132, 176], float)          # (a dark zenith read as a black notch under the title vignette)
    upper = np.array([210, 156, 160], float)
    mid = np.array([238, 176, 136], float)
    low = np.array([244, 196, 146], float)
    horizon = np.array([240, 204, 160], float)
    def lerp(a, b, t):
        return a * (1 - t) + b * t
    t = y.repeat(W, 1)
    img = np.zeros((Hh, W, 3))
    for (a, b, c0, c1) in ((0, .28, top, upper), (.28, .5, upper, mid), (.5, .68, mid, low), (.68, 1.01, low, horizon)):
        sel = (t >= a) & (t < b)
        k = ((t - a) / (b - a))[..., None]
        img = np.where(sel[..., None], lerp(c0, c1, k), img)
    rng = np.random.default_rng(4)
    # long painted cloud bands, lit underneath
    n = gaussian_filter(rng.normal(0, 1, (Hh // 4, W // 4)), (3, 26), mode="wrap")
    n = np.asarray(Image.fromarray(np.uint8(np.clip(128 + n * 900, 0, 255))).resize((W, Hh), Image.BICUBIC), float) / 255
    band = np.exp(-((y - .36) / .14) ** 2) + .7 * np.exp(-((y - .58) / .07) ** 2)
    cloud = np.clip((n - .52) * 3.2, 0, 1) * band
    cloud_col = lerp(np.array([92, 60, 112], float), np.array([255, 168, 110], float), np.clip((y - .25) * 2.2, 0, 1)[..., None] * np.ones((1, W, 1)))
    img = lerp(img, cloud_col, cloud[..., None] * .75)
    # distant mountain silhouettes (in case the hills do not cover the lower rows)
    for depth, base, amp, col in ((0, .70, .08, (128, 104, 150)), (1, .76, .06, (98, 86, 136))):
        ridge = base - amp * (.5 + .5 * gaussian_filter(rng.normal(0, 1, W), 40, mode="wrap") * 6)
        mask = y >= ridge[None, :]
        img = np.where(mask[..., None], lerp(img, np.array(col, float), .85), img)
    Image.fromarray(np.uint8(np.clip(img, 0, 255))).save(path, quality=92)


# ------------------------------------------------------------------ assemble
FOLIAGE_TEX = "rs1_detail_meadow.png"


def build():
    t0 = time.time()
    H = heightfield()
    print("heightfield", round(time.time() - t0, 1), "s")
    tex = {
        "kawara": hm.kawara_texture(f"{PREFIX}_kawara.png"),
        "plaster": hm.grey_detail("ambientcg_Plaster001_1K_Color.jpg", f"{PREFIX}_plaster.png", .08),
        "wood": hm.grey_detail("kaiu_cedar.png", f"{PREFIX}_cedar.png", .22),
        "stone": hm.grey_detail("castle_ishigaki_scan.png", f"{PREFIX}_stone.png", .26),
        "deck": hm.grey_detail("ambientcg_Planks023A_1K_Color.jpg", f"{PREFIX}_deck.png", .2),
        "paper": hm.shoji_texture(f"{PREFIX}_shoji.png"),
        "sail": hm.sail_texture(f"{PREFIX}_sail.png"),
    }
    hm.normal_from("rock_01_nor_gl_1k.jpg", f"{PREFIX}_stone_n.png")
    water = hm.water_frames(f"{PREFIX}_bay", 32)
    files = [f"tex/{v}" for v in tex.values()] + [f"tex/{PREFIX}_stone_n.png"] + [f"tex/{n}" for n in water]
    town_maps = {
        "kawara": (tex["kawara"], .82, None, "0xff000000"),
        "plaster": (tex["plaster"], .93, None, "0xff000000"),
        "wood": (tex["wood"], .86, None, "0xff000000"),
        "stone": (tex["stone"], .9, f"{PREFIX}_stone_n.png", "0xff000000"),
        "deck": (tex["deck"], .88, None, "0xff000000"),
        "paper": (tex["paper"], .92, None, "0xff000000"),
        "glow": (tex["paper"], .9, None, "0xff3c0000"),
        "sail": (tex["sail"], .95, None, "0xff140000"),
        "foliage": (FOLIAGE_TEX, .96, None, "0xff000000"),
    }
    land, grid = build_land(H)
    land.q = [q + OFFSET for q in land.q]
    files += hm.write_model(f"{PREFIX}_land", land, {
        "turf": ("rs1_detail_meadow.png", .94, None, "0xff000000"),
        "paving": ("rs1_detail_paving.png", .88, "rs1_detail_paving_n.png", "0xff000000"),
        "rock": ("rs1_detail_rock.png", .9, "rs1_detail_rock_n.png", "0xff000000"),
        "earth": ("rs1_detail_earth.png", .92, None, "0xff000000"),
    }, smooth=("turf", "paving", "earth"))
    wm = build_water(H)
    wm.q = [q + OFFSET for q in wm.q]
    files += hm.write_model(f"{PREFIX}_water", wm, {"bay": (water[0], .62, None, "0xff000000")})
    rng = np.random.default_rng(5)
    town, lights, quay_lanterns, occupied = place_town(H, rng)
    wharf, moor, pier_lanterns = place_wharves(H, rng)
    town.extend(wharf)
    files += hm.write_model(f"{PREFIX}_town", town, town_maps)
    trees = forest(H, occupied, rng)
    files += hm.write_model(f"{PREFIX}_forest", trees, {"foliage": town_maps["foliage"]})
    for kind in ("junk", "fisher", "skiff"):
        boat = junk(kind, np.random.default_rng({"junk": 1, "fisher": 2, "skiff": 3}[kind]))
        files += hm.write_model(f"{PREFIX}_{kind}", boat, town_maps)
    # placements (design coordinates; OFFSET added at the end)
    pl = []
    h = H[0]
    pl.append(["isawa_air_observatory", 104, float(sample(h, 104, 22)[0]) - .2, 22, 1.0, .3])       # headland tip
    pl.append(["isawa_air_observatory", -30, 2.0, -22, .72, .1])                                  # breakwater head
    tx, tz = H[12]
    pl.append(["isawa_air_observatory", tx + 14, float(sample(h, tx + 14, tz + 10)[0]) - .3, tz + 10, 1.05, 0.0])
    pl.append(["hida_mountain_shrine_torii", ISLET[0] - 2, 0.0, ISLET[1] - 22, 1.45, 0.0])         # torii in the water
    pl.append(["hida_mountain_shrine_torii", tx, float(sample(h, tx, tz - 26)[0]), tz - 26, 1.0, 0.0])
    # pines on the islet, by the temple, along the headland and the breakwater root
    tree_spots = [(ISLET[0] + 5, ISLET[1] + 3), (ISLET[0] - 6, ISLET[1] + 4), (ISLET[0] + 2, ISLET[1] - 6),
                  (ISLET[0] - 4, ISLET[1] - 5)]
    for k in range(10):
        tree_spots.append((tx + rng.uniform(-22, 22), tz + rng.uniform(-16, 20)))
    for k in range(14):
        a = rng.uniform(0, 1)
        x = 100 + a * 50 + rng.uniform(-8, 8)
        z = 20 + a * 70 + rng.uniform(-8, 8)
        tree_spots.append((x, z))
    for x, z in tree_spots:
        ix, iz = int(x - X0), int(z - Z0)
        if not H[1][iz, ix] or occupied[iz, ix] and (abs(x - tx) > 30):
            continue
        y = float(sample(h, x, z)[0])
        model = ["castle_diorama_matsu", "coast_pine", "yr400_prop_pine"][rng.integers(3)]
        pl.append([model, x, y - .1, z, float(rng.uniform(1.6, 2.4)), float(rng.uniform(0, 2 * pi))])
    for x, z in ((tx - 18, tz - 12), (tx + 20, tz - 10), (ISLET[0] + 7, ISLET[1] - 3)):
        y = float(sample(h, x, z)[0])
        pl.append(["capital_cherry", x, y - .1, z, 2.2, float(rng.uniform(0, 2 * pi))])
    # quay and pier lanterns (cheap fitted lantern), a lamp at some of them
    pool = []
    for k, (x, z) in enumerate(quay_lanterns[::2] + pier_lanterns):
        y = float(sample(h, x, z)[0])
        y = max(y, 1.35)
        pl.append(["coast_lantern", x, y, z, 1.25, 0.0])
        if k % 3 == 0:
            pool.append([x, y + 1.6, z, 5.5, 1.6])
    pool += [[l[0], l[1], l[2], l[3], l[4]] for l in lights]
    global LAND_F, DW_F
    LAND_F, DW_F = H[1].astype(float), H[4]
    boats = boats_plan(moor, rng)
    sky_panorama(STAGE / "mapbg_title_harbour_dusk.webp")
    # offset to the map
    def off(row, xi=1, zi=3):
        row = list(row)
        row[xi] = round(float(row[xi]) + OFFSET[0], 3)
        row[zi] = round(float(row[zi]) + OFFSET[2], 3)
        if xi + 1 < len(row):
            row[xi + 1] = round(float(row[xi + 1]), 3)
        return row
    pl = [off(r) for r in pl]
    for r in pl:
        r[4] = round(float(r[4]), 3)
        r[5] = round(float(r[5]), 3)
    boats_out = []
    for r in boats:
        r = off(r)
        r[4:10] = [round(float(v), 3) for v in r[4:10]]
        if len(r) > 10:
            o = [float(v) for v in r[10]]
            o[0] += OFFSET[0]
            o[1] += OFFSET[2]
            r[10] = [round(v, 3) for v in o]
        boats_out.append(r)
    pool = [[round(float(p[0]) + OFFSET[0], 2), round(float(p[1]), 2), round(float(p[2]) + OFFSET[2], 2),
             float(p[3]), float(p[4]), 0xffa050ff] for p in pool]
    row = {
        "terrain": f"{PREFIX}_land",
        "water": f"{PREFIX}_water",
        "waterSequence": {"prefix": f"{PREFIX}_bay", "frames": 32, "seconds": 26.0},
        "hideStockScenery": True,
        "renderPreset": "rt_title_harbour_dusk",
        "camera": [1.5, 1800.0],
        "placements": [[f"{PREFIX}_town", OFFSET[0], 0.0, OFFSET[2], 1.0, 0.0],
                       [f"{PREFIX}_forest", OFFSET[0], 0.0, OFFSET[2], 1.0, 0.0]] + pl,
        "boats": boats_out,
        "poolLights": pool,
    }
    (STAGE / "row_M000.json").write_text(json.dumps(row, indent=1), encoding="utf-8")
    (STAGE / "files.json").write_text(json.dumps(files, indent=1), encoding="utf-8")
    print("placements", len(pl), "boats", len(boats_out), "pool lights", len(pool), "in", round(time.time() - t0, 1), "s")
    return row, files


if __name__ == "__main__":
    build()
