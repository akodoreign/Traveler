"""Repack approved loose assets into a new pack generation, retire superseded ones, and clean up afterwards.

Made 2026-12-12 when the release job moved to Claude (the user: "build a repack tool to make your job easier").
It wraps tools/rt_packs.py (sparse overlay builds) and prepares tools/release_here.py's pack-only release.

    python -E tools/route_repack.py plan              # what would go in / come out, push estimate (writes nothing)
    python -E tools/route_repack.py build             # build the overlay generation in .route-repack/out/
    python -E tools/route_repack.py append FOLDER    # a folder of reviewed assets as new shards behind the old ones
    python -E tools/route_repack.py untrack           # untrack committed loose copies now packed (pack-only rule)
    python -E tools/route_repack.py prune-generations # after the release: git rm every generation but the active one
    python -E tools/route_repack.py clean-loose       # after the release: delete loose files byte-identical to the pack

Approved assets (never other workers' unreviewed loose files):
  * every loose file reachable from the release data - the native environment index (terrain, water, placements,
    gate leaves, door stoops, water frame sequences) followed through .pm -> modeldata and textures - and
  * every loose native asset tracked by Git (committed = reviewed),
  that is new to the active generation or differs from its packed bytes.
Retired assets: packed native_environment entries from the voxel-to-parts converter's families (scorp2_*,
mNNN_scorp2_*, *_unicorn_route_v1_ground*) that nothing references - not the index, not a .pm, and no script under
the project (*.sk) names them.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PROJECT = REPO / "_tools/rpgcobo-tool/project"
PACKS = PROJECT / "rtpacks"
WORK = REPO / ".route-repack"                    # outside the project, as rt_packs requires; git-ignored
sys.path.insert(0, str(HERE))
import rt_packs  # noqa: E402

ENV = "resource/native_environment/"
# Retired when nothing references them: the converter's families, and every map-specific asset (mNNN_...) - an
# unreferenced map asset is an older version of that map's terrain/water/town (user 2026-12-12: "loosing all the old
# maps and only keeping the most recent for each one").
MISSING = set()   # referenced by the live index but neither loose nor packed
RETIRE = re.compile(r"^resource/native_environment/(tex/)?(scorp2_|m\d{3}_|.*_unicorn_route_v1_ground)")


def active():
    index = json.loads((PACKS / "active.json").read_bytes())
    return index, PACKS / index["generation"]


def packed_bytes(gen_dir, entry):
    with (gen_dir / entry[0]).open("rb") as f:
        f.seek(entry[1])
        return zlib.decompress(f.read(entry[2]))


def read_asset(rel, index, gen_dir):
    p = PROJECT / rel
    if p.is_file():
        return p.read_bytes()
    e = index["entries"].get(rel)
    return packed_bytes(gen_dir, e) if e else None


def env_references(index, gen_dir):
    """Every native_environment file the live index reaches, through .pm model and texture references."""
    rows = json.loads((PROJECT / ENV / "index.json").read_bytes())
    models, textures = set(), set()
    for row in rows.values():
        if not isinstance(row, dict):
            continue
        for key in ("terrain", "water"):
            if isinstance(row.get(key), str):
                models.add(row[key])
        for p in row.get("placements", []):
            models.add(p[0])
        for b in row.get("boats", []) or []:
            models.add(b[0])
        for gate in row.get("portcullises", []):
            for leaf in gate.get("leaves", []):
                models.add(leaf["model"])
        for door in row.get("doors", []) or []:
            if isinstance(door, dict) and door.get("stoop"):
                models.add(door["stoop"])
        seq = row.get("waterSequence")
        if isinstance(seq, dict) and seq.get("prefix"):
            textures |= {f"{seq['prefix']}{k:02d}.png" for k in range(int(seq.get("frames", 0)))}
    files = set()
    for name in models:
        rel = f"{ENV}{name}.pm"
        data = read_asset(rel, index, gen_dir)
        if data is None:
            MISSING.add(rel)
            continue
        files.add(rel)
        text = data.decode("utf-8", "replace")
        for mdl in re.findall(r'modeldata\s*=\s*"([^"]+)"', text):
            files.add(ENV + mdl)
        for tex in re.findall(r'"(tex/[^"]+)"', text):
            files.add(ENV + tex)
    files |= {f"{ENV}tex/{t}" for t in textures}
    return files


def tracked_native():
    out = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", "_tools/rpgcobo-tool/project/resource"],
                         capture_output=True, check=True).stdout.decode("utf-8").split("\0")
    pre = "_tools/rpgcobo-tool/project/"
    return {p[len(pre):] for p in out if p.startswith(pre + "resource/native_")
            and Path(p).suffix.lower() in rt_packs.EXTENSIONS}


def plan(verbose=True):
    index, gen_dir = active()
    entries = index["entries"]
    reach = env_references(index, gen_dir)
    approved = {r for r in reach if (PROJECT / r).is_file()} | {r for r in tracked_native() if (PROJECT / r).is_file()}
    supply, same = [], 0
    for rel in sorted(approved):
        e = entries.get(rel)
        data = (PROJECT / rel).read_bytes()
        if e and str(rt_packs.signed_crc(data)) == str(e[4]) and len(data) == e[3]:
            same += 1
            continue
        supply.append(rel)
    corpus = [p for p in PROJECT.rglob("*.sk")] + [p for p in (PROJECT / "data").glob("*.json")]
    corpus += [p for p in (PROJECT / "resource").rglob("*.json") if p != PROJECT / ENV / "index.json"]
    scripts = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in corpus)   # any script or data file
    retire = []
    for rel in sorted(entries):
        if not RETIRE.match(rel) or rel in reach:
            continue
        stem = Path(rel).stem
        if stem in scripts:
            continue
        retire.append(rel)
    retire_bytes = sum(entries[r][2] for r in retire)
    supply_bytes = sum((PROJECT / r).stat().st_size for r in supply)
    touched = {entries[r][0] for r in retire} | {entries[r][0] for r in supply if r in entries}
    result = {"generation": index["generation"], "supply": supply, "retire": retire,
              "unchanged_loose": same, "supply_raw_bytes": supply_bytes, "retire_packed_bytes": retire_bytes,
              "rewritten_shards": sorted(touched),
              "rewritten_shard_bytes": sum(index["packs"][p][0] for p in touched)}
    if verbose:
        print(f"active {index['generation']}: {len(entries)} entries in {len(index['packs'])} shards")
        print(f"supply {len(supply)} new/changed approved assets ({supply_bytes / 1e6:.0f} MB raw); "
              f"{same} approved loose files already identical in the pack")
        print(f"retire {len(retire)} superseded assets ({retire_bytes / 1e6:.0f} MB packed)")
        print(f"shards rewritten: {len(touched)} ({result['rewritten_shard_bytes'] / 1e6:.0f} MB before rewrite) "
              f"plus new shards for the supply")
        by = {}
        for r in supply:
            by[r.split("/")[1]] = by.get(r.split("/")[1], 0) + 1
        print("supply by folder:", by)
        gone = sorted(MISSING | {r for r in reach if not (PROJECT / r).is_file() and r not in entries})
        print(f"MISSING referenced files: {len(gone)}")
        for r in gone[:40]:
            print("  missing", r)
    return result


def build():
    p = plan()
    _, gen_dir = active()
    overlay = WORK / "overlay"
    if overlay.exists():
        shutil.rmtree(rt_packs.extended_path(overlay))
    for rel in p["supply"]:
        dst = overlay / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PROJECT / rel, dst)
    remove = WORK / "remove.txt"
    remove.write_text("\n".join(p["retire"]), encoding="utf-8")
    out = WORK / "out"
    out.mkdir(parents=True, exist_ok=True)
    final = rt_packs.build(overlay, out, previous=gen_dir, overlay=True, remove=p["retire"])
    new = json.loads((final / "active.json").read_bytes())
    old_digests = {v[1] for v in json.loads((PACKS / "active.json").read_bytes())["packs"].values()}
    fresh = {k: v for k, v in new["packs"].items() if v[1] not in old_digests}
    total = sum(v[0] for v in new["packs"].values())
    print(f"built {final.name}: {len(new['entries'])} entries, {len(new['packs'])} shards, {total / 1e9:.2f} GB; "
          f"{len(fresh)} new/rewritten shards to push ({sum(v[0] for v in fresh.values()) / 1e6:.0f} MB)")
    (WORK / "last-build.json").write_text(json.dumps({"generation": final.name, "path": str(final),
                                                      "fresh_shards": sorted(fresh)}, indent=1), encoding="utf-8")
    shutil.rmtree(rt_packs.extended_path(overlay))
    return final


def append(folder):
    """Every native asset under FOLDER/resource goes in as reviewed (the remastered people: E:/TravelerStage/remaster/out);
    the old shards stay as they are and new ones follow, so players fetch only what is new."""
    _, gen_dir = active()
    out = WORK / "out"
    out.mkdir(parents=True, exist_ok=True)
    final = rt_packs.build(Path(folder), out, previous=gen_dir, overlay=True, append=True)
    new = json.loads((final / "active.json").read_bytes())
    fresh = sorted(set(new["packs"]) - set(json.loads((PACKS / "active.json").read_bytes())["packs"]))
    print(f"built {final.name}: {len(new['entries'])} entries, {len(new['packs'])} shards; {len(fresh)} new shards "
          f"({sum(new['packs'][k][0] for k in fresh) / 1e6:.0f} MB to fetch)")
    (WORK / "last-build.json").write_text(json.dumps({"generation": final.name, "path": str(final), "fresh_shards": fresh},
                                                     indent=1), encoding="utf-8")
    return final


def untrack():
    """Pack-only releases refuse packed assets still in the Git index: untrack (never delete) those."""
    last = json.loads((WORK / "last-build.json").read_text())
    entries = json.loads((Path(last["path"]) / "active.json").read_bytes())["entries"]
    paths = [f"_tools/rpgcobo-tool/project/{r}" for r in sorted(tracked_native()) if r in entries]
    for i in range(0, len(paths), 200):
        subprocess.run(["git", "-C", str(REPO), "rm", "--cached", "-q", "--", *paths[i:i + 200]], check=True)
    print(f"untracked {len(paths)} packed loose assets (files kept on disk)")


def prune_generations():
    index, _ = active()
    for d in sorted(PACKS.iterdir()):
        if d.is_dir() and d.name != index["generation"]:
            tracked = subprocess.run(["git", "-C", str(REPO), "ls-files", "--error-unmatch", str(d)],
                                     capture_output=True).returncode == 0
            if tracked:
                subprocess.run(["git", "-C", str(REPO), "rm", "-r", "-q", "--", str(d)], check=True)
            if d.exists():
                shutil.rmtree(rt_packs.extended_path(d))
            print("removed generation", d.name)


def clean_loose():
    """Delete loose native assets whose bytes equal the active pack's (the pack wins at runtime anyway), plus the
    retired converter assets nothing references.  Other loose files are left alone."""
    index, gen_dir = active()
    entries = index["entries"]
    reach = env_references(index, gen_dir)
    gone = freed = 0
    for d in (PROJECT / "resource").glob("native_*"):
        for p in d.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in rt_packs.EXTENSIONS:
                continue
            rel = p.relative_to(PROJECT).as_posix()
            e = entries.get(rel)
            data = p.read_bytes()
            dup = e and len(data) == e[3] and str(rt_packs.signed_crc(data)) == str(e[4]) \
                and packed_bytes(gen_dir, e) == data
            dead = not e and RETIRE.match(rel) and rel not in reach
            if dup or dead:
                freed += len(data)
                p.unlink()
                gone += 1
    print(f"deleted {gone} loose files ({freed / 1e6:.0f} MB) that the active pack holds or nothing uses")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    {"append": lambda: append(sys.argv[2]), "plan": plan, "build": build, "untrack": untrack, "prune-generations": prune_generations,
     "clean-loose": clean_loose}[cmd]()
