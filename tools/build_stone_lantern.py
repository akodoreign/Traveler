"""The stone lantern of 138 maps wore the snake den's blue stone: weathered granite with a little moss for it alone
(loose .pm + two textures over the packed ones; the den keeps its own). Run once: python tools/build_stone_lantern.py"""
import io
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "squeak", "_art", "sources", "environment3d", "scorpion-rework"))
sys.path.insert(0, SRC)
import env_io  # noqa: E402  (reads the packed files)

ENV = "resource/native_environment/"
OUT = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", ENV)


def granite(name, mean, spread, seed):
    a = np.asarray(Image.open(io.BytesIO(env_io.read(ENV + "tex/%s.png" % name))).convert("RGB").resize((512, 512), Image.LANCZOS)).astype(float)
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
        pm = env_io.read(ENV + k + ".pm", False).decode("utf-8")
        for was, now in (("veined_stone", "granite"), ("onyx", "dark")):
            assert "tex/%s_%s.png" % (st, was) in pm, "the lantern's material changed"
            pm = pm.replace("tex/%s_%s.png" % (st, was), "tex/stone_lantern_%s.png" % now)
        open(os.path.join(OUT, k + ".pm"), "w", encoding="utf-8", newline="\n").write(pm)


main()
