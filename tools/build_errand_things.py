"""The things some errands ask for were never made: the silk merchant's seal, the tide notes, the watch's message tube, the
gull's feather and the reed flute, and the traitor's gate after the fire (M287). index.json named them, and the missing
files stopped the whole set of the map from loading. Each errand thing lies on a small red offering stand beside the
shrine where the errand says it is; the burnt gate is the cedar gate's mesh with a charred picture.

../venv/Scripts/python -X utf8 -E tools/build_errand_things.py            (needs _art/sources/environment3d)"""
import json
from math import cos, pi, sin
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_mini3d as B                                                    # noqa: E402
from brighten_dungeons import read                                          # noqa: E402

ENV = B.ENV
PLACE = {"M753": ("silk_seal", 2.23), "M755": ("tide_notes", 1.97), "M756": ("message_tube", 1.96), "M757": ("feather", 2.2), "M760": ("flute", 2.0)}


def stand():
    g = B.Geometry()
    B.box(g, -.34, .34, -.26, .26, -.4, .3, "lacquer")                      # (goes into the ground: slopes)
    B.box(g, -.46, .46, -.36, .36, .3, .36, "lacquer")
    B.box(g, -.4, .4, -.3, .3, .36, .38, "paper")
    return g


def tube(g, x0, x1, y, z, r, m, n=10):
    p = [(cos(2 * pi * i / n) * r, sin(2 * pi * i / n) * r) for i in range(n)]
    for i in range(n):
        (a, b), (c, d) = p[i], p[(i + 1) % n]
        g.quad([(x0, y + a, z + b), (x1, y + a, z + b), (x1, y + c, z + d), (x0, y + c, z + d)], [(0, i / n), (1, i / n), (1, (i + 1) / n), (0, (i + 1) / n)], m)
        for x, s in ((x0, 1), (x1, -1)):
            q = [(x, y, z), (x, y + a, z + b), (x, y + c, z + d), (x, y, z)][::s]
            g.quad(q, [(.5, .5)] * 4, m)


def things():
    g = stand()                                                             # a square seal with its lion, on a folded cloth
    B.box(g, -.24, .24, -.18, .18, .38, .43, "jade")
    B.box(g, -.12, .12, -.12, .12, .43, .68, "crimson", "gold")
    B.box(g, -.07, .07, -.05, .05, .68, .8, "gold")
    B.put("errand_silk_seal", g)
    g = stand()                                                             # a tied bundle of pages
    for i, (dx, dy) in enumerate(((0, 0), (.02, -.01), (-.02, .015), (.01, .01))):
        B.box(g, -.26 + dx, .26 + dx, -.18 + dy, .18 + dy, .38 + i * .045, .42 + i * .045, "card_edge", "paper")
    B.box(g, -.04, .04, -.2, .2, .37, .57, "crimson")
    B.put("errand_tide_notes", g)
    g = stand()                                                             # a bamboo tube, both ends sealed red
    tube(g, -.3, .3, 0, .48, .09, "straw")
    tube(g, -.34, -.27, 0, .48, .11, "crimson")
    tube(g, .27, .34, 0, .48, .11, "crimson")
    B.put("errand_message_tube", g)
    g = stand()                                                             # one long white feather, dark at the tip
    n = 9
    for i in range(n):
        x0, x1 = -.36 + .72 * i / n, -.36 + .72 * (i + 1) / n
        w = [.11 * sin(pi * min(1, .12 + k / n)) ** .7 for k in (i, i + 1)]
        z = [.42 + .12 * (k / n) ** 2 for k in (i, i + 1)]
        m = "ink" if i > n - 3 else "white"
        for s in (-1, 1):
            q = [(x0, 0, z[0] + .02), (x1, 0, z[1] + .02), (x1, s * w[1], z[1]), (x0, s * w[0], z[0])]
            g.quad(q[::s], [(0, 0), (1, 0), (1, 1), (0, 1)][::s], m)
    B.put("errand_feather", g)
    g = stand()                                                             # a reed flute, bound in three places
    tube(g, -.42, .42, 0, .45, .05, "wood")
    for x in (-.3, .05, .33):
        tube(g, x - .025, x + .025, 0, .45, .062, "crimson")
    for i in range(5):
        B.box(g, -.2 + i * .1 - .014, -.2 + i * .1 + .014, -.014, .014, .49, .505, "ink")
    B.put("errand_flute", g)


def burnt_gate():
    import io
    im = np.asarray(Image.open(io.BytesIO(read("tex/isawa_torii_ancient_cedar_fitted.png"))).convert("RGB"), float)
    lum = im.mean(-1, keepdims=True) / 255
    ember = np.clip((B.cloud(287, im.shape[0], 14)[..., None] - .66) * 6, 0, 1)
    if ember.shape[:2] != im.shape[:2]:
        ember = np.asarray(Image.fromarray((ember[..., 0] * 255).astype("uint8")).resize((im.shape[1], im.shape[0])), float)[..., None] / 255
    out = np.array((58, 50, 56)) * (.35 + 1.1 * lum) * (1 - ember) + np.array((255, 122, 36)) * ember
    Image.fromarray(np.clip(out, 0, 255).astype("uint8")).save(ENV / "tex/m287_torii_charred.png", optimize=True)
    pm = read("isawa_torii_ancient_cedar_fitted.pm").decode("utf8")
    (ENV / "m287_torii_charred.pm").write_text(pm.replace("tex/isawa_torii_ancient_cedar_fitted.png", "tex/m287_torii_charred.png"), encoding="utf8", newline="")


def main():
    B.pictures()
    things()
    for n in B.MADE:
        for ext in (".pm", ".mdl"):
            shutil.copyfile(B.WORK / ("mini_%s%s" % (n, ext)), ENV / ("mini_%s%s" % (n, ext)))
    burnt_gate()
    p = ENV / "index.json"
    ix = json.loads(p.read_text(encoding="utf8"))
    for mid, (name, y) in PLACE.items():
        ix[mid]["storyPlacements"][0]["pose"] = ["mini_errand_" + name, 44.5, y, 23.5, 1.0, 0.0]
    ix["M320"].pop("storyPlacements", None)                                 # (its sealed silk is the water row's, always there)
    p.write_text(json.dumps(ix, ensure_ascii=False, indent=2), encoding="utf8", newline="")
    print("%d errand things, the burnt gate" % len(B.MADE))


if __name__ == "__main__":
    main()
