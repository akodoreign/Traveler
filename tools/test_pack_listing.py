"""The game's own listing of every folder under /resource, against the files on disk and the pack index: each entry once,
packed art before a loose copy, nothing missing and nothing extra (project/rt_pack.sk, FileResource.loadList).
    python -E tools/test_pack_listing.py          needs a free engine window"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import playbot  # noqa: E402

PROJECT = Path(playbot.TOOL) / "project"
DUMP = Path(playbot.TOOL) / "tmp" / "pack_listing.json"


def packed_tree():
    """folder -> {name: "leaf" or "dir"} for everything in the active pack index"""
    index = json.loads((PROJECT / "rtpacks" / "active.json").read_bytes())
    tree = {}
    for path in index["entries"]:
        parts = path.split("/")
        for i in range(1, len(parts)):
            tree.setdefault("/" + "/".join(parts[:i]), {})[parts[i]] = "leaf" if i == len(parts) - 1 else "dir"
    return tree


def main():
    DUMP.unlink(missing_ok=True)
    playbot.launch("pack_listing", "M101", 86, 48, ["wait 500", "evalf ../../tools/test_pack_listing.sk"], secs=120.0, quiet=True)
    if not DUMP.exists():
        sys.exit("FAIL: the game wrote no listing (see _art/preview/bot/pack_listing/log.txt)")
    lines, packs = json.loads(DUMP.read_text(encoding="utf8")), packed_tree()
    listed, folder = {}, None
    for ln in lines:
        if ln.startswith("D "):
            folder = listed.setdefault(ln[2:], [])
        else:
            folder.append(ln[2:].rsplit("|", 3))
    bad = []
    loose_work = (Path(playbot.TOOL) / "rtpack-dev-loose").exists()       # (a developer's own loose files win then)
    for path, entries in listed.items():
        names = [e[0] for e in entries]
        disk = PROJECT / path.strip("/")
        on_disk = {p.name[:-6] if p.name.endswith(".alias") else p.name for p in disk.iterdir()} if disk.is_dir() else set()
        packed = packs.get(path, {})
        if len(names) != len(set(names)):
            bad.append(f"{path}: an entry is listed twice")
        if set(names) != on_disk | set(packed):
            bad.append(f"{path}: differs by {sorted(set(names) ^ (on_disk | set(packed)))[:5]}")
        for name, kind, shape, parent in entries:
            if parent != "ok":
                bad.append(f"{path}/{name}: wrong parent folder")
            if packed.get(name) == "leaf" and kind != "packed" and not loose_work:
                bad.append(f"{path}/{name}: a loose copy hides the packed one")
            if name in packed and shape != packed[name]:
                bad.append(f"{path}/{name}: listed as a {shape}")
    missing = [p for p in packs if p.startswith("/resource") and p not in listed]
    bad += [f"{p}: folder never listed" for p in missing]
    print(*bad[:20], sep="\n")
    print(f"{len(listed)} folders, {sum(map(len, listed.values()))} entries: {'FAIL' if bad else 'OK'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
