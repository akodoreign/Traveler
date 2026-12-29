"""Faces of the Court by lamplight (user 2026-12-23: "faces of court needs a dark mode... im blinded"): a midnight cloth over
the bright mats, the portraits on deep jewel colours, and a dim gold edge for the cards. New names: a packed file wins over a
loose one of the same name.   python -E tools/build_memory_dark.py
  -> resource/efx/memory_dark/NAME.webp, _cloth.webp, _edge.webp"""
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

RES = Path(__file__).resolve().parent.parent / "_tools/rpgcobo-tool/project/resource"
DST = RES / "efx/memory_dark"
GROUNDS = [(84, 54, 15), (16, 44, 74), (78, 23, 18), (24, 54, 26), (49, 29, 72), (78, 32, 47), (11, 53, 51), (61, 46, 26)]            # (the stage light lifts dark colours a lot)


def faces(n=200):
    y, x = np.mgrid[0:n, 0:n] / (n - 1.)
    glow = np.clip(1.15 - np.hypot(x - .5, y - .38) * 1.25, 0, 1)[..., None]
    for i, d in enumerate(sorted(p for p in (RES / "bust").iterdir() if (p / "neutral.png").is_file())):
        c = np.array(GROUNDS[i % len(GROUNDS)], float)
        g = Image.fromarray(np.clip(c * (.42 + .72 * glow), 0, 255).astype("uint8"), "RGB").convert("RGBA")
        b = Image.open(d / "neutral.png").convert("RGBA")
        k = max(n / b.width, n / b.height)
        b = b.resize((round(b.width * k), round(b.height * k)), Image.LANCZOS)
        b = b.crop(((b.width - n) // 2, 0, (b.width - n) // 2 + n, n))
        rim = b.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * .20))     # (a soft light behind, or black hair is lost)
        light = Image.new("RGBA", b.size, (236, 214, 170, 0))
        light.putalpha(rim)
        g.alpha_composite(light)
        a = np.asarray(b).astype(float)
        a[..., :3] *= .90                                                      # (the faces a touch softer too)
        g.alpha_composite(Image.fromarray(a.astype("uint8"), "RGBA"))
        g.convert("RGB").save(DST / (d.name + ".webp"), quality=82)


def cloth(n=2048, r=64):
    """waves (seigaiha) in midnight blue, every seventh one with a thread of gold"""
    y, x = np.mgrid[0:n, 0:n].astype(float)
    img = np.zeros((n, n, 3)) + (6, 8, 20)
    done = np.zeros((n, n), bool)
    for row in range(n // (r // 2) + 2, -3, -1):                               # (front rows lie over the ones behind)
        cx = (np.floor(x / (2 * r) - (.5 if row % 2 else 0)) + .5) * 2 * r + (r if row % 2 else 0)
        q = np.hypot(x - cx, y - row * r / 2) / r
        on = (q < 1) & (y < row * r / 2) & ~done
        ring = np.exp(-(((q * 3.0) % 1 - .5) / .10) ** 2)
        gold = ((np.round(cx / r) * 3 + row * 5) % 7 == 0) & (q > .66)
        col = np.where(gold[..., None], (40, 31, 15), (12, 15, 33))
        img = np.where(on[..., None], img * (1 - ring[..., None]) + col * ring[..., None], img)
        done |= on
    weave = np.random.default_rng(5).normal(0, .7, (n, n))[..., None]
    Image.fromarray(np.clip(img + weave, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(.7)).save(DST / "_cloth.webp", quality=84)


if __name__ == "__main__":
    os.makedirs(DST, exist_ok=True)
    faces()
    cloth()
    Image.new("RGB", (32, 32), (46, 36, 19)).save(DST / "_edge.webp", quality=90)
    f = list(DST.glob("*.webp"))
    print(len(f), "files", sum(q.stat().st_size for q in f) // 1024, "KB")
