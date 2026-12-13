"""Copy the RPG-Cobo game database from a `main` checkout into the Unreal project.

The data stays owned by `main`; this copy is git-ignored and refreshed whenever main's data changes.
Copies project/data/*.json and project/data/trans/* to RokuganTraveler/Content/GameData/, removes files there that
main no longer has, and writes GameData/_sync.json recording main's commit, each file's sha1, and per-file statistics
from Python's json parser (record count, value count by kind, map.json's event count) that the C++ tests check against.

Usage: python -E tools/sync_gamedata.py <path-to-main-checkout>
"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEST = HERE.parent / "RokuganTraveler" / "Content" / "GameData"


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def kind_counts(value, counts):
    """Count every value in a JSON document by kind, the way FTravelerValue classifies them.
    The C++ tests parse the same files and must reach the same counts (an independent check of the parser)."""
    if isinstance(value, bool):          # bool before int: bool is a subclass of int in Python
        counts["bool"] += 1
    elif isinstance(value, int):
        counts["int"] += 1
    elif isinstance(value, float):
        counts["float"] += 1
    elif isinstance(value, str):
        counts["string"] += 1
    elif value is None:
        counts["null"] += 1
    elif isinstance(value, list):
        counts["array"] += 1
        for v in value:
            kind_counts(v, counts)
    elif isinstance(value, dict):
        counts["table"] += 1
        for v in value.values():
            kind_counts(v, counts)
    return counts


def file_stats(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    counts = kind_counts(data, {k: 0 for k in ("null", "bool", "int", "float", "string", "array", "table")})
    if isinstance(data, dict):
        records = sum(1 for k in data if not k.startswith("_"))
    else:
        records = len(data)
    stats = {"records": records, "kinds": counts}
    if path.name == "map.json":
        stats["events"] = sum(len(m.get("event", {})) for k, m in data.items() if not k.startswith("_"))
    return stats


def main():
    repo = Path(sys.argv[1]).resolve()
    src = repo / "_tools" / "rpgcobo-tool" / "project" / "data"
    if not (src / "map.json").is_file():
        sys.exit("not a Traveler main checkout: %s" % repo)
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--", str(src)], capture_output=True,
                           text=True, check=True).stdout.strip()

    wanted = {}
    for p in sorted(src.glob("*.json")):
        wanted[p.name] = p
    trans = src / "trans"
    if trans.is_dir():
        for p in sorted(trans.rglob("*")):
            if p.is_file():
                wanted[(Path("trans") / p.relative_to(trans)).as_posix()] = p

    DEST.mkdir(parents=True, exist_ok=True)
    files = {}
    for rel, p in wanted.items():
        d = DEST / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, d)
        files[rel] = sha1(d)
    removed = []
    for d in sorted(DEST.rglob("*")):
        rel = d.relative_to(DEST).as_posix()
        if d.is_file() and rel != "_sync.json" and rel not in wanted:
            d.unlink()
            removed.append(rel)

    stats = {rel: file_stats(DEST / rel) for rel in sorted(files) if "/" not in rel}
    stamp = {"main_commit": commit, "data_dirty": bool(dirty), "files": files, "stats": stats}
    (DEST / "_sync.json").write_text(json.dumps(stamp, indent=1), encoding="utf-8")
    print("synced %d files from %s%s" % (len(files), commit[:9], " (with uncommitted data changes)" if dirty else ""))
    if removed:
        print("removed:", ", ".join(removed))


if __name__ == "__main__":
    main()
