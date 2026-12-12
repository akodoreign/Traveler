"""An original clipped-boxwood hedge texture (colour + OpenGL normal), seamless, for the Bayushi courtyard maze.

Thousands of small overlapping leaves, each lit from above with a darker edge, laid over a near-black green
background so the gaps read as depth.  A height buffer (later leaves sit higher) gives the normal map.
"""
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 512


def leaf_shape(length, width, angle):
    pts = []
    for k in range(16):
        t = k / 16 * 2 * pi
        x, y = cos(t) * length / 2, sin(t) * width / 2 * (1 - .35 * cos(t))      # a little pointed at one end
        pts.append((x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle)))
    return pts


def make(out_dir, name="rs1_hedge_boxwood", seed=581):
    rng = np.random.default_rng(seed)
    big = SIZE * 3                                       # draw on a 3x3 canvas, keep the centre: seamless
    colour = Image.new("RGB", (big, big), (14, 34, 16))
    height = Image.new("L", (big, big), 0)
    dc, dh = ImageDraw.Draw(colour), ImageDraw.Draw(height)
    n = 5200
    for k in range(n):
        x, y = rng.uniform(0, SIZE, 2)
        length, width = rng.uniform(13, 21), rng.uniform(6, 10)
        angle = rng.uniform(0, 2 * pi)
        layer = k / n                                     # later leaves lie on top
        hue = rng.normal(0, 1)
        base = np.array([46 + 10 * hue, 104 + 22 * hue + 30 * layer, 38 + 6 * hue])
        lit = .72 + .38 * layer + rng.uniform(-.08, .08)
        for ox in (-SIZE, 0, SIZE):
            for oy in (-SIZE, 0, SIZE):
                cx, cy = x + SIZE + ox, y + SIZE + oy
                if not (-30 < cx - SIZE < SIZE + 30 and -30 < cy - SIZE < SIZE + 30):
                    continue
                pts = [(cx + px, cy + py) for px, py in leaf_shape(length, width, angle)]
                edge = tuple(int(v) for v in np.clip(base * lit * .62, 0, 255))
                fill = tuple(int(v) for v in np.clip(base * lit, 0, 255))
                dc.polygon(pts, fill=fill, outline=edge)
                # a pale midrib and a sunlit half
                hx, hy = cos(angle) * length * .42, sin(angle) * length * .42
                dc.line([(cx - hx, cy - hy), (cx + hx, cy + hy)],
                        fill=tuple(int(v) for v in np.clip(base * lit * 1.22, 0, 255)), width=1)
                dh.polygon(pts, fill=int(70 + 185 * layer))
    crop = (SIZE, SIZE, 2 * SIZE, 2 * SIZE)
    col = colour.crop(crop).filter(ImageFilter.GaussianBlur(.35))
    h = np.asarray(height.crop(crop).filter(ImageFilter.GaussianBlur(1.2)), dtype=float) / 255.
    # a little ambient occlusion from the height: gaps darker
    ao = np.clip(.55 + .6 * h, 0, 1.05)[..., None]
    rgb = np.asarray(col, dtype=float) * ao
    grey = rgb.mean(-1, keepdims=True)
    rgb = grey + (rgb - grey) * 1.0                       # rich boxwood green
    rgb *= 128. / max(rgb[..., 1].mean(), 1.)             # headroom: vertex colour shades it down, never up
    out_dir = Path(out_dir)
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(out_dir / f"{name}.png")
    gy, gx = np.gradient(np.pad(h, 2, mode="wrap"))[0][2:-2, 2:-2], np.gradient(np.pad(h, 2, mode="wrap"))[1][2:-2, 2:-2]
    nrm = np.dstack([-gx * 6, gy * 6, np.ones_like(h)])
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    Image.fromarray(np.uint8(np.clip((nrm + 1) * 127.5, 0, 255))).save(out_dir / f"{name}_n.png")
    return f"{name}.png", f"{name}_n.png", float(rgb.mean() / 255.)


if __name__ == "__main__":
    import sys
    print(make(sys.argv[1] if len(sys.argv) > 1 else "."))
