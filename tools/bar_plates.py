"""The small lacquer plates of the battle bar ("This turn", "Next", "Rumble" and its gauge), drawn at five times their size on screen.
    venv/Scripts/python -X utf8 -E tools/bar_plates.py        -> remaster/out/resource/efx/portrait/_now.png ..."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RES = Path(__file__).resolve().parent.parent / "_tools/rpgcobo-tool/project/resource"
OUT = Path("E:/TravelerStage/remaster/out/resource/efx/portrait")
S = 5                                                                        # points per unit of the screen
D = 3                                                                        # drawn larger still, then made smaller


def grad(size, colours, up=True):
    w, h = size
    t = np.linspace(0, len(colours) - 1, h if up else w)
    c = np.stack([np.interp(t, range(len(colours)), [q[k] for q in colours]) for k in range(3)], 1).astype(np.uint8)
    return Image.fromarray(np.broadcast_to(c[:, None] if up else c[None], (h, w, 3)).copy(), "RGB")


GOLD = [(255, 236, 170), (232, 184, 92), (168, 112, 40), (222, 170, 84)]


def plate(size, text="", ground=((58, 16, 18), (24, 6, 10)), fill=None):
    w, h = size[0] * S * D, size[1] * S * D
    im = Image.new("RGBA", (w, h))
    e, r = round(h * .06), round(h * .42)
    for inset, colours in ((0, [(20, 6, 6)] * 2), (e * .35, GOLD), (e * 1.6, ground)):
        m = Image.new("L", (w, h))
        ImageDraw.Draw(m).rounded_rectangle((inset, inset, w - 1 - inset, h - 1 - inset), max(2, r - inset), fill=255)
        im.paste(grad((w, h), colours), (0, 0), m)
    gloss = Image.new("L", (w, h))
    ImageDraw.Draw(gloss).rounded_rectangle((e * 3, e * 2.2, w - e * 3, h * .46), r * .7, fill=46 if text else 24)
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (w, h), 255)] * 3 + [gloss.filter(ImageFilter.GaussianBlur(e))]))
    if text:
        size_ = round(h * .60)
        while True:
            font = ImageFont.truetype(str(RES / "font/SourceHanSans-Normal.ttc"), size_, index=0)
            gap = size_ * .10
            wide = sum(font.getlength(c) + gap for c in text) - gap
            if wide < w - h * .9 or size_ < 10:
                break
            size_ -= 2
        m = Image.new("L", (w, h))
        d, x = ImageDraw.Draw(m), (w - wide) / 2
        box = font.getbbox("H")
        for c in text:
            d.text((x, h / 2 - (box[1] + box[3]) / 2), c, font=font, fill=255, stroke_width=round(size_ * .025), stroke_fill=255)
            x += font.getlength(c) + gap
        dark = m.filter(ImageFilter.GaussianBlur(e * .8)).point(lambda v: min(255, v * 2))
        im.paste((10, 2, 4), (0, round(e * .6)), dark)
        im.paste(grad((w, h), [GOLD[0], GOLD[0], GOLD[1], GOLD[2]]), (0, 0), m)
    return im.resize((size[0] * S, size[1] * S), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plate((120, 13), "THIS TURN").crop((0, 0, 120 * S, 13 * S)).save(OUT / "_now.png")
    plate((64, 13), "NEXT").save(OUT / "_next.png")
    plate((88, 26), "RUMBLE").save(OUT / "_rumble.png")
    plate((192, 16), ground=((14, 8, 12), (34, 20, 26))).save(OUT / "_rumble_bar.png")
    w, h = 184 * S, 8 * S                                                    # the gauge is drawn out from the left: only up and down matter
    a = np.asarray(grad((w, h), [(150, 20, 10), (255, 120, 30), (255, 226, 120)], up=False)).astype(float)
    v = np.linspace(0, 1, h)[:, None, None]
    a = a * (1.12 - .62 * np.abs(v - .32) ** 1.1) + 70 * np.exp(-((v - .24) / .10) ** 2)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").save(OUT / "_rumble_fill.png")


if __name__ == "__main__":
    main()
