"""Apply / undo placement fixes from placement_audit.py, with an exact receipt.

python -E placement_fix.py PLAN.json [--dry]       apply a plan: [{"mid", "i", "before": row, "after": row|null, "why"}]
python -E placement_fix.py --undo RECEIPT.json     put every changed entry back exactly as it was

Each fix names a placement by its index AND its exact current row; the index is re-read just before the write and
every `before` must still be there unchanged (another agent may be editing other rows). Removals (after = null) are
applied from the highest index down. The index is written in its committed format (json.dumps(indent=2,
ensure_ascii=False), no trailing newline) after a byte-identical round-trip check of the current file.
Receipts: route-style/receipts/placement-fix-<stamp>.json (mid, index, before, after, why).
"""
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
INDEX = HERE.parents[3] / "_tools/rpgcobo-tool/project/resource/native_environment/index.json"


def load():
    raw = INDEX.read_text(encoding="utf-8")
    idx = json.loads(raw)
    if json.dumps(idx, indent=2, ensure_ascii=False) != raw:
        sys.exit("index.json does not round-trip byte-identically; refusing to write")
    return idx


def save(idx):
    INDEX.write_bytes(json.dumps(idx, indent=2, ensure_ascii=False).encode("utf-8"))


def apply(plan, dry=False):
    idx = load()
    by_map = {}
    for f in plan:
        by_map.setdefault(f["mid"], []).append(f)
    done = []
    for mid, fixes in by_map.items():
        rows = idx[mid]["placements"]
        for f in fixes:
            if rows[f["i"]] != f["before"]:
                sys.exit("%s placement %d changed since the audit: %s != %s" % (mid, f["i"], rows[f["i"]], f["before"]))
        if len({f["i"] for f in fixes}) != len(fixes):
            sys.exit("%s: two fixes for one placement" % mid)
        for f in sorted(fixes, key=lambda f: -f["i"]):
            if f["after"] is None:
                del rows[f["i"]]
            else:
                rows[f["i"]] = f["after"]
            done.append({"mid": mid, "i": f["i"], "before": f["before"], "after": f["after"], "why": f.get("why", "")})
    if dry:
        print("dry run:", len(done), "fixes on", len(by_map), "maps")
        return None
    rec = HERE / "receipts" / ("placement-fix-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    rec.parent.mkdir(parents=True, exist_ok=True)
    rec.write_text(json.dumps({"index": str(INDEX), "fixes": done}, indent=1, ensure_ascii=False), encoding="utf-8")
    save(idx)
    print("applied", len(done), "fixes on", len(by_map), "maps; receipt", rec)
    return rec


def undo(receipt):
    idx = load()
    fixes = json.loads(Path(receipt).read_text(encoding="utf-8"))["fixes"]
    by_map = {}
    for f in fixes:
        by_map.setdefault(f["mid"], []).append(f)
    for mid, fs in by_map.items():
        rows = idx[mid]["placements"]
        for f in fs:                                   # edits first, against the post-fix (shifted) list
            if f["after"] is not None:
                j = rows.index(f["after"])
                rows[j] = f["before"]
        for f in sorted((f for f in fs if f["after"] is None), key=lambda f: f["i"]):
            rows.insert(f["i"], f["before"])           # removals back in ascending original order
    save(idx)
    print("undone", len(fixes), "fixes")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--undo":
        undo(a[1])
    else:
        apply(json.loads(Path(a[0]).read_text(encoding="utf-8")), dry="--dry" in a)
