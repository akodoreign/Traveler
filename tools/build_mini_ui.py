"""Interface art of the mini-games -> resource/efx/mini_ui/*.png (user 2026-12-22: "when doing these interfaces, try a
more modern RPG look to the interfaces").  Glass panels, gold hairlines, soft light.  RokuganMini.sk draws them (art()).
Straight alpha; every picture is painted at 1.5x its size on the 1280x720 screen."""
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/efx/mini_ui"
K, SS = 1.5, 3
GOLD, PALE = (233, 190, 98), (255, 233, 176)
TOP, BOT, PLUM = (30, 48, 84), (12, 16, 34), (58, 26, 74)


def px(v):
    return int(round(v * K * SS))


def mask(w, h, draw):
    m = Image.new("L", (px(w), px(h)), 0)
    draw(ImageDraw.Draw(m))
    return m


def flat(m, col, a=1.):
    im = Image.new("RGBA", m.size, col + (0,))
    im.putalpha(m.point(lambda v: int(v * a)))
    return im


def grad(size, top, bot, side=None, k=.55):
    w, h = size
    y = np.linspace(0, 1, h)[:, None, None]
    x = np.linspace(0, 1, w)[None, :, None]
    a = np.array(top)[None, None] * (1 - y) + np.array(bot)[None, None] * y
    a = np.broadcast_to(a, (h, w, 3)).copy()
    if side:
        t = np.clip((x + y - .9) * k * 1.4, 0, 1)
        a = a * (1 - t) + np.array(side)[None, None] * t
    return Image.fromarray(a.astype("uint8"), "RGB")


def fade(size, left=0., right=0., power=1.4):
    """a mask that dies away over the given share of each side"""
    w, h = size
    x = np.linspace(0, 1, w)
    v = np.ones(w)
    if left:
        v *= np.clip(x / left, 0, 1) ** power
    if right:
        v *= np.clip((1 - x) / right, 0, 1) ** power
    return Image.fromarray(np.broadcast_to((v * 255)[None], (h, w)).astype("uint8"), "L")


def over(base, m, col, a=1.):
    base.alpha_composite(flat(m, col, a))


def save(name, im):
    im = im.resize((im.width // SS, im.height // SS), Image.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / (name + ".png"))
    return im


def gem(d, x, y, r, f=255):
    d.polygon([(px(x), px(y - r)), (px(x + r), px(y)), (px(x), px(y + r)), (px(x - r), px(y))], fill=f)


def waves(w, h, r=26):
    """the seigaiha wave pattern, thin lines"""
    def go(d):
        for j in range(int(h / (r / 2)) + 3):
            for i in range(int(w / (2 * r)) + 2):
                cx, cy = i * 2 * r + (r if j % 2 else 0), j * r / 2
                for q in (1., .7, .4):
                    d.arc([px(cx - r * q), px(cy - r * q), px(cx + r * q), px(cy + r * q)], 180, 360, fill=255, width=px(1.1))
    return mask(w, h, go)


def glass(w, h, m, r, pattern=False, alpha=.93):
    """a rounded glass body in a w x h picture, m = margin round it"""
    body = mask(w, h, lambda d: d.rounded_rectangle([px(m), px(m), px(w - m) - 1, px(h - m) - 1], px(r), fill=255))
    im = Image.new("RGBA", body.size, (4, 6, 16, 0))
    sh = body.filter(ImageFilter.GaussianBlur(px(m * .42)))
    over(im, ImageChops.offset(sh, 0, px(m * .16)), (4, 6, 16), .62)
    g = grad(body.size, TOP, BOT, PLUM)
    g.putalpha(body.point(lambda v: int(v * alpha)))
    im.alpha_composite(g)
    if pattern:
        p = ImageChops.multiply(waves(w, h), body)
        x = np.linspace(0, 1, body.width)[None, :]
        y = np.linspace(0, 1, body.height)[:, None]
        t = Image.fromarray((np.clip(x * .75 + y * .75 - .55, 0, 1) * 255).astype("uint8"), "L")
        over(im, ImageChops.multiply(p, t), (140, 190, 240), .30)
    sheen = mask(w, h, lambda d: d.rounded_rectangle([px(m), px(m), px(w - m) - 1, px(m + (h - 2 * m) * .42)], px(r), fill=255))
    v = np.linspace(1, 0, body.height)[:, None] ** 2.2
    over(im, ImageChops.multiply(sheen, Image.fromarray(np.broadcast_to(v * 255, (body.height, body.width)).astype("uint8"), "L")), (170, 205, 255), .20)
    return im, body


def rim(w, h, m, r, wide):
    def go(d):
        d.rounded_rectangle([px(m), px(m), px(w - m) - 1, px(h - m) - 1], px(r), outline=255, width=max(1, px(wide)))
    return mask(w, h, go)


def panel():
    w, h, m = 900, 380, 40
    im, _ = glass(w, h, m, 18, True)
    line = rim(w, h, m, 18, 1.8)
    over(im, line.filter(ImageFilter.GaussianBlur(px(4))), GOLD, .9)
    over(im, line, GOLD)
    over(im, rim(w, h, m + 8, 12, .8), GOLD, .35)
    def deco(d):
        for y in (m, h - m):
            gem(d, w / 2, y, 9)
            for s in (-1, 1):
                gem(d, w / 2 + s * 20, y, 4.5)
        for x in (m, w - m):
            gem(d, x, h / 2, 6)
        d.rectangle([px(w / 2 - 230), px(m + 73), px(w / 2 + 230), px(m + 74.4)], fill=255)
    dm = mask(w, h, deco)
    over(im, dm.filter(ImageFilter.GaussianBlur(px(5))), GOLD, .8)
    over(im, dm, PALE)
    return save("panel", im)


def ribbon():
    """the title at the top left: dark glass that dies away to the right, a gem, a gold line"""
    w, h = 760, 78
    im = grad((px(w), px(h)), (34, 58, 104), (14, 18, 40)).convert("RGBA")
    im.putalpha(ImageChops.multiply(fade(im.size, 0, .62), mask(w, h, lambda d: d.rectangle([0, 0, px(w), px(h - 14)], fill=235))))
    ln = ImageChops.multiply(mask(w, h, lambda d: d.rectangle([0, px(h - 15), px(w), px(h - 13)], fill=255)), fade(im.size, 0, .7))
    over(im, ln.filter(ImageFilter.GaussianBlur(px(3))), GOLD, .9)
    over(im, ln, PALE)
    g = mask(w, h, lambda d: (gem(d, 34, 32, 13), gem(d, 34, h - 14, 5)))
    over(im, g.filter(ImageFilter.GaussianBlur(px(4))), GOLD, .9)
    over(im, g, GOLD)
    over(im, mask(w, h, lambda d: gem(d, 34, 32, 7)), (196, 52, 58))
    return save("ribbon", im)


def bar():
    """the message at the bottom: fades at both ends"""
    w, h = 1000, 58
    im = grad((px(w), px(h)), (30, 48, 88), (12, 15, 34)).convert("RGBA")
    f = fade(im.size, .3, .3)
    im.putalpha(ImageChops.multiply(f, mask(w, h, lambda d: d.rectangle([0, px(4), px(w), px(h - 4)], fill=228))))
    ln = ImageChops.multiply(mask(w, h, lambda d: (d.rectangle([0, px(3), px(w), px(4.4)], fill=255), d.rectangle([0, px(h - 4.4), px(w), px(h - 3)], fill=255))), fade(im.size, .42, .42))
    over(im, ln.filter(ImageFilter.GaussianBlur(px(2))), GOLD, .8)
    over(im, ln, PALE)
    return save("bar", im)


def chip():
    w, h, m = 176, 84, 10
    im, _ = glass(w, h, m, 14, False, .88)
    ln = rim(w, h, m, 14, 1.4)
    over(im, ln, GOLD, .8)
    dm = mask(w, h, lambda d: gem(d, w / 2, m, 5))
    over(im, dm, PALE)
    return save("chip", im)


def button(name, on):
    w, h, m = 330, 76, 12
    if on:
        body = mask(w, h, lambda d: d.rounded_rectangle([px(m), px(m), px(w - m) - 1, px(h - m) - 1], px(26), fill=255))
        im = Image.new("RGBA", body.size, GOLD + (0,))
        over(im, body.filter(ImageFilter.GaussianBlur(px(5))), (255, 196, 84), .85)
        g = grad(body.size, (255, 232, 160), (226, 150, 48))
        g.putalpha(body)
        im.alpha_composite(g)
        over(im, rim(w, h, m, 26, 1.6), (255, 248, 220))
        over(im, mask(w, h, lambda d: (gem(d, 36, h / 2, 6), gem(d, w - 36, h / 2, 6))), (120, 48, 30))
    else:
        im, _ = glass(w, h, m, 26, False, .8)
        over(im, rim(w, h, m, 26, 1.4), (150, 164, 200), .8)
    return save(name, im)


def key(name, w, h, on):
    m = 5
    W, H = w + 2 * m, h + 2 * m
    r = min(11, h * .28)
    im = Image.new("RGBA", (px(W), px(H)), (6, 8, 18, 0))
    box = lambda a, b: mask(W, H, lambda d: d.rounded_rectangle([px(m), px(m + a), px(W - m) - 1, px(H - m - b) - 1], px(r), fill=255))
    if on:
        over(im, box(0, 0).filter(ImageFilter.GaussianBlur(px(3))), (255, 190, 80), .95)
    over(im, box(0, 0), (120, 70, 22) if on else (16, 20, 38))
    g = grad((px(W), px(H)), (255, 234, 168) if on else (250, 250, 255), (238, 168, 62) if on else (186, 196, 222))
    g.putalpha(box(0, 5))
    im.alpha_composite(g)
    return save(name, im)


def tag(name, on):
    w, h, m = 304, 76, 6
    im, body = glass(w, h, m, 12, False, .92)
    if on:
        g = grad(body.size, (232, 74, 62), (142, 24, 44))
        g.putalpha(body)
        im.alpha_composite(g)
    over(im, rim(w, h, m, 12, 2. if on else 1.2), PALE if on else (150, 164, 200), 1. if on else .8)
    return save(name, im)


PLATES = {"a": (124, 142), "b": (300, 132), "c": (452, 170), "d": (452, 104), "e": (780, 122), "f": (960, 64)}   # RokuganMini.sk plate()


def plate(name, w, h):
    m = 8
    W, H = w + 2 * m, h + 2 * m
    im, _ = glass(W, H, m, 12, h > 120, .9)
    ln = rim(W, H, m, 12, 1.5)
    over(im, ln.filter(ImageFilter.GaussianBlur(px(2.5))), GOLD, .7)
    over(im, ln, GOLD, .95)
    dm = mask(W, H, lambda d: (gem(d, W / 2, m, 5), gem(d, W / 2, H - m, 5)))
    over(im, dm, PALE)
    return save("plate_" + name, im)


def track():
    w, h = 960, 18
    im = Image.new("RGBA", (px(w), px(h)), (0, 0, 0, 0))
    over(im, mask(w, h, lambda d: d.rounded_rectangle([0, 0, px(w) - 1, px(h) - 1], px(9), fill=255)), (10, 14, 30), .85)
    over(im, mask(w, h, lambda d: d.rounded_rectangle([0, 0, px(w) - 1, px(h) - 1], px(9), outline=255, width=px(1.4))), GOLD, .9)
    save("track", im)
    im = grad((px(w), px(h)), (255, 236, 160), (232, 150, 44)).convert("RGBA")
    save("fill", im)
    im = grad((px(32), px(h)), (255, 255, 255), (170, 170, 180)).convert("RGBA")
    save("fillw", im)


def small():
    def disc(r, soft):
        n = px(24)
        y, x = np.mgrid[0:n, 0:n]
        q = np.hypot(x - n / 2 + .5, y - n / 2 + .5) / (n / 2)
        a = np.clip((r - q) / .06, 0, 1) + soft * np.clip(1 - q, 0, 1) ** 2
        im = Image.new("RGBA", (n, n), (255, 255, 255, 0))
        im.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"), "L"))
        return im
    save("dot", disc(.5, .9))
    g = mask(28, 28, lambda d: gem(d, 14, 14, 9))
    im = Image.new("RGBA", g.size, (255, 255, 255, 0))
    over(im, g.filter(ImageFilter.GaussianBlur(px(2.5))), (255, 255, 255), .7)
    over(im, g, (255, 255, 255))
    save("gem", im)
    # the aiming ring (tinted in the game): two arcs with a gap, ticks, a dark edge so it reads on snow and sky
    w = 170
    def ring(d, k):
        for a in range(4):
            d.arc([px(12), px(12), px(w - 12), px(w - 12)], a * 90 + 12, a * 90 + 78, fill=255, width=px(4 + k))
        for a in range(4):
            c, s = cos(a * pi / 2), sin(a * pi / 2)
            x0, y0, x1, y1 = w / 2 + c * 54, w / 2 + s * 54, w / 2 + c * 80, w / 2 + s * 80
            d.line([px(x0), px(y0), px(x1), px(y1)], fill=255, width=px(3 + k))
    a, b = mask(w, w, lambda d: ring(d, 0)), mask(w, w, lambda d: ring(d, 3))
    im = Image.new("RGBA", a.size, (10, 10, 24, 0))
    over(im, b.filter(ImageFilter.GaussianBlur(px(1.2))), (10, 10, 24), .75)
    over(im, a, (255, 255, 255))
    save("ring", im)
    # the screen behind a panel: dark round the edges, clear enough in the middle to see the stage
    n = 240
    y, x = np.mgrid[0:n * 9 // 16, 0:n]
    q = np.hypot((x / n - .5) * 1.5, (y / (n * 9 / 16) - .5) * 1.25)
    im = Image.new("RGBA", (n, n * 9 // 16), (8, 10, 26, 0))
    im.putalpha(Image.fromarray((np.clip(.34 + q * .5, 0, .8) * 255).astype("uint8"), "L"))
    im.save(OUT / "dim.png")


GROUNDS = [(242, 180, 60), (74, 160, 226), (222, 82, 56), (104, 182, 92), (166, 108, 212), (240, 132, 168), (48, 178, 164), (236, 206, 132)]


def faces():
    """Fujio's cards: every portrait on a bright ground (the engine shows a clear background as black on a solid card)"""
    src = OUT.parents[1] / "bust"
    dst = OUT.parent / "memory_faces"
    dst.mkdir(exist_ok=True)
    n = 200
    y, x = np.mgrid[0:n, 0:n] / (n - 1.)
    glow = np.clip(1.15 - np.hypot(x - .5, y - .38) * 1.1, 0, 1)[..., None]
    for i, d in enumerate(sorted(p for p in src.iterdir() if (p / "neutral.png").is_file())):
        c = np.array(GROUNDS[i % len(GROUNDS)], float)
        g = Image.fromarray(np.clip(c * (.62 + .5 * glow) + 60 * glow ** 3, 0, 255).astype("uint8"), "RGB").convert("RGBA")
        b = Image.open(d / "neutral.png").convert("RGBA")
        k = max(n / b.width, n / b.height)
        b = b.resize((round(b.width * k), round(b.height * k)), Image.LANCZOS)
        g.alpha_composite(b.crop(((b.width - n) // 2, 0, (b.width - n) // 2 + n, n)))
        g.convert("RGB").save(dst / (d.name + ".webp"), quality=82)
    print(len(list(dst.glob("*.webp"))), "card faces,", sum(q.stat().st_size for q in dst.glob("*.webp")) // 1024, "KB")


def duel_lights():
    """Soft radial falloff and a four-point spark, tinted by each mask at runtime."""
    n = px(84)
    y, x = np.mgrid[-1:1:n*1j, -1:1:n*1j]
    for name, light in (("glow", np.maximum(0, 1 - np.hypot(x, y)) ** 2),
                        ("star", np.maximum(0, 1 - np.sqrt(abs(x)) - np.sqrt(abs(y))) ** .65)):
        save("duel_" + name, flat(Image.fromarray((255 * light).astype("uint8")), (255, 255, 255)))


def duel_crests():
    """Radial strokes around the target. Leave room for the face and timing cue."""
    # Each point is (radius, sideways offset) along one stroke of the wheel.
    shapes = {
        "metal": (12, "#83d6ff", [(25, 0), (50, -7), (107, -4), (60, 4)]),
        "wood": (9, "#93e25f", [(25, 1), (43, -12), (68, -14), (94, -4), (77, -1), (62, 9), (47, 9)]),
        "fire": (10, "#ff632b", [(22, 0), (46, -17), (65, -14), (88, -25), (78, -9), (59, -1),
                                   (82, 3), (103, -4), (82, 14), (54, 15)]),
        "water": (7, "#3ebfff", [(24, 0), (34, -17), (57, -25), (76, -19), (90, -3), (90, 14), (80, 26),
                                    (66, 27), (56, 16), (63, 5), (72, 4), (68, 13), (73, 17), (79, 9),
                                    (75, -3), (61, -9), (42, -4)]),
        "earth": (8, "#ffad45", [(25, 0), (64, -18), (93, -2), (68, 13)]),
        "stone": (11, "#b3a6f9", [(32, 2), (48, -14), (82, -9), (89, 3), (74, 14), (49, 9)]),
        "silk": (8, "#ff82c1", [(24, 0), (43, -14), (68, -17), (88, -6), (100, 12), (86, 3),
                                  (64, -1), (50, 6), (77, 8), (91, 24), (67, 18), (48, 19)]),
    }
    for name, (count, color, shape) in shapes.items():
        im = Image.new("RGBA", (px(224),) * 2)
        pen = ImageDraw.Draw(im)
        for i in range(count):
            a = 2 * pi * i / count + .24
            scale = 1 - .21 * (i % 2)

            def point(r, v):
                return (px(112 + scale * (r*cos(a) - v*sin(a))),
                        px(112 + scale * (r*sin(a) + v*cos(a))))

            pts = [point(r, v) for r, v in shape]
            pen.polygon(pts, color)
            pen.line(pts + pts[:1], "#251932", width=px(2.3), joint="curve")
            pen.line(pts[:4], "#ffedb5", width=px(1.15), joint="curve")
            pen.polygon([point(28, 0), point(53, -6), point(75, -5), point(49, 0)], "#fffadd")
            for r, v, size in [(98, -16, 2.1), (104, -13, 1.1), (89, -22, 1.4)]:
                x, y = point(r, v)
                b = px(size)
                pen.ellipse((x-b, y-b, x+b, y+b), "#ffe8a0")
        save("duel_" + name, im)


def mask_badges():
    """Round duel emblems. Use the game's material colours with a different silhouette per element."""
    import json
    palette = json.loads((OUT.parents[1] / "sadane/sadane.json").read_bytes())["colour"]
    # Coordinates on a 64-unit circle. Faceted metal, leaf, flame, drop, furrows, crag and a silk knot.
    shapes = {
        "Metal": [(14, 23, 23, 16, 42, 16, 50, 23, 32, 49)],
        "Wood": [(17, 44, 16, 34, 18, 26, 24, 21, 32, 19, 47, 14, 46, 29, 43, 37, 37, 43, 29, 46)],
        "Fire": [(31, 50, 22, 47, 16, 40, 16, 32, 21, 24, 23, 31, 29, 22, 28, 11,
                  38, 19, 41, 29, 45, 22, 49, 34, 47, 42, 41, 48)],
        "Water": [(32, 11, 45, 30, 47, 37, 44, 44, 39, 49, 32, 51, 25, 49, 20, 44, 17, 37, 19, 30)],
        "Earth": [(12, 29, 32, 17, 52, 29, 32, 36), (15, 34, 32, 40, 49, 34, 49, 39, 32, 46, 15, 39)],
        "Stone": [(12, 44, 23, 25, 28, 32, 37, 15, 52, 44)],
        "Silk": [(15, 21, 24, 21, 32, 29, 40, 21, 49, 21, 47, 37, 38, 35, 44, 47,
                  37, 45, 32, 35, 27, 45, 20, 47, 26, 35, 17, 37)],
    }
    cuts = {
        "Metal": [(17, 24, 47, 24, 32, 28), (25, 24, 33, 44, 30, 25)],
        "Wood": [(14, 46, 41, 21, 20, 47)],
        "Fire": [(26, 49, 25, 43, 34, 30, 33, 37, 39, 41, 37, 48, 32, 50)],
        "Water": [(22, 34, 25, 38, 31, 42, 37, 44, 31, 46, 25, 43, 22, 39)],
        "Earth": [(22, 28, 32, 22, 42, 28, 32, 26)],
        "Stone": [(37, 24, 36, 35, 42, 40), (23, 32, 20, 40, 27, 37)],
        "Silk": [(21, 25, 28, 31, 21, 31), (43, 25, 36, 31, 43, 31)],
    }
    for element, rgb in palette.items():
        size = px(64)
        im = Image.new("RGBA", (size, size))
        draw = ImageDraw.Draw(im)
        base = tuple(int(v * .34) for v in rgb)
        for radius, color in [(32, BOT), (30, GOLD), (28, base), (25, tuple(rgb)), (24, base)]:
            draw.ellipse((px(32-radius), px(32-radius), px(32+radius)-1, px(32+radius)-1), fill=color)
        for paths, color in [(shapes[element], tuple(int(164 + v * .35) for v in rgb)), (cuts[element], base)]:
            for poly in paths:
                draw.polygon([px(v) for v in poly], fill=color)
        save("mask_" + element.lower(), im)


if __name__ == "__main__":
    mask_badges()
    duel_lights()
    duel_crests()
    faces()
    ims = [panel(), ribbon(), bar(), chip(), button("btn", 0), button("btn_on", 1)]
    for n, w, h in (("key_s", 38, 38), ("key_m", 78, 38), ("key_l", 170, 50)):
        ims += [key(n, w, h, 0), key(n + "_on", w, h, 1)]
    ims += [tag("tag", 0), tag("tag_on", 1)]
    ims += [plate(k, *v) for k, v in PLATES.items()]
    track(), small()
    print(sum(p.stat().st_size for p in OUT.glob("*.png")) // 1024, "KB")
    import sys
    if len(sys.argv) > 1:
        s = Image.new("RGBA", (1600, 1000), (120, 150, 130, 255))
        x = y = row = 0
        for im in ims + [Image.open(OUT / "ring.png"), Image.open(OUT / "gem.png")]:
            if x + im.width > 1600:
                x, y, row = 0, y + row, 0
            s.alpha_composite(im, (x, y))
            x, row = x + im.width, max(row, im.height)
        s.convert("RGB").save(sys.argv[1], quality=90)
