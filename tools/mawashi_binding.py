"""Mawashi are fitted to the pelvis. The robe simulation assumes an upright
wearer and can pull a wrestler's belt off the body during a pin or suplex.
Apply to existing fitted meshes with python tools/mawashi_binding.py.
"""
from pathlib import Path

import numpy as np

import human_fit as hf


def bind(points, bones, weights):
    """Return the affected rows. Keep the fitted cloth and leg weights intact."""
    skirt = [i for i, name in enumerate(bones) if name.startswith("skirt")]
    loose = weights[:, skirt].sum(axis=1)
    rows = np.flatnonzero(loose > 0)
    if not len(rows):
        return rows
    weights[:, skirt] = 0
    # Anchor the knot and waistband. Below the belt let each side track the
    # corresponding thigh, easing to a shared influence near the centre.
    _, height, side = points.T
    bend = np.clip((52 - height) / 13, 0, 1)
    bend = .38 * bend * np.clip(abs(side) / 2.5, 0, 1)
    near = .5 + .3 * np.clip(side / 1.25, -1, 1)
    weights[:, bones.index("pelvis")] += loose * (1 - bend)
    weights[:, bones.index("thighN")] += loose * bend * near
    weights[:, bones.index("thighF")] += loose * bend * (1 - near)
    return rows


def refit(path):
    mesh = hf.Mesh(path.read_bytes())
    weights = mesh.weights()
    rows = bind(mesh.stream[hf.POSITION], mesh.bones, weights)
    if not len(rows):
        return 0
    mesh.set_weights(weights, rows)
    assert np.all(mesh.stream[hf.WEIGHT].sum(axis=1) == 255)
    assert not any(mesh.weights()[:, i].any() for i, n in enumerate(mesh.bones) if n.startswith("skirt"))
    path.write_bytes(mesh.data)
    return len(rows)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_tailoring"
    for name in ("plain", "cords", "cords_m", "grand"):
        print(name, refit(root / ("mawashi_" + name + ".mdl")), "bindings corrected")
