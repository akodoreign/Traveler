"""The few pictures the borders need beyond what the project already has: roof tiles and ridge tiles in every clan's colour, gold."""
import numpy as np
from PIL import Image

#         tiles, in the clans' own colours: strong and clear, never greyed
ROOFS = {"crab": (14, 66, 170), "crane": (30, 132, 226), "lion": (222, 132, 6), "phoenix": (232, 72, 6), "scorpion": (164, 6, 30), "dragon": (4, 128, 66),
         "unicorn": (108, 34, 176), "togashi": (0, 112, 100), "mantis": (0, 138, 128), "imperial": (24, 124, 40), "kamen": (138, 18, 130), "autumn": (190, 66, 12),
         "ronin": (62, 80, 122), "thatch": (196, 146, 60), "clay": (172, 62, 34), "hiruma": (52, 98, 146)}


def tiles(rgb, size=256, seed=3):
    """round cover tiles in columns over flat ones, laid in courses; tiles both ways"""
    yy, xx = np.mgrid[0:size, 0:size] / size
    rng = np.random.default_rng(seed)
    nx, ny = 8, 7
    c = (xx * nx) % 1
    r = (yy * ny) % 1
    k = (yy * ny).astype(int) % ny
    i = (xx * nx).astype(int) % nx
    w = np.abs(c - .5) / .27
    cover = w < 1
    round_ = np.sqrt(np.clip(1 - w ** 2, 0, 1))
    lum = np.where(cover, .62 + .52 * round_ * (1.12 - .5 * c), .50 + .20 * np.abs(c - .5) * 2)
    lum *= np.where(r > .88, .60, 1.0) * (.86 + .22 * r)                    # each course throws a shadow on the next
    lum *= np.where((r < .10) & cover, 1.18, 1.)
    lum *= (.93 + .14 * rng.random((ny, nx)))[k, i]
    lum += rng.normal(0, .018, lum.shape)
    a = np.clip(lum, 0, 1.35)[..., None] * np.asarray(rgb, float)
    a += np.clip(lum - 1, 0, 1)[..., None] * 60
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def straw(rgb, size=256):
    yy, xx = np.mgrid[0:size, 0:size]
    rng = np.random.default_rng(5)
    s = .5 + .5 * np.sin(xx * .8 + rng.normal(0, 1.4, (1, size)) + 2 * np.sin(yy * 2 * np.pi / size))
    b = .80 + .20 * ((yy * 5 / size) % 1)
    a = np.asarray(rgb, float) * (.70 + .36 * s)[..., None] * b[..., None] + rng.normal(0, 6, (size, size, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def ridge(rgb, size=64):
    """courses of flat tiles with round ends between them, along u"""
    yy, xx = np.mgrid[0:size, 0:size] / size
    lum = .62 + .26 * np.abs(np.sin(xx * np.pi * 2)) - .22 * ((xx * 2) % 1 < .10) - .10 * ((yy * 4) % 1 < .18)
    a = np.clip(lum, 0, 1.2)[..., None] * np.asarray(rgb, float)
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def gold(size=32):
    a = np.full((size, size, 3), (250, 200, 70), float) * (.9 + .15 * np.random.default_rng(1).random((size, size, 1)))
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def sea(size=256):
    """bright water, ripples that tile"""
    y, x = np.mgrid[0:size, 0:size] * 2 * np.pi / size
    w = np.sin(3 * y + 1.4 * np.sin(2 * x) + np.sin(x)) * .5 + np.sin(7 * y + 1.8 * np.sin(3 * x + 1)) * .3 + np.sin(5 * y - 2 * x + np.sin(4 * x)) * .3
    t = np.clip(.5 + .42 * w, 0, 1)[..., None]
    a = np.array((14, 104, 160.)) * (1 - t) + np.array((48, 178, 204.)) * t
    a += np.clip((t - .86) / .14, 0, 1) * 70
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def make(folder):
    out = {}
    for c, rgb in ROOFS.items():
        out["bdr_roof_%s.png" % c] = straw(rgb) if c == "thatch" else tiles(rgb)
        out["bdr_ridge_%s.png" % c] = ridge(np.asarray(rgb) * .82)
    out["bdr_gold.png"] = gold()
    out["bdr_sea.png"] = sea()
    for n, im in out.items():
        im.quantize(128, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB").save(folder / n, optimize=True)
    return sorted(out)
