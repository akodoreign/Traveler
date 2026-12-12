"""Swap a prop model for another across the live native-environment index, keeping every placement's transform.
python -E prop_swap.py OLD NEW   (receipt in receipts/swap-*.json lists every changed map and count)

2026-12-12: scorp2_m_togashi_garden_stone (flat white stones that read as sunken hulls, "a pixel mess") ->
castle_tamori_stones, the stone group Kyuden Hida's town uses (same 1.7-1.85 m footprint)."""
import json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
INDEX = HERE.parents[3] / "_tools/rpgcobo-tool/project/resource/native_environment/index.json"
old, new = sys.argv[1], sys.argv[2]
index = json.loads(INDEX.read_bytes())
changed = {}
for mid, row in index.items():
    if not isinstance(row, dict):
        continue
    n = 0
    for p in row.get("placements", []):
        if p[0] == old:
            p[0] = new
            n += 1
    if n:
        changed[mid] = n
tmp = INDEX.with_suffix(".json.rstmp")
tmp.write_bytes(json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
os.replace(tmp, INDEX)
(HERE / "receipts").mkdir(exist_ok=True)
(HERE / "receipts" / f"swap-{time.strftime('%Y%m%d-%H%M%S')}.json").write_text(
    json.dumps({"old": old, "new": new, "maps": changed}, indent=1), encoding="utf-8")
print(old, "->", new, changed)
