"""Bake the Doji coast, Dragon celadon and Frostsplit Shrine from source terrain.

Usage: python tools/coastal_finish.py CLEAN_INPUT_DIR OUTPUT_DIR
On the first bake, run against the v191-v193 assets to cache the five base
models. Keep those cached inputs for later runs.
"""
from pathlib import Path
import subprocess
import sys

from borders import world
import human_fit as hf

HERE = Path(__file__).resolve().parent
ENV = "resource/native_environment/"
MODELS = ("m474_doji_tide.mdl", "m794_isawa_ridge_voxels.mdl",
          "scorp2_b_dragon_overland_snow_cedar_house.mdl",
          "scorp2_b_dragon_overland_white_plaster_storehouse.mdl", "bdr_M474.mdl")
TILES = ("tex/m474_coastal_floor_atlas_coastal_daylight.png",
         "tex/doji_coastal_sandstone_coastal_daylight.png")


def main(source, out):
    source.mkdir(parents=True, exist_ok=True)
    for name in MODELS:
        if not (source/name).exists():
            (source/name).write_bytes(hf.read(ENV+name))
    assert len(hf.Mesh((source/MODELS[0]).read_bytes()).points) == 43507, "Expected unbaked Doji terrain"
    assert len(hf.Mesh((source/MODELS[1]).read_bytes()).points) == 38194, "Expected unbaked shrine"
    b = world.blocks("M474")
    assert b["id"].shape == (56,182)
    (source/"M474.field").write_bytes(b["id"].astype("<u2").tobytes())
    subprocess.run([HERE/"cpp/bin/coastal_finish.exe", source, out], check=True)
    for name in MODELS + TILES:
        assert (out/name).stat().st_size > 512, name


if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
