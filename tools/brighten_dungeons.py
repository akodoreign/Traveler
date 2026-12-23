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

R = Path(sys.argv[1] if len(sys.argv) > 1 and "brighten" in sys.argv[0] else Path(__file__).resolve().parents[1])
PROJECT = R / "_tools/rpgcobo-tool/project"
ENV = PROJECT / "resource/native_environment"
MAPS = "M148 M149 M150 M153 M157 M158 M170 M815".split()
#   dull grounds elsewhere, wherever they are used: picture -> how bright it becomes (0-1)
GROUNDS = {"cakon_silt": .30, "cakon_river_grass": .31, "cakon_market_setts": .30, "cakon_market_setts_daylight_palette": .30, "cakon_paddy_moss": .32,
           "cakon_tomie_ash": .29, "furnace_ash": .30, "furnace_basalt": .29, "waste_taint_story_palette_dried": .19,
           "waste_earth_story_palette_dried": .2, "shadowlands_blackpitch_story_palette": .16, "waste_shale_story_palette": .27}
#   the waste is burnt rock, not paint: less colour
RICH = {"waste_taint_story_palette_dried": .8, "waste_earth_story_palette_dried": 1., "shadowlands_blackpitch_story_palette": .54, "cakon_market_setts": 1.8,
        "cakon_market_setts_daylight_palette": 1.8}
ACTIVE = json.loads((PROJECT / "rtpacks/active.json").read_text(encoding="utf8"))["entries"]


def read(name):
    p = ENV / name
    if p.exists():
        return p.read_bytes()
    if "resource/native_environment/" + name not in ACTIVE:
        return b""
    pak, off, size = ACTIVE["resource/native_environment/" + name][:3]
    with open(next((PROJECT / "rtpacks").glob("*/" + pak)), "rb") as f:
        f.seek(off)
        b = f.read(size)
    return zlib.decompress(b) if b[:1] == b"x" else b


def lift(raw, goal=None, rich=1.25):
    """the brighter picture, or None if it is bright enough"""
    im = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"), float) / 255
    lum = im @ np.array((.299, .587, .114))
    mean = lum.mean()
    if not goal and mean > .24:
        return None
    goal = goal or (.17 if mean < .065 else .27)                             # (the deepest cracks stay the darkest thing there)
    lo, hi = .2, 1.
    for _ in range(18):                                             # the power that brings the mean to the goal
        g = (lo + hi) / 2
        lo, hi = (lo, g) if (lum ** g).mean() < goal else (g, hi)
    out = im * ((lum + 1e-4) ** g / (lum + 1e-4))[..., None]
    grey = out.mean(-1, keepdims=True)
    return Image.fromarray((np.clip(grey + (out - grey) * rich, 0, 1) * 255).astype("uint8"))


def main():
    ip = ENV / "index.json"
    ix = json.loads(ip.read_text(encoding="utf8"))
    done = {}
    maps = 0
    for mid, row in ix.items():
        name = (row.get("terrain") or "").removesuffix("_lit") if isinstance(row, dict) else ""
        pm = read(name + ".pm").decode("utf8") if name else ""
        pictures = sorted(set(re.findall(r'texture0 = "([^"]+)"', pm)))
        if mid not in MAPS:
            pictures = [t for t in pictures if Path(t).stem in GROUNDS]
        maps += bool(pictures)
        for t in pictures:
            if t not in done:
                im = lift(read(t), GROUNDS.get(Path(t).stem), RICH.get(Path(t).stem, 1.25))
                done[t] = t if im is None else t.replace(".png", "_lit.png")
                if im is not None:
                    im.save(ENV / done[t], optimize=True)
            pm = pm.replace('texture0 = "%s"' % t, 'texture0 = "%s"' % done[t])
        if pictures:
            (ENV / (name + "_lit.pm")).write_text(pm, encoding="utf8", newline="")
            row["terrain"] = name + "_lit"
    ip.write_text(json.dumps(ix, ensure_ascii=False, indent=2), encoding="utf8", newline="")
    print("%d maps, %d textures lifted" % (maps, sum(a != b for a, b in done.items())))


if __name__ == "__main__":
    main()
