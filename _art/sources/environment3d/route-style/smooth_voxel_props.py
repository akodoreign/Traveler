"""Every voxel (pixel-textured) prop still placed anywhere in the game -> its smooth 3D version (user 2026-12-12, a
screenshot of the Kaiu smithy M991: "found some more crap pixel designs instead of 3d objects").

The scorpion-rework converter already knows how: voxel_to_parts.is_voxel (an axis-aligned block mesh) and smooth_prop
(the prop's own Comfy source exported at the voxel model's size, seated on the same base centre), with SUBSTITUTE for
props whose own source is poor.  Until now that only ran on the maps the converter rebuilt; this applies it to every
placement of every row.  Props in SMOOTH_REJECT (reviewed: the smooth source reads worse) and props with no Comfy source
stay as they are and are listed.

C:/AI/comfy-3d/venv/Scripts/python.exe -E smooth_voxel_props.py [--dry-run]
Receipt: receipts/smooth-voxel-props.json (every changed placement before -> after).
"""
import json
import os
import sys
import time

import numpy as np

import route_ground as rg

v2p, kit = rg.v2p, rg.kit
INDEX = rg.LIVE_ENV / "index.json"


def main():
    dry = "--dry-run" in sys.argv
    index = json.loads(INDEX.read_bytes())
    names = sorted({p[0] for r in index.values() if isinstance(r, dict) for p in r.get("placements", [])})
    plan, kept = {}, []
    for n in names:
        if n.startswith("scorp2_") or n.startswith("rs1_") or "_rs1_" in n:
            continue
        if any(k in n for k in ("_story_palette", "_daylight", "_palette")):
            continue                                  # colour-pass aliases keep their scene colours
        sub = v2p.SUBSTITUTE.get(n)
        if sub:
            plan[n] = (sub, (0., 0., 0.))
            continue
        if n in v2p.SMOOTH_REJECT or not v2p.is_voxel(n):
            continue
        s = None if dry else v2p.smooth_prop(n)
        if dry:
            s = ("(smooth %s)" % n, (0., 0., 0.)) if v2p._glb_for(n) else None
        if s:
            plan[n] = s
        else:
            kept.append(n)
    print(f"{len(plan)} voxel props have a smooth version; {len(kept)} have none: {kept[:20]}")
    if dry:
        uses = {n: sum(1 for r in index.values() if isinstance(r, dict) for p in r.get("placements", [])
                       if p[0] == n) for n in plan}
        print(sorted(uses.items(), key=lambda kv: -kv[1])[:30])
        return
    models = sorted({new for new, _ in plan.values() if new.startswith("scorp2_")})
    if models:
        kit.install({}, models)                                  # loose copies of the new smooth models
    for _ in range(20):                                          # re-read right before writing (shared index)
        try:
            index = json.loads(INDEX.read_bytes())
            changed = {}
            for mid, row in index.items():
                if not isinstance(row, dict):
                    continue
                out = []
                for p in row.get("placements", []):
                    if p[0] in plan:
                        new, (ox, oy, oz) = plan[p[0]]
                        size, yaw = p[4], (p[5] if len(p) > 5 else 0.)
                        c, s_ = np.cos(yaw), np.sin(yaw)
                        dx, dz = (ox * c + oz * s_) * size, (-ox * s_ + oz * c) * size
                        q = [new, round(p[1] + dx, 3), round(p[2] + oy * size, 3), round(p[3] + dz, 3), *p[4:]]
                        changed.setdefault(mid, []).append([p, q])
                        out.append(q)
                    else:
                        out.append(p)
                row["placements"] = out
            tmp = INDEX.with_suffix(".json.rstmp")
            tmp.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
            os.replace(tmp, INDEX)
            break
        except (OSError, PermissionError):
            time.sleep(.5)
    (rg.HERE / "receipts").mkdir(exist_ok=True)
    (rg.HERE / "receipts" / "smooth-voxel-props.json").write_text(
        json.dumps({"plan": {k: v[0] for k, v in plan.items()}, "kept_voxel": kept, "changed": changed}, indent=1),
        encoding="utf-8")
    print(f"replaced {sum(len(v) for v in changed.values())} placements on {len(changed)} maps")


if __name__ == "__main__":
    main()
