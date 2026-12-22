"""Skins for the story ratlings on the Nezumi Warrior's 3D body (user 2026-12-21: Squeak as a flat sprite "sticks out").

The warrior's texture (resource/native_foe/tex/ep101_hunyuan_color_srgb.png) separates by colour: navy = clothes,
olive = fur, pink = skin and tail, red-brown = leather. Each ratling repaints the clothes and the fur and keeps the
light and shade of the original. Used by plugin/rokugan/RokuganRatlings.sk.
SOURCE is the texture unpacked with tools/rt_packs.py extract.   python -E tools/gen_ratling_skins.py SOURCE"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_tools", "rpgcobo-tool", "project", "resource",
                   "native_foe", "tex")
#        name: clothes colour, fur colour, brightness of clothes / fur, skin gain
SKINS = {"ep351_squeak": ((150, 72, 44), (166, 128, 92), 1.55, 1.30, 1.10),            # rust rags, warm brown fur
         "ep354_young_nezumi": ((172, 142, 96), (188, 160, 124), 1.60, 1.40, 1.18),    # undyed hemp, pale fur
         "ep357_stichkik": ((92, 104, 78), (150, 148, 144), 1.35, 1.25, 0.92)}         # faded green, grey fur


def soft(mask):
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), float)[..., None] / 255


def paint(src, cloth, fur, gc, gf, gs):
    a = np.asarray(src, float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = a @ (0.30, 0.59, 0.11)
    hi, lo = a.max(2), a.min(2)
    sat = (hi - lo) / np.maximum(hi, 1)
    is_cloth = (b >= r * 0.97) | ((lum < 46) & (sat < 0.22))
    is_fur = ~is_cloth & (g > r * 0.80) & (sat < 0.42)
    out = np.clip(a * gs, 0, 255)

    def dye(colour, gain, mid):
        c = np.array(colour, float)
        return np.clip(c / (c @ (0.30, 0.59, 0.11)) * (lum[..., None] * gain + mid), 0, 255)

    for mask, layer in ((is_cloth, dye(cloth, gc, 16)), (is_fur, dye(fur, gf, 10))):
        m = soft(mask)
        out = out * (1 - m) + layer * m
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def main():
    src = Image.open(sys.argv[1]).convert("RGB")
    os.makedirs(OUT, exist_ok=True)
    for name, spec in SKINS.items():
        paint(src, *spec).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, name + ".png"), optimize=True)
        print(name)


if __name__ == "__main__":
    main()
