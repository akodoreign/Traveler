"""Rebuild and install the interiors flagged by wall_floor_audit.py with their own builders (2026-12-12).

python -E wall_floor_fix.py rs1 M531 M705 ...   [--install]   route_ground.build_ground (seated floors)
python -E wall_floor_fix.py castle M501 ...     [--install]   build_clan_castles.map_row (interior floors)
python -E wall_floor_fix.py smith               [--install]   build_shinomen_gate.forge_shell (M991)

Only the terrain model (.mdl/.pm, plus any texture it names that is not live yet) is replaced; terrain names do not
change, so index.json is not written. Without --install the candidates are written to stage/wallfloor/ for
wall_floor_audit.py --staged. Every install writes receipts/wallfloor-<stamp>.json with the sha256 of the files it
replaced, and copies the replaced files (loose, or extracted from the active pack) to receipts/wallfloor-before/.
Undo: copy the files in wallfloor-before/ back to resource/native_environment/ (delete the loose copy where the
receipt says the previous version came from the pack).
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
ART = HERE.parent
REPO = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ART), str(ART / "scorpion-rework"), str(REPO / "tools")]
import env_io  # noqa: E402

LIVE = REPO / "_tools/rpgcobo-tool/project/resource/native_environment"
OUT = HERE / "stage/wallfloor"
RECEIPTS = HERE / "receipts"


def previous(rel):
    """(bytes, 'loose'|'pack') of the installed file, or (None, None)."""
    p = LIVE / rel
    if p.is_file():
        return p.read_bytes(), "loose"
    try:
        return env_io.read(env_io.ENV + rel, stage_first=False), "pack"
    except FileNotFoundError:
        return None, None


def export_coast_to(dirpath, name, geom, maps):
    """export_coast.export into dirpath (its texture check is against the live textures, not its own stage)."""
    import export_coast
    tex = dirpath / "tex"
    tex.mkdir(parents=True, exist_ok=True)
    for t, _r in maps.values():
        if not (tex / t).exists():
            (tex / t).write_bytes(b"")                  # placeholder: only the name is written into the .pm
    old = export_coast.STAGE
    export_coast.STAGE = dirpath
    try:
        export_coast.export(name, geom, maps)
    finally:
        export_coast.STAGE = old


def live_maps(name):
    import re
    text = env_io.read(env_io.ENV + name + ".pm", stage_first=False).decode("utf-8")
    out = {}
    for blk in re.findall(r"\{(.*?)\n  \}", text, re.S):
        n = re.search(r'name = "([^"]+)"', blk).group(1)
        out[n] = (re.search(r'texture0 = "tex/([^"]+)"', blk).group(1), float(re.search(r"rough = ([\d.]+)", blk).group(1)))
    return out


def castle(mids):
    import build_clan_castles as bcc
    import gen_maps as gm
    gm._CLAN_CASTLE_ART = {}
    live = json.loads((REPO / "_tools/rpgcobo-tool/project/data/map.json").read_bytes())
    files = []
    for mid in mids:
        c = next(c for c in gm.CLAN_CASTLES if mid in c["ids"][1:])
        layout = list(c["ids"][1:]).index(mid)
        world, events = gm.make(mid)
        row, geom, *_ = bcc.map_row(gm, world, events, bcc.THEMES[c["name"]], layout, live[mid])
        export_coast_to(OUT, row["terrain"], geom, live_maps(row["terrain"]))
        files += [row["terrain"] + ".mdl", row["terrain"] + ".pm"]
    return files


def smith():
    import build_shinomen_gate as bsg
    import export_coast
    captured = {}
    real = bsg.export
    bsg.export = lambda name, geom, maps, **kw: captured.update({name: geom})
    try:
        bsg.forge_shell()
    finally:
        bsg.export = real
    export_coast_to(OUT, "shinomen_smith_room", captured["shinomen_smith_room"], live_maps("shinomen_smith_room"))
    return ["shinomen_smith_room.mdl", "shinomen_smith_room.pm"]


def rs1(mids):
    import route_ground as rg
    files = []
    for mid in mids:
        terrain, row, region, name, maps, dressing, strays = rg.build_ground(mid)
        added = HERE / "rows" / f"{mid}.added.json"
        assert json.loads(added.read_text()) == dressing if added.exists() else not dressing, (mid, "dressing changed")
        assert not strays, (mid, "strays")
        assert row.get("terrain") == terrain, (mid, row.get("terrain"))
        for ext in (".mdl", ".pm"):
            OUT.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(rg.STAGE / (terrain + ext), OUT / (terrain + ext))
            files.append(terrain + ext)
        for tex, _r, nmap in maps.values():
            for t in (tex, nmap):
                if t and not (LIVE / "tex" / t).exists():
                    src = rg.STAGE / "tex" / t
                    (OUT / "tex").mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src if src.exists() else rg.kit.STAGE / "tex" / t, OUT / "tex" / t)
                    files.append("tex/" + t)
    return files


def install(files, kind, mids):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    back = RECEIPTS / "wallfloor-before"
    back.mkdir(parents=True, exist_ok=True)
    rec = {"kind": kind, "maps": mids, "files": {}}
    for rel in sorted(set(files)):
        src = OUT / rel
        if rel.startswith("tex/") and src.stat().st_size == 0:
            continue                                         # placeholder for a texture that is already live
        old, where = previous(rel)
        if old is not None:
            (back / rel).parent.mkdir(parents=True, exist_ok=True)
            (back / rel).write_bytes(old)
        new = src.read_bytes()
        (LIVE / rel).parent.mkdir(parents=True, exist_ok=True)
        (LIVE / rel).write_bytes(new)
        rec["files"][rel] = {"before": where, "sha256_before": old and sha256(old).hexdigest(),
                             "sha256_after": sha256(new).hexdigest(), "unchanged": old == new}
    (RECEIPTS / f"wallfloor-{stamp}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"installed {len(rec['files'])} files -> receipts/wallfloor-{stamp}.json")


def main():
    args = sys.argv[1:]
    kind = args[0]
    mids = [a for a in args[1:] if a.startswith("M")]
    files = {"rs1": rs1, "castle": castle}.get(kind, lambda m: smith())(mids)
    for rel in files:
        if rel.endswith(".mdl"):
            old, where = previous(rel)
            print(rel, "identical to live" if old == (OUT / rel).read_bytes() else f"changed (live from {where})")
    if "--install" in args:
        install(files, kind, mids or ["M991"])


if __name__ == "__main__":
    main()
