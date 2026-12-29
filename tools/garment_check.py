"""How well garments follow the body: every outfit posed through the real motions.
    python -X utf8 -E tools/garment_check.py [PATTERN ...]     torn = edges stretched to more than twice their length, worst pose per outfit
"""
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

BANKS = ("native_chara/motion_fist", "native_chara/motion_blade", "native_chara/motion_pole", "native_chara/motion_short")


def poses(step=16):
    """[(bank, frame)] : the different poses of the banks (near-equal ones only once)."""
    out, seen = [], []
    for bank in BANKS:
        parts = hf.motion(bank)
        last = max(len(p["keys"]) + p["start"] for p in parts)
        for f in range(0, last, step):
            world = hf.frame(bank, f)
            sign = np.concatenate([world[n][:3, :3].ravel() for n in world if not n.startswith("skirt")])
            if all(np.abs(sign - s).max() > .35 for s in seen if len(s) == len(sign)):
                seen.append(sign)
                out.append((bank, f))
    return out


def welded(points):
    _, first = np.unique(np.round(points, 3), axis=0, return_inverse=True)
    return first.ravel()


def edges(model, weld):
    tri = weld[np.concatenate([f for f in model.faces])]
    e = np.sort(np.concatenate((tri[:, :2], tri[:, 1:], tri[:, ::2])), axis=1)
    e = np.unique(e, axis=0)
    return e[e[:, 0] != e[:, 1]]


def main():
    index = json.loads((hf.PROJECT / "resource/native_tailoring/index.json").read_text(encoding="utf8"))
    names = sorted({r["mesh"] for g in ("items", "defaults", "costumes", "wearerBodyFits") for r in index[g].values()})
    names = [index["repaired"].get(n, n) for n in names]
    names = [n for n in names if not sys.argv[1:] or any(p in n for p in sys.argv[1:])]
    todo = poses()
    print(len(todo), "poses,", len(names), "outfits")
    for name in names:
        try:
            model, _ = hf.mesh("native_tailoring/" + name)
        except Exception as ex:
            print(name, "?", ex)
            continue
        points, weights = model.points, model.weights()
        if weights.sum() == 0:
            continue
        weld = welded(points)
        e = edges(model, weld)
        rep = np.zeros(weld.max() + 1, int)
        rep[weld] = np.arange(len(weld))
        rest = np.linalg.norm(points[rep[e[:, 0]]] - points[rep[e[:, 1]]], axis=1)
        worst, count = np.zeros(len(e)), []
        for bank, f in todo:
            p = hf.skin(points, weights, model.bones, hf.frame(bank, f))[rep]
            grow = np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1) - rest
            grow = np.where(grow > .8, grow / np.maximum(rest, .5) + 1, 1)
            count.append((grow > 2).sum())
            worst = np.maximum(worst, grow)
        bad = int(np.argmax(count))
        print(f"{name:36s} {len(points):7d} points {len(e):7d} edges  torn ever {int((worst > 2).sum()):6d}  in the worst pose {count[bad]:6d} ({todo[bad][0][-6:]} {todo[bad][1]})")


if __name__ == "__main__":
    main()
