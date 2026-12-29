"""The stone lantern of 138 maps wore the snake den's blue stone: weathered granite with a little moss, under names of its own
(a packed file wins over a loose one of the same name), and the maps point to them. The den itself keeps the blue ones.
python tools/build_stone_lantern.py   (again after a build that puts the old names back)"""
import io
import json
import os
import sys
import zlib

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "squeak", "_art", "sources", "environment3d", "scorpion-rework"))
sys.path.insert(0, SRC)
import env_io  # noqa: E402  (reads the packed files)

ENV = "resource/native_environment/"
OUT = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", ENV)


NAMES = {"scorp2_v_snake_den_stone_lantern": "stone_lantern_granite", "snake_den_stone_lantern": "stone_lantern_granite_old"}


def packed(rel):                                                            # (the packed bytes, whatever lies loose)
    a, gen = env_io._active()
    e = a["entries"][rel]
    with (gen / e[0]).open("rb") as f:
        f.seek(e[1])
        return zlib.decompress(f.read(e[2]))


def granite(name, mean, spread, seed):
    a = np.asarray(Image.open(io.BytesIO(packed(ENV + "tex/%s.png" % name))).convert("RGB").resize((512, 512), Image.LANCZOS)).astype(float)
    v = a.max(2)
    v = np.clip((v - v.mean()) / (v.std() + 1e-6), -2.2, 2.2)
    rng = np.random.default_rng(seed)
    fine = rng.normal(0, 1, (512, 512))                                      # (speckle)
    big = np.asarray(Image.fromarray((rng.random((8, 8)) * 255).astype("uint8")).resize((512, 512), Image.BICUBIC)).astype(float) / 255
    out = np.array(mean)[None, None] + (v * spread + fine * 5.0)[..., None]
    moss = np.clip((big - 0.62) * 3.0, 0, 1)[..., None] * 0.45
    out = out * (1 - moss) + np.array((112, 124, 82)) * moss
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def main():
    os.makedirs(os.path.join(OUT, "tex"), exist_ok=True)
    granite("scorp2_v_snake_den_veined_stone", (158, 154, 145), 15, 3).save(os.path.join(OUT, "tex", "stone_lantern_granite.png"), optimize=True)
    granite("scorp2_v_snake_den_onyx", (122, 119, 112), 12, 4).save(os.path.join(OUT, "tex", "stone_lantern_dark.png"), optimize=True)
    for k, st in (("scorp2_v_snake_den_stone_lantern", "scorp2_v_snake_den"), ("snake_den_stone_lantern", "snake_den")):   # (the old and the new one)
        pm = packed(ENV + k + ".pm").decode("utf-8")
        for was, now in (("veined_stone", "granite"), ("onyx", "dark")):
            assert "tex/%s_%s.png" % (st, was) in pm, "the lantern's material changed"
            pm = pm.replace("tex/%s_%s.png" % (st, was), "tex/stone_lantern_%s.png" % now)
        open(os.path.join(OUT, NAMES[k] + ".pm"), "w", encoding="utf-8", newline="\n").write(pm)
    f = os.path.join(OUT, "index.json")
    raw = open(f, encoding="utf-8", newline="").read()
    idx, n, den = json.loads(raw), 0, []
    for m, v in idx.items():
        if any("snake_den" in r[0] and r[0] not in NAMES for r in v.get("placements", []) if r):
            den.append(m)
            continue
        for rows in v.values():
            for r in rows if isinstance(rows, list) else []:
                if isinstance(r, list) and r and r[0] in NAMES:
                    r[0] = NAMES[r[0]]
                    n += 1
    out = json.dumps(idx, indent=2, ensure_ascii=False)
    assert len(json.dumps(json.loads(raw), indent=2, ensure_ascii=False)) == len(raw), "index.json is written another way"
    open(f, "w", encoding="utf-8", newline="").write(out)
    print(n, "lanterns; left blue in", den)


main()
