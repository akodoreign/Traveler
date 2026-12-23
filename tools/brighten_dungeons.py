"""The dungeons under Kyuden Hida and the Kaiu Wall were painted almost black (mean 15-40 of 255), so no light could show
them (user 2026-12-22: "battel arenas should never be that dark", "bright vibrant colors"). Writes a lifted copy of each
dark texture (tex/NAME_lit.png: same drawing and hue, brighter and a little richer), a copy of each terrain's material
file that uses them (NAME_lit.pm, same mesh) and points index.json at it. The old ones stay in the packs.

../venv/Scripts/python -X utf8 -E tools/brighten_dungeons.py [other checkout]"""
import io
import json
from pathlib import Path
import re
import sys
import zlib

import numpy as np
from PIL import Image

R = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
PROJECT = R / "_tools/rpgcobo-tool/project"
ENV = PROJECT / "resource/native_environment"
MAPS = "M148 M149 M150 M153 M157 M158 M170 M815".split()
ACTIVE = json.loads((PROJECT / "rtpacks/active.json").read_text(encoding="utf8"))["entries"]


def read(name):
    p = ENV / name
    if p.exists():
        return p.read_bytes()
    pak, off, size = ACTIVE["resource/native_environment/" + name][:3]
    with open(next((PROJECT / "rtpacks").glob("*/" + pak)), "rb") as f:
        f.seek(off)
        b = f.read(size)
    return zlib.decompress(b) if b[:1] == b"x" else b


def lift(raw):
    """the brighter picture, or None if it is bright enough"""
    im = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"), float) / 255
    lum = im @ np.array((.299, .587, .114))
    mean = lum.mean()
    if mean > .24:
        return None
    goal = .17 if mean < .065 else .27                              # (the deepest cracks stay the darkest thing there)
    lo, hi = .2, 1.
    for _ in range(18):                                             # the power that brings the mean to the goal
        g = (lo + hi) / 2
        lo, hi = (lo, g) if (lum ** g).mean() < goal else (g, hi)
    out = im * ((lum + 1e-4) ** g / (lum + 1e-4))[..., None]
    grey = out.mean(-1, keepdims=True)
    return Image.fromarray((np.clip(grey + (out - grey) * 1.25, 0, 1) * 255).astype("uint8"))


def main():
    ip = ENV / "index.json"
    ix = json.loads(ip.read_text(encoding="utf8"))
    done = {}
    for mid in MAPS:
        name = ix[mid]["terrain"].removesuffix("_lit")
        pm = read(name + ".pm").decode("utf8")
        for t in sorted(set(re.findall(r'texture0 = "([^"]+)"', pm))):
            if t not in done:
                im = lift(read(t))
                done[t] = t if im is None else t.replace(".png", "_lit.png")
                if im is not None:
                    im.save(ENV / done[t], optimize=True)
            pm = pm.replace('texture0 = "%s"' % t, 'texture0 = "%s"' % done[t])
        (ENV / (name + "_lit.pm")).write_text(pm, encoding="utf8", newline="")
        ix[mid]["terrain"] = name + "_lit"
    ip.write_text(json.dumps(ix, ensure_ascii=False, indent=2), encoding="utf8", newline="")
    print("%d maps, %d textures lifted" % (len(MAPS), sum(a != b for a, b in done.items())))


if __name__ == "__main__":
    main()
