"""The pictures of the Miko dance's stage (user 2026-12-22: "visual upgrades for Miko dance") -> resource/efx/dance.

    ../venv/Scripts/python -X utf8 -E tools/build_dance_art.py [--sheet FILE.jpg]

note_<lane>   (note_k_, mark_k_: the kabuki rehearsal's colours) the arrows that rise: a lacquered disc in the lane's silk colour, gold rim, white arrow
mark_<lane>   the marks they have to meet: an open gold ring with the arrow's outline
glow, ring    the light behind a hit and the circle that opens from it (white, tinted by the script)
petal_0..7    a cherry petal, turned an eighth further each time
thread, trail, veil   what an arrow rides on (a thin line of light), the light it leaves behind, and a breath of shade
              under the marks (user 2026-12-23: "the new colored bars really cover up the stages"; the silk lanes are gone)
beam          the soft light from above on the dancer
RokuganDance.sk draws them; without a picture it falls back to its old blocks.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/efx/dance"
LANES = {"left": (216, 58, 66), "down": (48, 146, 214), "up": (72, 176, 96), "right": (238, 172, 44)}
KABUKI = {"left": (222, 106, 40), "down": (84, 108, 190), "up": (236, 192, 52), "right": (58, 160, 92)}      # the curtain's colours, and gold
TURN = {"up": 0, "left": 90, "down": 180, "right": 270}
N = 128                 # finished size
S = 4                   # drawn larger, then brought down
ARROW = [(0, -34), (32, 0), (14, 0), (14, 30), (-14, 30), (-14, 0), (-32, 0)]


def disc(n):
    y, x = np.mgrid[0:n, 0:n]
    return (x - n / 2 + .5) / (n / 2), (y - n / 2 + .5) / (n / 2)


def arrow(n, grow=0.0):
    im = Image.new("L", (n, n), 0)
    k = n / 128.0
    pts = [(n / 2 + x * k, n / 2 + (y + 2) * k) for x, y in ARROW]
    d = ImageDraw.Draw(im)
    d.polygon(pts, fill=255)
    r = (4 + grow) * k
    d.line(pts + pts[:2], fill=255, width=int(2 * r), joint="curve")
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return im


def rgba(rgb, a):
    return Image.fromarray(np.uint8(np.clip(np.dstack([rgb, np.clip(a, 0, 1) * 255]), 0, 255)))


def down(im, n=N):
    """Bring down without dark edges (premultiplied)."""
    a = np.asarray(im, float)
    p = a[..., :3] * a[..., 3:] / 255.
    k = a.shape[0] // n
    shape = (n, k, a.shape[1] // k, k)
    al = a[..., 3].reshape(shape).mean((1, 3))
    c = np.stack([p[..., i].reshape(shape).mean((1, 3)) for i in range(3)], -1)
    c = np.where(al[..., None] > 0, c / np.maximum(al[..., None], 1e-6) * 255, c)
    return rgba(c, al / 255.)


def note(lane, col):
    n = N * S
    x, y = disc(n)
    r = np.hypot(x, y)
    col = np.array(col, float)
    shade = np.clip(1.12 - .55 * (y + .15) - .35 * r ** 3, .45, 1.5)[..., None]
    rgb = col * shade
    gloss = np.exp(-(((x + .05) / .52) ** 2 + ((y + .50) / .20) ** 2))[..., None]       # lacquer: a bright window near the top
    rgb = rgb + (255 - rgb) * .62 * gloss
    # seigaiha (waves), barely there
    cell = .26
    row = np.floor(y / (cell / 2))
    wx = (x / cell + .5 * (row % 2)) % 1 - .5
    wave = np.abs(np.hypot(wx * cell, (y % (cell / 2)) - cell / 2) / (cell / 2) % .34 - .17) < .025
    rgb = np.where(wave[..., None] & (r < .74)[..., None], rgb * .86, rgb)
    rim = np.clip(1 - np.abs(r - .83) / .075, 0, 1)
    gold = np.array([255, 214, 122]) * np.clip(1.25 - .75 * (y + .2), .55, 1.4)[..., None]
    m = np.clip(rim * 3, 0, 1)[..., None]
    rgb = rgb * (1 - m) + gold * m
    a = np.clip((.91 - r) / .012, 0, 1)
    im = rgba(rgb, a)
    ar = arrow(n).rotate(TURN[lane])
    dark = Image.fromarray(np.uint8(np.clip(col * .28, 0, 255) * np.ones((n, n, 1))))
    soft = arrow(n, 3).rotate(TURN[lane]).filter(ImageFilter.GaussianBlur(5 * S / 2))
    im.paste(dark, (0, 2 * S), Image.fromarray(np.uint8(np.asarray(soft) * .75)))
    im.paste(Image.new("RGB", (n, n), (255, 250, 236)), (0, 0), ar)
    # a halo of the lane's own light round the disc
    out = np.asarray(im, float)
    halo = .55 * np.exp(-((np.maximum(r, .9) - .9) / .05) ** 2) * (r > .88)
    al = out[..., 3] / 255.
    tot = al + halo * (1 - al)
    c = (out[..., :3] * al[..., None] + (col * .5 + 127) * (halo * (1 - al))[..., None]) / np.maximum(tot[..., None], 1e-6)
    return down(rgba(c, tot))


def mark(lane, col):
    n = N * S
    x, y = disc(n)
    r = np.hypot(x, y)
    col = np.array(col, float)
    ring = np.clip((.05 - np.abs(r - .84)) / .015, 0, 1)
    inner = np.clip((.80 - r) / .02, 0, 1) * .46
    gold = np.array([255, 222, 150]) * np.clip(1.15 - .5 * y, .7, 1.3)[..., None]
    rgb = np.where((ring > .02)[..., None], gold, col * .30)
    a = np.maximum(ring, inner)
    big, small = (np.asarray(arrow(n, g).rotate(TURN[lane]), float) / 255. for g in (2.2, -1.6))
    line = np.clip(big - small, 0, 1)
    rgb = rgb * (1 - line[..., None]) + np.array([255, 240, 205]) * line[..., None]
    return down(rgba(rgb, np.maximum(a, line)))


def petal(k):
    n = 64 * S
    ang = k * np.pi / 4 + .3
    x, y = disc(n)
    u, v = x * np.cos(ang) + y * np.sin(ang), -x * np.sin(ang) + y * np.cos(ang)
    u = u / (.55 + .4 * abs(np.cos(k * .8)))                                              # it also tumbles
    t = (v + .75) / 1.5
    half = .56 * np.sqrt(np.clip(t, 0, 1)) * np.sqrt(np.clip(1.08 - t, 0, 1)) * 1.7
    edge = half - np.abs(u) - np.clip(.18 - np.abs(u), 0, 1) * np.clip(t - .82, 0, 1) * 6     # the notch at the tip
    a = np.clip(edge / .03, 0, 1) * (t > 0) * (t < 1.02)
    rgb = np.array([255, 178, 204]) * (1 - t[..., None]) + np.array([255, 236, 243]) * t[..., None]
    rgb = rgb * (1 - .10 * np.exp(-(u / .035) ** 2))[..., None]
    return down(rgba(np.clip(rgb, 0, 255), a), 64)


def simple():
    x, y = disc(256)
    r = np.hypot(x, y)
    white = np.full((256, 256, 3), 255.)
    yield "glow", rgba(white, np.clip(1 - r, 0, 1) ** 2.2)
    yield "ring", rgba(white, np.exp(-((r - .82) / .045) ** 2) * (r < 1))
    y, x = np.mgrid[0:360, 0:32]
    u, t = np.abs(x - 15.5) / 16., y / 359.
    a = (.95 * np.exp(-(u / .075) ** 2) + .20 * np.exp(-(u / .42) ** 2)) * np.clip(t * 14, 0, 1) * (1 - t) ** .8
    yield "thread", rgba(np.full((360, 32, 3), 255.), a)
    y, x = np.mgrid[0:192, 0:96]
    u, t = np.abs(x - 47.5) / 48., y / 191.
    a = .85 * np.exp(-(u / (.62 * (1 - t) + .06)) ** 2) * (1 - t) ** 1.7
    yield "trail", rgba(np.full((192, 96, 3), 255.), a)
    x, y = disc(256)
    yield "veil", rgba(np.zeros((256, 256, 3)), .5 * np.clip(1 - np.hypot(x, y), 0, 1) ** 1.2)
    y, x = np.mgrid[0:360, 0:256]
    t = y / 359.
    w = .16 + .62 * t
    u = np.abs((x - 127.5) / 128.) / w
    yield "beam", rgba(np.full((360, 256, 3), 255.), .55 * np.exp(-(u * 1.35) ** 2) * (1 - t) ** .55 * np.clip(t * 9, 0, 1))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made = {}
    for lane, col in LANES.items():
        made["note_" + lane], made["mark_" + lane] = note(lane, col), mark(lane, col)
    for lane, col in KABUKI.items():
        made["note_k_" + lane], made["mark_k_" + lane] = note(lane, col), mark(lane, col)
    for k in range(8):
        made["petal_%d" % k] = petal(k)
    made.update(simple())
    for name, im in made.items():
        im.save(OUT / (name + ".png"), optimize=True)
    print(len(made), "pictures,", sum(f.stat().st_size for f in OUT.glob("*.png")) // 1024, "KB")
    if "--sheet" in sys.argv:
        sheet = Image.new("RGB", (1180, 440), (62, 52, 60))
        for i, lane in enumerate(LANES):
            sheet.paste(made["note_" + lane], (10 + i * 140, 10), made["note_" + lane])
            sheet.paste(made["mark_" + lane], (10 + i * 140, 150), made["mark_" + lane])
        for k in range(8):
            sheet.paste(made["petal_%d" % k], (10 + k * 70, 300), made["petal_%d" % k])
        for i, k in enumerate(("glow", "ring")):
            sheet.paste(made[k], (580 + i * 180, 10), made[k])
        sheet.paste(made["thread"], (980, 10), made["thread"])
        sheet.paste(made["trail"], (950, 200), made["trail"])
        sheet.paste(made["beam"].resize((110, 360)), (1064, 10), made["beam"].resize((110, 360)))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1], quality=90)


if __name__ == "__main__":
    main()
