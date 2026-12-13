"""Castle gates at street level for the homogenized Crane towns (user 2026-12-12: "no walkway to castle door here and
blocked by house").  M228 Kyuden Doji and M210 Garden Under Shadow City drew their castle gate on the 6 m wall top
with no way up (M210's portal was up there too, reachable only through the guard).  tools/gen_maps.py now cuts both
gates into the wall face at street level (M210's moved east, clear of the Daidoji armoury).

This recompiles only those .bw worlds (gm.make -> clear_doorways -> the engine's RTMAPGEN job, launched through
engine_lock so no other engine is touched) and patches, in place, only the map.json event `pos` fields that changed.
Before-images: receipts/homogenize-gates/.

C:/AI/comfy-3d/venv/Scripts/python.exe -E homogenize_gates.py [--check]
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "tools"))
import gen_maps as gm      # noqa: E402
import engine_lock         # noqa: E402

MAPS = tuple(a for a in sys.argv[1:] if a.startswith("M")) or ("M228", "M210")   # M216: its rolling ridge
PROJ = Path(gm.PROJ)


def main():
    check = "--check" in sys.argv
    built = {mid: gm.make(mid) for mid in MAPS}
    specs = [w for w, _ in built.values()]
    gm.clear_doorways(specs, {mid: ev for mid, (_, ev) in built.items()})
    mpath = PROJ / "data/map.json"
    catalog = json.loads(mpath.read_bytes())
    patch = {}
    for mid, (_, ev) in built.items():
        live = catalog[mid]["event"]
        assert set(live) == set(ev.ev), (mid, set(live) ^ set(ev.ev))
        for k, e in ev.ev.items():
            if "pos" in e and list(live[k].get("pos") or []) != list(e["pos"]):
                patch.setdefault(mid, {})[k] = (live[k].get("pos"), list(e["pos"]))
    print("event pos changes:", json.dumps(patch))
    if check:
        return
    engine = Path(gm.BUILD_TOOL)
    jobs = []
    for mid, (w, _) in built.items():
        row = w.write()
        row["out"] = f"tmp/rt_mapgen/{mid}_homogenize_gate.bw"
        jobs.append(row)
    job = engine / "tmp/rt_mapgen/job.json"
    log = HERE / "receipts/homogenize-gates/build.log"
    engine_lock.wait_free()
    with job.open("x", encoding="utf-8") as f:
        json.dump({"maps": jobs}, f)
    try:
        proc = engine_lock.launch([str(engine / "rpgcobo.exe"), "-testplay", "-map", MAPS[0], "[1,3,1,0]"],
                                  cwd=str(engine), log=str(log))
        t0 = time.time()
        while time.time() - t0 < 120 and proc.poll() is None:
            if "RTMAPGEN done" in log.read_text(errors="replace"):
                break
            time.sleep(.3)
        engine_lock.stop(proc)
    finally:
        job.unlink(missing_ok=True)
    text = log.read_text(errors="replace")
    assert "RTMAPGEN done" in text and "RTMAPGEN error" not in text, text[-2000:]
    for row in jobs:
        assert f"RTMAPGEN built {row['id']}" in text, row["id"]
        shutil.copyfile(engine / row["out"], PROJ / "data/mapdata" / f"{row['id']}.bw")
    # map.json: only the changed pos fields, in place (re-read right before writing)
    catalog = json.loads(mpath.read_bytes())
    for mid, evs in patch.items():
        for k, (_old, new) in evs.items():
            catalog[mid]["event"][k]["pos"] = new
    raw = mpath.read_bytes()
    trailing = raw.endswith(b"\n")
    indent = 1 if raw[:4] == b'{\n "' else (2 if raw[:5] == b'{\n  "' else None)
    same = lambda c: (json.dumps(c, ensure_ascii=False, indent=indent) + ("\n" if trailing else "")).encode("utf-8")
    assert same(json.loads(raw)) == raw, "map.json layout does not round-trip; patch by hand"
    out = json.dumps(catalog, ensure_ascii=False, indent=indent) + ("\n" if trailing else "")
    tmp = mpath.with_suffix(".json.hgtmp")
    tmp.write_text(out, encoding="utf-8", newline="\n")
    os.replace(tmp, mpath)
    (HERE / "receipts/homogenize-gates/pos-patch.json").write_text(json.dumps(patch, indent=1), encoding="utf-8")
    print("built", [r["id"] for r in jobs], "patched", {m: list(v) for m, v in patch.items()})


if __name__ == "__main__":
    main()
