"""The two signs that slam onto the screen in the Phoenix trial (RokuganTrial.sk): the lawyers' ink burst (OBJECTION!, LOOK AT THIS!) and the
judge's vermilion seal (OVERRULED!), with the drops that fly when they land. All drawn here, original.
python -X utf8 -E tools/build_trial_stamps.py            -> project/resource/efx/battleui/trial_stamp_*.png"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_tools", "rpgcobo-tool", "project",
                                    "resource", "efx", "battleui"))
JP, EN = "C:/Windows/Fonts/YuGothB.ttc", "C:/Windows/Fonts/georgiab.ttf"
RED, CREAM, INK, GOLD = (200, 34, 24), (255, 246, 226), (16, 14, 30), (240, 196, 96)
RNG = np.random.default_rng(12)


def noise(w, h, cell):
    n = RNG.random((h // cell + 2, w // cell + 2))
    im = Image.fromarray((n * 255).astype("u1")).resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC).crop((0, 0, w, h))
    return np.asarray(im).astype("f4") / 255.0


def rough(mask, amount, cell):
    """pushes the edges of a mask about, as ink on paper does"""
    w, h = mask.size
    m = np.asarray(mask)
    dx, dy = (noise(w, h, cell) - .5) * amount, (noise(w, h, cell) - .5) * amount
    y, x = np.mgrid[0:h, 0:w]
    m = m[np.clip((y + dy).astype(int), 0, h - 1), np.clip((x + dx).astype(int), 0, w - 1)]
    return Image.fromarray(m).filter(ImageFilter.GaussianBlur(1.1))


def text(size, parts, stroke=0):
    im = Image.new("L", size, 0)
    d = ImageDraw.Draw(im)
    for s, font, px, x, y, bold in parts:
        d.text((x, y), s, 255, ImageFont.truetype(font, px), anchor="mm", stroke_width=bold + stroke, stroke_fill=255)
    return im


def layer(im, mask, rgb):
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", im.size, c) for c in rgb] + [mask]))


def save(im, name, w, h):
    im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name + ".png"), optimize=True)


def burst(name, jp, en, px, ink, edge, letters):
    W, H = 1520, 760
    pts = []
    n = 34
    for i in range(n * 2):
        a = math.pi * i / n
        r = (1.0 - .10 * RNG.random()) if i % 2 == 0 else (.70 + .07 * RNG.random())
        pts.append((W / 2 + math.cos(a) * r * W * .485, H / 2 + math.sin(a) * r * H * .475))
    im = Image.new("RGBA", (W, H))
    for grow, rgb in ((0, edge), (16, ink)):
        m = Image.new("L", (W, H), 0)
        k = 1 - grow / 330.0
        ImageDraw.Draw(m).polygon([(W / 2 + (x - W / 2) * (1 - grow / 700.0), H / 2 + (y - H / 2) * k) for x, y in pts], fill=255)
        layer(im, rough(m, 12, 16), rgb)
    t = [(jp, JP, px, W / 2, H * .42, 2), (en, EN, 118 if len(en) < 11 else 104, W / 2, H * .72, 2)]
    layer(im, rough(text((W, H), t, 11), 5, 14), CREAM)
    layer(im, rough(text((W, H), t), 4, 14), letters)
    save(im.rotate(3, Image.BICUBIC), name, 760, 380)


def overruled():
    W, H = 1400, 880
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((90, 100, W - 90, H - 100), 70, fill=255)
    d.rounded_rectangle((122, 132, W - 122, H - 132), 46, fill=0)
    d.rounded_rectangle((146, 156, W - 146, H - 156), 34, fill=255)
    cut = text((W, H), [("却下", JP, 390, W / 2, H * .40, 9), ("OVERRULED!", EN, 142, W / 2, H * .735, 3)])
    m = Image.fromarray(np.where(np.asarray(cut) > 127, 0, np.asarray(m)).astype("u1"))
    m = np.asarray(rough(m, 7, 16)).astype("f4")
    worn = noise(W, H, 5) * .5 + noise(W, H, 46) * .5                     # (where the seal did not take the ink)
    limit = np.where(np.arange(H) > H * .62, .13, .25)[:, None]              # (less worn where the small letters are)
    m = Image.fromarray((m * np.clip((worn - limit) * 14, 0, 1)).astype("u1"))
    im = Image.new("RGBA", (W, H))
    under = Image.new("L", (W, H), 0)
    ImageDraw.Draw(under).rounded_rectangle((90, 100, W - 90, H - 100), 70, fill=236)
    layer(im, rough(under, 13, 14), CREAM)                                 # (paper behind it: readable over anything)
    layer(im, m, RED)
    save(im.rotate(7, Image.BICUBIC), "trial_stamp_overruled", 700, 440)


def drops():
    W, H = 1400, 880
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for _ in range(150):
        a, r = RNG.random() * math.tau, .74 + .24 * RNG.random() ** 1.6
        x, y, s = W / 2 + math.cos(a) * r * W * .49, H / 2 + math.sin(a) * r * H * .49, 3 + 17 * RNG.random() ** 3
        for k in range(7):                                                 # (a drop with its tail towards the middle)
            q = 1 - k * .013 * (1 + s / 8)
            u = s * (1 - k / 7.5)
            px, py = W / 2 + (x - W / 2) * q, H / 2 + (y - H / 2) * q
            d.ellipse((px - u, py - u, px + u, py + u), fill=255)
    im = Image.new("RGBA", (W, H))
    layer(im, m.filter(ImageFilter.GaussianBlur(1.2)), (255, 255, 255))
    save(im, "trial_stamp_drops", 700, 440)


if __name__ == "__main__":
    burst("trial_stamp_objection", "異議あり!", "OBJECTION!", 244, INK, GOLD, RED)
    burst("trial_stamp_look", "これを見ろ!", "LOOK AT THIS!", 204, (10, 58, 44), GOLD, (0, 140, 88))
    overruled()
    drops()
