"""Mesh, texture and model-writing helpers for the title harbour (M000).

All geometry here is in game coordinates (x east, y up, z north), metres. Quads are given with an outward hint and
are re-wound to face it. Models are written as SMDL with a vertex-colour stream (role 2 = SK_COLOR1, four normalised
ubytes, multiplied in pbr.basic), the same layout route-style/route_ground.py write_model uses.
"""
from math import cos, pi, sin
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ENV3D = HERE.parent
REPO = HERE.parents[3]
PROJ = REPO / "_tools/rpgcobo-tool/project"
LIVE = PROJ / "resource/native_environment"
STAGE = HERE / "stage"
SCANS = ENV3D / "surface_sources"
(STAGE / "tex").mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ENV3D))
from export_coast import quad_tangents  # noqa: E402
from prepare_coast import periodic       # noqa: E402

PREFIX = "title_harbour"


# ------------------------------------------------------------------ geometry
class Mesh:
    def __init__(self):
        self.q, self.uv, self.c, self.m = [], [], [], []

    def quad(self, pts, uv, col, mat, out=None):
        p = np.asarray(pts, dtype=float)
        if out is not None:
            n = -np.cross(p[1] - p[0], p[2] - p[0])           # this writer's outward normal for the given order
            if np.dot(n, out) < 0:
                p = p[::-1]
                uv = list(uv)[::-1]
                if np.ndim(col) == 2:
                    col = np.asarray(col)[::-1]
        self.q.append(p)
        self.uv.append(np.asarray(uv, dtype=float))
        c = np.asarray(col, dtype=float)
        self.c.append(np.repeat(c[None], 4, 0) if c.ndim == 1 else c)
        self.m.append(mat)

    def extend(self, other):
        self.q += other.q
        self.uv += other.uv
        self.c += other.c
        self.m += other.m

    def box(self, lo, size, col, mat, tile=1.0, skip=()):
        """Axis-aligned box (world axes). skip: faces to leave out, e.g. ('-y',)."""
        lo = np.asarray(lo, float)
        sx, sy, sz = size
        x0, y0, z0 = lo
        x1, y1, z1 = lo + size
        faces = {
            "+x": ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), (2, 1)),
            "-x": ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0), (2, 1)),
            "+y": ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), (0, 2)),
            "-y": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), (0, 2)),
            "+z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), (0, 1)),
            "-z": ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1), (0, 1)),
        }
        for key, (pts, out, (a, b)) in faces.items():
            if key in skip:
                continue
            uv = [(p[a] / tile, p[b] / tile) for p in pts]
            self.quad(pts, uv, col, mat, out)

    def transformed(self, yaw, origin):
        """A copy rotated by yaw (radians, about y, +x toward -z for positive yaw) and moved to origin."""
        c, s = cos(yaw), sin(yaw)
        r = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        out = Mesh()
        out.q = [p @ r.T + origin for p in self.q]
        out.uv, out.c, out.m = list(self.uv), list(self.c), list(self.m)
        return out

    def count(self):
        return len(self.q)


def write_model(name, mesh, maps, smooth=(), stage=STAGE):
    """maps: material -> (texture file, roughness, normal map or None, mparam string)."""
    nq = len(mesh.q)
    native = np.concatenate(mesh.q).astype(np.float32)          # (nq*4, 3) game coordinates
    quads = native.reshape(nq, 4, 3).astype(float)
    nrm = -np.cross(quads[:, 1] - quads[:, 0], quads[:, 2] - quads[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1)[:, None], 1e-12)
    face_normals = np.rint(nrm * 32767)
    normals = np.repeat(face_normals, 4, axis=0)
    mats = np.asarray(mesh.m)
    colours = np.concatenate(mesh.c).astype(float)
    if smooth:
        sel = np.repeat(np.isin(mats, smooth), 4)
        if sel.any():
            _, weld = np.unique(np.round(native[sel], 3), axis=0, return_inverse=True)
            weld = weld.ravel()
            summed = np.zeros((weld.max() + 1, 3))
            np.add.at(summed, weld, normals[sel])
            mag = np.linalg.norm(summed[weld], axis=1, keepdims=True)
            normals[sel] = np.rint(np.divide(summed[weld] * 32767., mag, out=normals[sel].astype(float),
                                             where=mag > 1e-8))
    uv = np.concatenate(mesh.uv).astype(np.float32)
    uv[:, 1] = 1. - uv[:, 1]
    tangents = np.rint(quad_tangents(native.reshape(-1, 4, 3), uv.reshape(-1, 4, 2), face_normals))
    rgba = np.concatenate([np.clip(np.rint(colours), 0, 255), np.full((nq * 4, 1), 255)], 1)
    stride = 44
    channels = [(0, 1, 0, 3, 0, native, ">f4"), (1, 4, 1, 3, 12, normals, ">i2"), (4, 1, 0, 2, 24, uv, ">f4"),
                (8, 4, 1, 4, 32, tangents, ">i2"), (2, 5, 1, 4, 40, rgba, "u1")]
    data = bytearray(b"SMDL\x00\x01\x00\x00\x00")
    data += bytes([len(channels)]) + struct.pack(">I", len(native) * stride)
    for role, kind, norm, width, offset, values, dtype in channels:
        data += struct.pack(">6BII", role, kind, norm, width, stride, 0, offset, len(native))
        data += np.ascontiguousarray(values).astype(dtype).tobytes()
    groups = {}
    for key in dict.fromkeys(mesh.m):
        first = 4 * np.flatnonzero(mats == key)
        groups[key] = (first[:, None] + [0, 2, 1, 0, 3, 2]).reshape(-1)
    data += bytes(4) + bytes([len(groups)])
    decl = []
    for key, ix in groups.items():
        kind, dtype = (7, ">u4") if ix.max() > 65535 or len(ix) > 65535 else (3, ">u2")
        raw = ix.astype(dtype).tobytes()
        data += struct.pack(">4BII", 4, 0, 0, kind, len(raw), len(ix)) + raw + bytes(4)
        tex, rough, nmap, mparam = maps[key]
        nref = f'"tex/{nmap}"' if nmap else "null"
        decl.append(f"""  {{
    name = "{key}"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = {rough:.4f}
    metal = 0.0
    mparam = {mparam}
    texmap = 0
    texture0 = "tex/{tex}"
    texture1 = {nref}
    texture2 = null
  }}""")
    data += bytes(14)
    (stage / f"{name}.mdl").write_bytes(data)
    lower, upper = native.min(0), native.max(0)
    bound = np.concatenate(((lower + upper) * .5, np.maximum((upper - lower) * .5, .015)))
    (stage / f"{name}.pm").write_text(
        f'return {{\nmodeldata = "{name}.mdl"\nbnd = {bound.tolist()}\nmaterial = [\n' + "\n".join(decl) + "\n]\n}\n",
        encoding="utf-8", newline="\n")
    print(f"{name}: {nq} quads ({2 * nq} tris), {len(groups)} materials, {len(data) // 1024} KB")
    return [f"{name}.mdl", f"{name}.pm"]


# ------------------------------------------------------------------ textures (grey detail: vertex colour carries hue)
MEAN = .78


def grey_detail(src, name, contrast, blur=0.4, size=512, crop=8):
    """A tileable grey detail texture about MEAN, from a scan (route-style recipe: median-normalised, low contrast)."""
    im = Image.open(SCANS / src).convert("RGB")
    im = im.crop((crop, crop, im.width - crop, im.height - crop))
    arr = periodic(im, size)
    lum = arr @ [.25, .62, .13]
    lum = np.asarray(Image.fromarray(np.uint8(np.clip(lum, 0, 255))).filter(ImageFilter.GaussianBlur(blur)), float)
    detail = np.clip((lum - np.median(lum)) / max(4., lum.std()), -2.2, 2.2)
    out = 255 * MEAN * (1 + contrast * detail)
    Image.fromarray(np.uint8(np.clip(out, 0, 255))).save(STAGE / "tex" / name)
    return name


def normal_from(src, name, strength=.42, size=512):
    im = Image.open(SCANS / src).convert("RGB").resize((size, size))
    n = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), float) / 127.5 - 1.
    n[..., :2] *= strength
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    Image.fromarray(np.uint8(np.clip(127.5 * (n + 1), 0, 255))).save(STAGE / "tex" / name)
    return name


def kawara_texture(name):
    """Grey kawara: the blue-grey scan as relief, plus dark course lines every 1/6 (UV v runs up the slope)."""
    base = grey_detail("kawara_bluegrey.png", name, .34, blur=.3)
    arr = np.asarray(Image.open(STAGE / "tex" / base), float)
    h = arr.shape[0]
    v = (np.arange(h) % (h // 6)) / (h // 6)
    shade = 1 - .30 * np.exp(-((v - .02) / .05) ** 2) + .06 * np.sin(v * pi)
    arr = arr * shade[:, None]
    Image.fromarray(np.uint8(np.clip(arr, 0, 255))).save(STAGE / "tex" / name)
    return name


def shoji_texture(name, size=256):
    """Paper panes in a dark lattice (grey; vertex colour gives warm lamplight or day paper)."""
    arr = np.full((size, size), 235.)
    rng = np.random.default_rng(3)
    arr += rng.normal(0, 4, arr.shape)
    for k in range(0, size, size // 4):
        arr[:, k:k + 7] = 70
    for k in range(0, size, size // 3):
        arr[k:k + 6, :] = 70
    arr[:, -6:] = 70
    arr[-6:, :] = 70
    Image.fromarray(np.uint8(np.clip(arr, 0, 255))).save(STAGE / "tex" / name)
    return name


def sail_texture(name, size=512):
    """Tan canvas with darker seams and five battens (u across, v up). Coloured: sails keep their own hue."""
    im = Image.open(SCANS / "quarry_canvas.png").convert("RGB")
    arr = periodic(im.crop((10, 10, im.width - 10, im.height - 10)), size)
    lum = arr @ [.3, .6, .1]
    detail = np.clip((lum - np.median(lum)) / max(4., lum.std()), -2, 2)
    base = np.array([214, 178, 124], float) * (1 + .10 * detail[..., None])
    v = np.arange(size) / size
    u = np.arange(size) / size
    seam = 1 - .10 * (np.abs(((u * 7) % 1) - .5) > .47)[None, :]
    batten = 1 - .62 * (np.abs(((v * 6) % 1) - .5) > .46)[:, None]
    stain = 1 - .12 * np.clip(v - .55, 0, 1)[:, None]
    out = base * (seam * batten * stain)[..., None]
    Image.fromarray(np.uint8(np.clip(out, 0, 255))).save(STAGE / "tex" / name)
    return name


def water_frames(prefix, frames=32, size=512, seed=11):
    """A seamless, looping calm-bay ripple sequence (grey about .80: the water mesh's vertex colour gives the hue).
    Waves have whole-number wave vectors per tile and whole-number cycles per loop, so it tiles in space and loops."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] / size
    waves = []
    for _ in range(26):
        ang = rng.uniform(-.9, .9) + (pi if rng.random() < .25 else 0)     # mostly one swell direction
        k = rng.uniform(2, 13)
        kx, ky = int(round(k * cos(ang))), int(round(k * sin(ang)))
        if kx == 0 and ky == 0:
            continue
        mag = np.hypot(kx, ky)
        cycles = int(np.clip(round(np.sqrt(mag) * .9), 1, 5)) * (1 if rng.random() < .8 else -1)
        amp = .9 / mag ** 1.25
        waves.append((kx, ky, cycles, amp, rng.uniform(0, 2 * pi)))
    names = []
    for f in range(frames):
        t = f / frames
        gx = np.zeros_like(x)
        gy = np.zeros_like(x)
        for kx, ky, cyc, amp, ph in waves:
            arg = 2 * pi * (kx * x + ky * y - cyc * t) + ph
            g = amp * np.cos(arg) * 2 * pi
            gx += g * kx
            gy += g * ky
        nx, ny = -gx * .028, -gy * .028
        nz = np.ones_like(nx)
        ln = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        # fake sky: facets tilted toward the low sun (screen -x, away) pick up a glint; others a soft sky sheen
        sky = .80 + .16 * (ny * .7 - nx * .3)
        sun = np.clip(nx * -.55 + ny * .62 + nz * .56, 0, 1) ** 60 * .45
        val = np.clip(sky + sun, 0, 1.2)
        g8 = np.uint8(np.clip(val * 255 / 1.08, 0, 255))
        rgb = np.stack([g8 * .97, g8 * 1.0, g8 * 1.0], -1)
        nm = f"{prefix}{f:02d}.png"
        Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(STAGE / "tex" / nm)
        names.append(nm)
    return names


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(shape, scale, rng, octaves=5):
    """Smooth value noise on a raster: sum of blurred random fields."""
    from scipy.ndimage import gaussian_filter
    out = np.zeros(shape)
    amp = 1.
    total = 0.
    for o in range(octaves):
        s = scale / (2 ** o)
        out += amp * gaussian_filter(rng.normal(0, 1, shape), max(s, .6), mode="wrap")
        total += amp
        amp *= .55
    out /= max(out.std(), 1e-6)
    return out
