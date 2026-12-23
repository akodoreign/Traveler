"""A100 Travelling Clothes and A128 Elemental Master's Mantle, made anew (user 2026-12-22: "god that a100 outfit is so
bad", "look at a100 a128 outfits"). Both now wear a mesh that fits every body (A127's coat, A111's haori) with cloth
painted by where it sits on the body, not dyed over a photo: collar, sash, hems, sleeves, leggings each keep their own
colour in every clan's palette.

../venv/Scripts/python -X utf8 -E tools/paint_outfits.py [--preview]"""
import io
import json
from pathlib import Path
import struct
import sys
import zlib

import numpy as np
from PIL import Image

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
OUT = PROJECT / "resource/native_tailoring"
ACTIVE = json.loads((PROJECT / "rtpacks/active.json").read_text(encoding="utf8"))["entries"]
N = 1024
DT = {1: ">f4", 2: ">f2", 3: ">u2", 4: ">i2", 5: "u1", 6: "i1", 7: ">u4", 8: ">i4"}


def read(name):
    p = OUT / name
    if p.exists():
        return p.read_bytes()
    pak, off, size = ACTIVE["resource/native_tailoring/" + name][:3]
    with open(next((PROJECT / "rtpacks").glob("*/" + pak)), "rb") as f:
        f.seek(off)
        b = f.read(size)
    return zlib.decompress(b) if b[:1] == b"x" else b


def mesh(name):
    b = read(name + ".mdl")
    pm = read(name + ".pm").decode("utf8")
    bnd = np.array([float(x) for x in pm.split("bnd = [")[1].split("]")[0].split(",")])
    p, ch = 14, {}
    for _ in range(b[9]):
        role, kind, norm, dim, _, _, _, count = struct.unpack_from(">6BII", b, p)
        p += 14
        t = np.dtype(DT[kind])
        a = np.frombuffer(b, t, count * dim, p).reshape(count, dim).astype(np.float64)
        ch[role] = a / np.iinfo(t).max if norm else a
        p += t.itemsize * count * dim
    n = b[p + 4]
    p += 5
    faces = []
    for _ in range(n):
        _, _, _, kind, length, count = struct.unpack_from(">4BII", b, p)
        p += 12
        faces.append(np.frombuffer(b, DT[kind], count, p).reshape(-1, 3))
        p += length + 4
    v = ch[0][:, :3]
    if np.abs(v).max() <= 1.001:
        v = v * bnd[3:] + bnd[:3]
    return v, ch[1][:, :3], ch[4][:, :2], np.concatenate(faces).astype(int)


def raster(xy, tri, values, size, depth=None):
    """each pixel's interpolated values; with depth, the nearest triangle wins"""
    w, h = size
    out = np.zeros((h, w, values.shape[1]))
    zb = np.full((h, w), -np.inf)
    for t in tri:
        p = xy[t]
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, (w, h))
        if x1 <= x0 or y1 <= y0:
            continue
        d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(d) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        a = ((p[1, 1] - p[2, 1]) * (X - p[2, 0]) + (p[2, 0] - p[1, 0]) * (Y - p[2, 1])) / d
        b = ((p[2, 1] - p[0, 1]) * (X - p[2, 0]) + (p[0, 0] - p[2, 0]) * (Y - p[2, 1])) / d
        c = 1 - a - b
        ok = (a > -.02) & (b > -.02) & (c > -.02) if depth is not None else (a > -.25) & (b > -.25) & (c > -.25)
        z = a * depth[t[0]] + b * depth[t[1]] + c * depth[t[2]] if depth is not None else np.minimum(np.minimum(a, b), c)
        ok &= z > zb[y0:y1, x0:x1]
        zb[y0:y1, x0:x1][ok] = z[ok]
        q = np.clip(np.stack((a, b, c), -1), 0, 1)
        q /= q.sum(-1, keepdims=True)
        out[y0:y1, x0:x1][ok] = (q @ values[t])[ok]
    return out, np.isfinite(zb)


def bake(name):
    v, n, uv, f = mesh(name)
    maps, seen = raster(uv * N, f, np.hstack((v, n)), (N, N))
    return maps[..., :3], maps[..., 3:], seen


def view(name, picture, side, size=(420, 760), grid=False):
    """the garment from the front (+x) or the back, lit softly"""
    v, n, uv, f = mesh(name)
    s = 1 if side == "front" else -1
    k = size[1] / 112
    xy = np.stack((size[0] / 2 - s * v[:, 2] * k, size[1] - (v[:, 1] + 2) * k), 1)
    m, seen = raster(xy, f, np.hstack((uv, n)), size, depth=s * v[:, 0])
    u = np.clip((m[..., :2] * N).astype(int), 0, N - 1)
    col = np.asarray(picture.convert("RGB"), float)[u[..., 1], u[..., 0]]
    light = np.clip(.55 + .5 * (m[..., 2] * s * .7 + m[..., 3] * .6 + m[..., 4] * .3), .35, 1.15)
    out = np.where(seen[..., None], np.clip(col * light[..., None], 0, 255), 238).astype("uint8")
    if grid:
        for y in range(0, 110, 10):
            r = int(size[1] - (y + 2) * k)
            if 0 <= r < size[1]:
                out[r] = (255, 0, 0)
        for z in range(-40, 41, 10):
            q = int(size[0] / 2 - s * z * k)
            if 0 <= q < size[0]:
                out[:, q] = (0, 90, 255)
    return Image.fromarray(out)


#         main cloth, second cloth, light cloth, sash
PALETTES = {"crab": ((42, 82, 158), (112, 124, 142), (228, 212, 178), (186, 46, 40)), "crane": ((88, 162, 224), (238, 242, 246), (226, 226, 220), (32, 58, 124)),
            "lion": ((224, 160, 44), (112, 56, 30), (240, 222, 178), (168, 34, 28)), "phoenix": ((228, 102, 36), (250, 208, 96), (244, 226, 190), (132, 28, 32)),
            "scorpion": ((160, 24, 44), (44, 36, 44), (214, 196, 180), (226, 180, 78)), "dragon": ((40, 134, 90), (226, 188, 86), (230, 222, 186), (24, 70, 56)),
            "unicorn": ((124, 64, 170), (240, 236, 246), (228, 214, 196), (232, 180, 70)), "mantis": ((26, 138, 134), (214, 176, 84), (228, 220, 186), (178, 62, 44)),
            "imperial": ((28, 126, 88), (238, 206, 104), (246, 238, 214), (110, 48, 140)), "ronin": ((76, 94, 130), (156, 122, 84), (214, 198, 166), (134, 62, 44)),
            "peasant": ((136, 112, 82), (92, 100, 98), (206, 190, 156), (96, 70, 52)), "eta": ((114, 106, 96), (86, 82, 80), (184, 172, 150), (88, 62, 52))}
ELEMENTS = ((206, 158, 74), (58, 142, 226), (236, 86, 44), (226, 240, 250), (158, 94, 220))                # earth, water, fire, air, void
GOLD = (240, 198, 92)


def blur(a, r):
    k = np.exp(-np.linspace(-2, 2, 2 * r + 1) ** 2)
    k /= k.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda m: np.convolve(m, k, "same"), ax, a)
    return a


def lay(base, mask, colour, soft=1.):
    m = np.clip(np.asarray(mask, float) * soft, 0, 1)[..., None]
    return base * (1 - m) + np.asarray(colour, float) * m


def line(d, w):
    """1 on the line d = 0, fading over a texel or so"""
    return np.clip((w - np.abs(d)) / .16 + .5, 0, 1)


class Cloth:
    def __init__(self, name):
        self.pos, self.nor, self.seen = bake(name)
        self.src = np.asarray(Image.open(io.BytesIO(read("tex/%s_color_srgb.png" % name))).convert("RGB"), float)
        self.x, self.y, self.z = self.pos[..., 0], self.pos[..., 1], self.pos[..., 2]
        self.lum = self.src @ np.array((.299, .587, .114))
        self.sat = (self.src.max(-1) - self.src.min(-1)) / (self.src.max(-1) + 1)
        self.red = self.src[..., 0] - self.src[..., 1:].max(-1)
        soft = blur(self.lum, 14)
        self.fold = np.clip((self.lum + 14) / (soft + 14), .62, 1.30)       # only the folds and seams of the old paint
        self.around = np.arctan2(self.z, self.x)
        self.r = np.hypot(self.x, self.z)
        wide = np.interp(self.y, (52, 58, 63, 78, 84, 90, 96), (11.5, 9.6, 8.5, 8.5, 9.6, 11, 12.5))
        self.arm = (np.abs(self.z) > wide) & (self.y > 52)

    def finish(self, col, k=.8):
        out = col * (1 + (self.fold - 1) * k)[..., None]
        return Image.fromarray(np.where(self.seen[..., None], np.clip(out, 0, 255), 90).astype("uint8"))


def stitches(u, v, step=2.6, w=.17):
    """sashiko: a diamond lattice in running stitch"""
    out = 0
    for a, b in ((u + v, u - v), (u - v, u + v)):
        d = (a / step + .5) % 1 - .5
        out = np.maximum(out, line(d * step, w) * ((b / .9) % 1 < .62))
    return out


def travel(t, p):
    """A100: a hemp road coat, quilted shoulders and hem, broad sash, light trousers, wrapped shins"""
    main, second, light, sash = (np.array(c, float) for c in p)
    y, x, z = t.y, t.x, t.z
    u = np.where(t.arm, t.around * 9 + z * .4, t.around * 11)
    col = np.broadcast_to(main, t.pos.shape).copy()
    col = lay(col, line(((u / 1.7) % 1 - .5) * 1.7, .10), main * .78, .7)   # a thin stripe in the weave
    inner = (t.red > 30) & (y > 34)
    legs = (y < 34) & ((x / 8.) ** 2 + (z / 10.6) ** 2 < 1)
    yoke = (y > 86.5 + 1.2 * np.cos(t.around * 2)) & ~inner
    col = lay(col, yoke, second)
    pale = second.sum() > 520
    col = lay(col, yoke * stitches(u, y), main * .8 if pale else light, .9)
    edge = np.abs(y - (86.5 + 1.2 * np.cos(t.around * 2)))
    col = lay(col, (edge < .5) & ~inner, light)
    hem = (y < 35) & ~legs & (y > 17)
    col = lay(col, hem & (y < 31.5), second)
    col = lay(col, (hem & (y < 31.)) * stitches(u, y), main * .8 if pale else light, .9)
    col = lay(col, hem & (np.abs(y - 31.6) < .45), light)
    cuff = t.arm & (y < 63.5)
    col = lay(col, cuff, second)
    col = lay(col, t.arm & (np.abs(y - 63.8) < .45), light)
    col = lay(col, inner & (y > 80), light)                                 # the shirt under the coat
    col = lay(col, inner & (y <= 80), sash)
    belt = ~t.arm & (y > 70.5) & (y < 79)
    col = lay(col, belt, sash)
    col = lay(col, belt & (np.abs(y - 74.8) < .55), GOLD)
    col = lay(col, legs, light * .93)
    col = lay(col, legs * line(((z / 1.5) % 1 - .5) * 1.5, .09), light * .74, .8)
    shin = legs & (y < 17.5) & (y > 6.5)
    col = lay(col, shin, second * .92 + 10)
    col = lay(col, shin * line((((y + x * .35) / 2.1) % 1 - .5) * 2.1, .20), sash)
    col = lay(col, y <= 6.5, (92, 62, 42))
    col = lay(col, np.abs(y - 6.4) < .4, light)
    return t.finish(col)


def ring(d, r, w):
    return line(d - r, w)


def mantle(t, p):
    """A128: a night-dark mantle, gold edges, the five elements in rings on back, sleeves and hem, streamers that fade into colour"""
    main, second, light, sash = (np.array(c, float) for c in p)
    night = main * .46 + np.array((12, 8, 40))
    y, x, z = t.y, t.x, t.z
    front = x > 0
    col = np.broadcast_to(night, t.pos.shape).copy()
    glow = np.clip((60 - y) / 45, 0, 1)[..., None]                          # it lightens towards the hem
    col = col * (1 - glow) + main * .92 * glow
    legs = (y < 34) & (t.lum < 95) & ((x / 11.) ** 2 + (z / 13.5) ** 2 < 1) | (y < 24) & (np.abs(z) < 11)
    wings = (y < 60) & (np.abs(z) > np.interp(y, (20, 58), (9.4, 8.2))) & (t.sat < .2) & ~t.arm & (t.lum > 70)
    trim = (t.sat < .30) & (t.lum > 158) & (y > 62) & front & (np.abs(z) < 7.6) & ~t.arm | (y > 97.5)
    under = (y > 76) & (np.abs(z) < 5.4) & front & (t.lum < 95) & (t.nor[..., 0] > -.2)
    rng = np.random.default_rng(5)
    for _ in range(150):                                                    # stars
        q = t.pos[tuple(rng.integers(0, N, 2))]
        col = lay(col, np.linalg.norm(t.pos - q, axis=-1) < rng.uniform(.18, .42), (250, 240, 200), .9)
    for i in range(5):                                                      # the back: five discs round the clan's crest
        a = np.pi / 2 + i * 2 * np.pi / 5
        cy, cz = 85.6 + 5.9 * np.sin(a), 5.9 * np.cos(a)
        d = np.hypot(y - cy, z - cz)
        m = ~front & ~t.arm
        col = lay(col, m & (d < 1.9), ELEMENTS[i])
        col = lay(col, m * ring(d, 2.0, .24), GOLD)
    d = np.hypot(y - 85.6, z)
    away = np.min([np.hypot(y - 85.6 - 5.9 * np.sin(np.pi / 2 + i * 2 * np.pi / 5), z - 5.9 * np.cos(np.pi / 2 + i * 2 * np.pi / 5)) for i in range(5)], 0)
    col = lay(col, (~front & ~t.arm & (away > 2.1)) * ring(d, 5.9, .22), GOLD)
    for lo, hi, on in ((27.5, 35.5, ~t.arm & ~legs), (50, 59, t.arm)):      # rings along hem and sleeve ends
        band = on & (y > lo) & (y < hi)
        u = np.where(t.arm, x, t.around * 13)
        k = np.floor(u / 5.6)
        d = np.hypot(u - (k + .5) * 5.6, y - (lo + hi) / 2)
        for i in range(5):
            col = lay(col, band & (k % 5 == i) & (d < 1.7), ELEMENTS[i])
        col = lay(col, band * ring(d, 2.1, .22), GOLD)
        col = lay(col, on & (np.abs(y - lo) < .35), GOLD)
        col = lay(col, on & (np.abs(y - hi) < .28), GOLD)
    col = lay(col, under, light)
    belt = ~t.arm & (y > 69.5) & (y < 76) & (t.r < 15)
    col = lay(col, belt, sash)
    col = lay(col, belt & ((np.abs(y - 70.4) < .4) | (np.abs(y - 75.1) < .4)), GOLD)
    col = lay(col, trim, GOLD)
    f = np.clip((58 - y) / 46, 0, 1)
    s = (t.around / (2 * np.pi) + .5) * 5 % 5                               # the elements run into each other round the hem
    e = np.array(ELEMENTS, float)
    k = np.clip((s % 1 - .3) / .4, 0, 1)[..., None]
    tip = e[s.astype(int) % 5] * (1 - k) + e[(s.astype(int) + 1) % 5] * k
    veil = (light * .5 + 125) * (1 - f[..., None] ** 1.3) + tip * f[..., None] ** 1.3
    col = np.where(wings[..., None], veil, col)
    col = lay(col, legs, second * .55 + night * .45)
    col = lay(col, ((y < 34) & legs) * line(((z / 2.2) % 1 - .5) * 2.2, .14), night)
    col = lay(col, y < 6, light)
    return t.finish(col, .7)


OUTFITS = {"A100": ("A127", "A100_road", travel), "A128": ("A111", "A128_mantle", mantle)}


def job(a):
    item, clan = a
    base, palette, paint = OUTFITS[item]
    t = SHARED.setdefault(base, None) or SHARED.update({base: Cloth(base)}) or SHARED[base]
    im = paint(t, PALETTES[clan])
    if "--preview" not in sys.argv:
        (OUT / "tex" / clan).mkdir(parents=True, exist_ok=True)
        im.save(OUT / "tex" / clan / (palette + ".png"), optimize=True)
    small = im.resize((512, 512), Image.LANCZOS).resize((N, N))
    return item, clan, [view(base, small, s, (300, 540)) for s in ("front", "back")] if clan in SHOWN else None


SHARED = {}
SHOWN = ("crane", "lion", "phoenix", "scorpion", "unicorn", "peasant")


def main():
    from concurrent.futures import ProcessPoolExecutor
    ix = json.loads((OUT / "index.json").read_text(encoding="utf8"))
    sheet = Image.new("RGB", (300 * len(SHOWN), 540 * 4))
    jobs = [(item, clan) for item in OUTFITS for clan in (SHOWN[:4] if "--preview" in sys.argv else PALETTES)]
    with ProcessPoolExecutor(4) as pool:
        for item, clan, seen in pool.map(job, jobs, chunksize=max(1, len(jobs) // 4)):
            for j, im in enumerate(seen or ()):
                sheet.paste(im, (SHOWN.index(clan) * 300, (list(OUTFITS).index(item) * 2 + j) * 540))
    for item, (base, palette, _) in OUTFITS.items():
        ix["items"][item] = dict(ix["items"][base], palette=palette)
    if Path("E:/TravelerStage/scratch/robe").exists():
        sheet.save("E:/TravelerStage/scratch/robe/new.jpg", quality=88)
    if "--preview" not in sys.argv:
        text = (OUT / "index.json").read_text(encoding="utf8")
        kw = {"indent": len(text.split("\n")[1]) - len(text.split("\n")[1].lstrip())} if "\n" in text.strip() else {"separators": (",", ":")}
        (OUT / "index.json").write_text(json.dumps(ix, ensure_ascii=False, **kw) + ("\n" if text.endswith("\n") else ""), encoding="utf8", newline="")
    print("painted", ", ".join(OUTFITS), "for", len(PALETTES), "palettes")


if __name__ == "__main__":
    main()
