"""Check every walkable block centre, bridge encounter and tide pool on the rendered meshes."""
import sys
from pathlib import Path

import numpy as np
from borders import world
import human_fit as hf
from terrain_sample import heights


def test_crossing(folder=None):
    for mid in ("M212", "M236"):
        b = world.blocks(mid)
        W, D = b["W"], b["D"]
        def load(suffix):
            name = mid.lower() + "_landbridge" + suffix + ".mdl"
            return hf.Mesh((folder / name).read_bytes() if folder else hf.read(world.KIT+name))
        land = load("")
        water = load("_water")
        for mesh in (land, water):
            assert np.isfinite(mesh.points).all()
            assert all(len(f) and f.max() < len(mesh.points) for f in mesh.faces)
        sand = heights(land, [0, 1], W, D)
        sea = heights(water, [0], W, D)
        solid = b["reach"]
        delta = sand - b["top"] * .5
        bad = solid & ((sand <= sea) | (abs(delta) > .075))
        print(mid, "walkable", solid.sum(), "water or height errors", bad.sum(),
              "height delta", np.round([delta[solid].min(), delta[solid].max()], 4),
              "holes", (~np.isfinite(np.maximum(sand, sea))).sum())
        assert not bad.any(), np.argwhere(bad)[:10]
        assert np.isfinite(np.maximum(sand, sea)).all()
        if mid == "M212":
            assert np.isfinite(sea[27, 98:100]).all()
            assert np.isfinite(sand[20, 1:171]).all()
            assert np.isfinite(sand[22, 86]) and np.isfinite(sand[25, 98])
        else:
            assert np.isfinite(sea[:, 41:129]).all()
            assert np.isfinite(sand[20, [32, 139]]).all()


if __name__ == "__main__":
    test_crossing(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
