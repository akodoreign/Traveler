"""Where every weapon ends: the two far points of its long side, for clean hits (RokuganCleanHits.sk).

    venv/Scripts/python -X utf8 -E tools/weapon_tips.py

Writes resource/native_chara/ability/weapon-tips.json: weapon -> { bone, a, b } in the skeleton's rest pose,
and for every creature { front: how far its breast stands before its middle, ends: [bone, the point furthest out] } (claws, jaws).
Run it again after a weapon was added or changed.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import human_fit as hf  # noqa: E402

WANTED = re.compile(r"resource/(native_weapons/[^/]+|native_human/[^/]*(?:_weapon|_nodachi)|native_gear/weapon_[^/]+|native_chara/[^/]+_weapon)\.pm$")


def main():
    names = {n for n in hf.packs()[1] if WANTED.match(n)}
    for folder in ("native_weapons", "native_human", "native_gear", "native_chara"):
        names |= {f"resource/{folder}/{p.name}" for p in (hf.PROJECT / "resource" / folder).glob("*.pm")
                  if WANTED.match(f"resource/{folder}/{p.name}")}
    out = {}
    for name in sorted(names):
        path = name[len("resource/"):-3]
        try:
            model, _ = hf.mesh(path)
            points = np.array(model.stream[hf.POSITION], float)[:, :3]
            full = model.weights()
        except Exception as error:
            print("skipped", path, repr(error)[:100])
            continue
        if not full.size or not full.any():                 # an empty hand, or a thing that is not held
            print("no weapon:", path, model.bones[:3], len(points))
            continue
        at = model.bones.index("weapon") if "weapon" in model.bones and full[:, model.bones.index("weapon")].any() else int(full.sum(0).argmax())
        bone = model.bones[at]                               # (a sheath can have more points than its knife)
        held = points[full[:, at] > .5]
        middle = held.mean(0)
        axis = np.linalg.svd(held - middle, full_matrices=False)[2][0]
        along = (held - middle) @ axis
        ends = [held[along > along.max() - 1.5].mean(0), held[along < along.min() + 1.5].mean(0)]
        out[path.rsplit("/", 1)[1]] = {"bone": bone, "a": [round(float(v), 2) for v in ends[0]], "b": [round(float(v), 2) for v in ends[1]]}
    foes = set(hf.packs()[1]) | {f"resource/native_foe/{p.name}" for p in (hf.PROJECT / "resource/native_foe").glob("*.pm")}
    for name in sorted(n for n in foes if re.match(r"resource/native_foe/EP\d+_body\.pm$|resource/native_foe/EP\d+\.pm$", n)):
        path = name[len("resource/"):-3]
        model, _ = hf.mesh(path)
        points, full = np.array(model.stream[hf.POSITION], float)[:, :3], model.weights()
        if not full.size or not full.any() or "handN" in model.bones:            # (people: hands, feet and weapons)
            continue
        low, high = points[:, 1].min(), points[:, 1].max()
        size = high - low
        mid = points[(np.abs(points[:, 2]) < .16 * size) & (points[:, 1] > low + .15 * size) & (points[:, 1] < low + .85 * size)]
        if len(mid) < 30:
            mid = points
        ends = []
        for i, bone in enumerate(model.bones):
            held = points[full[:, i] > .5]
            if len(held) > 8:
                far = held[(held - held.mean(0) + points.mean(0) * 0)[:, 0].argmax()], held[np.linalg.norm(held - points.mean(0), axis=1).argmax()]
                ends += [[bone, [round(float(v), 2) for v in p]] for p in far]
        out[path.rsplit("/", 1)[1].replace("_body", "")] = {"front": round(float(np.percentile(mid[:, 0], 97)), 2), "ends": ends}
    target = hf.PROJECT / "resource/native_chara/ability/weapon-tips.json"
    target.write_text("{\n" + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in out.items()) + "\n}\n", encoding="utf8", newline="\n")
    print(len(out), "weapons and creatures,", sorted({v["bone"] for v in out.values() if "bone" in v}))


if __name__ == "__main__":
    main()
