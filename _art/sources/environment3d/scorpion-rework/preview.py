"""Game-angle preview of a native environment row, without the engine: point-splat rendering of the terrain, water and
every placement (textures sampled, simple sun + lamp shading). For checking layout, facing and colour quickly.

python -E preview.py M364 [out.png] [--row stage/rows/M364.json] [--x 30] [--dist 34] [--pitch 38]
"""
from math import cos, radians, sin, tan
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image

import env_io

W, H = 1280, 720
DENSITY = None


def _samples(pos, tri, uv, tex, density, rng):
    a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
    n = np.cross(b - a, c - a)
    area = .5 * np.linalg.norm(n, axis=1)
    n /= np.maximum(2 * area[:, None], 1e-9)
    k = np.minimum(np.ceil(area * density).astype(int), 4000)
    k[k < 1] = 1
    idx = np.repeat(np.arange(len(tri)), k)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    s = np.sqrt(r1)
    w0, w1, w2 = 1 - s, s * (1 - r2), s * r2
    p = a[idx] * w0[:, None] + b[idx] * w1[:, None] + c[idx] * w2[:, None]
    if tex is not None and uv is not None:
        t = uv[tri[idx, 0]] * w0[:, None] + uv[tri[idx, 1]] * w1[:, None] + uv[tri[idx, 2]] * w2[:, None]
        t = np.mod(t, 1.)
        hh, ww = tex.shape[:2]
        col = tex[np.clip(((1 - t[:, 1]) * (hh - 1)).astype(int), 0, hh - 1),
                  np.clip((t[:, 0] * (ww - 1)).astype(int), 0, ww - 1)].astype(np.float32)
    else:
        col = np.full((len(idx), 3), 180., np.float32)
    return p, n[idx], col


def gather(row, density_ground=2600., density_props=1500., rng=None):
    density_props = DENSITY or density_props
    rng = rng or np.random.default_rng(1)
    pts, nrm, col = [], [], []
    def add(name, x, y, z, size, yaw, dens):
        try:
            parts = env_io.model(name)
        except FileNotFoundError:
            return
        cy, sy = cos(yaw), sin(yaw)
        rot = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], np.float32)
        for pos, tri, uv, tex in parts:
            p, n, c = _samples(pos * size, tri, uv, tex, dens / max(size, .3) ** 0, rng)
            pts.append(p @ rot.T + [x, y, z]); nrm.append(n @ rot.T); col.append(c)
    for key in ("terrain", "water"):
        if row.get(key):
            add(row[key], 0, 0, 0, 1., 0., density_ground)
    for p in row.get("placements", []):
        add(p[0], p[1], p[2], p[3], p[4], p[5] if len(p) > 5 else 0., density_props)
    return np.concatenate(pts), np.concatenate(nrm), np.concatenate(col), row.get("poolLights", [])


def render(pts, nrm, col, lights, target, dist=34., pitch=38., fovy=30., out=None, ambient=.55, cull=True):
    p = radians(pitch)
    eye = np.array([target[0], target[1] + dist * sin(p), target[2] - dist * cos(p)])
    fwd = (np.asarray(target) - eye); fwd /= np.linalg.norm(fwd)
    right = np.cross([0, 1, 0], fwd); right /= np.linalg.norm(right)
    up = np.cross(fwd, right)
    rel = pts - eye
    zc = rel @ fwd
    xc, yc = rel @ right, rel @ up
    f = 1 / tan(radians(fovy) / 2)
    ok = zc > .5
    if cull:                                                     # one-sided, as the engine draws them
        ok &= np.einsum("ij,ij->i", nrm, eye - pts) > 0
    sx = (W / 2 + xc / zc * f * H / 2)
    sy = (H / 2 - yc / zc * f * H / 2)
    ok &= (sx >= 0) & (sx < W - 1) & (sy >= 0) & (sy < H - 1)
    sun = np.array([-.35, .8, -.45]); sun /= np.linalg.norm(sun)
    shade = ambient + (1 - ambient) * np.abs(nrm @ sun)
    lit = col * shade[:, None]
    for light in lights:
        lx, ly, lz, rad, power = light[:5]
        colour = light[5] if len(light) > 5 else 0xffb060ff
        d = np.linalg.norm(pts - [lx, ly, lz], axis=1)
        k = np.clip(1 - d / rad, 0, 1) ** 2 * power * .45
        c = np.array([(colour >> 24) & 255, (colour >> 16) & 255, (colour >> 8) & 255]) / 255.
        lit += (col * c) * k[:, None]
    order = np.argsort(-zc[ok])
    X, Y = sx[ok][order].astype(int), sy[ok][order].astype(int)
    C = np.clip(lit[ok][order], 0, 255).astype(np.uint8)
    img = np.zeros((H, W, 3), np.uint8); img[:] = (12, 10, 16)
    for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        img[Y + dy, X + dx] = C
    im = Image.fromarray(img)
    if out:
        im.save(out)
    return im


def main():
    args = sys.argv[1:]
    mid = args[0]
    out = args[1] if len(args) > 1 and not args[1].startswith("--") else f"{mid}_preview.png"
    opt = lambda k, d: float(args[args.index(k) + 1]) if k in args else d
    if "--row" in args:
        row = json.loads(Path(args[args.index("--row") + 1]).read_text())
    else:
        row = json.loads(env_io.read(env_io.ENV + "index.json"))[mid]
    global DENSITY
    DENSITY = opt("--density", None)
    pts, nrm, col, lights = gather(row)
    lo, hi = pts.min(0), pts.max(0)
    xs = [opt("--x", None)] if "--x" in args else list(np.linspace(lo[0] + 14, hi[0] - 14, 3))
    tiles = []
    for x in xs:
        tz = opt("--z", (lo[2] + hi[2]) / 2)
        tiles.append(render(pts, nrm, col, lights, (x, opt("--y", 2.0), tz), opt("--dist", 34.), opt("--pitch", 38.)))
    sheet = Image.new("RGB", (W, H * len(tiles)))
    for i, t in enumerate(tiles):
        sheet.paste(t, (0, H * i))
    sheet.save(out)
    print(out, len(pts), "points")


if __name__ == "__main__":
    main()
