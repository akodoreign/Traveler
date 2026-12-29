"""Losslessly compact selected Traveler asset shards without changing asset names.

Default plan is metadata-only. --deduplicate also reads candidate asset bytes.
Build verifies the input and output and writes a separate
generation; it never activates, publishes, or deletes an existing generation.
Keeping untouched shard names and bytes lets the in-game updater reuse them.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import shutil
import tempfile

import rt_packs


def compact_plan(index, min_dead_fraction=0.8):
    """Calculate exact unused byte ranges, counting aliases only once."""
    if not 0 <= min_dead_fraction <= 1:
        raise ValueError("min_dead_fraction must be between 0 and 1")
    if index.get("format") != 1 or not index.get("packs") or not index.get("entries"):
        raise ValueError("Invalid pack index")
    packs = index["packs"]
    ranges = defaultdict(set)
    for name, (pack, offset, length, raw_size, crc) in index["entries"].items():
        rt_packs.asset_path(name)
        if (pack not in packs or not all(isinstance(n, int) for n in
                                         (offset, length, raw_size)) or
                offset < 0 or length <= 0 or raw_size < 0 or
                offset + length > packs[pack][0]):
            raise ValueError(f"Invalid entry bounds: {name}")
        ranges[pack].add((offset, length))

    selected = []
    for name, (size, sha) in sorted(packs.items()):
        if (not re.fullmatch(r"pack[0-9]{5}\.pak", name) or
                not 0 < size <= rt_packs.LIMIT or
                not re.fullmatch(r"[0-9a-f]{64}", sha)):
            raise ValueError(f"Invalid pack metadata: {name}")
        live, end = 0, 0
        for offset, length in sorted(ranges[name]):
            if offset < end:
                raise ValueError(f"Partially overlapping compressed entries: {name}")
            live += length
            end = offset + length
        dead = size - live
        if dead and dead / size >= min_dead_fraction:
            selected.append({"pack": name, "old_bytes": size,
                             "new_bytes": live, "reclaimed_bytes": dead})

    before = sum(size for size, _ in packs.values())
    reclaimed = sum(row["reclaimed_bytes"] for row in selected)
    return {
        "generation": index["generation"],
        "asset_count": len(index["entries"]),
        "pack_count": len(packs),
        "selected_shards": selected,
        "old_bytes": before,
        "new_bytes": before - reclaimed,
        "reclaimed_bytes": reclaimed,
        # The updater can reuse identical same-named shards; this estimate
        # excludes the new index, manifest and normal non-pack release files.
        "replacement_pack_bytes": sum(row["new_bytes"] for row in selected),
    }


def deduplicate_index(generation, index):
    """Return a planning index whose duplicate compressed streams share a range.

    The original pack files and index are never changed. Size/CRC merely select
    candidates; digest and exact byte comparison decide equivalence. A path
    keeps its own name and raw size/CRC. Existing aliases count only once.
    """
    generation = Path(generation)
    compact_plan(index, 0)  # validate paths, bounds and overlapping ranges
    groups = defaultdict(lambda: defaultdict(list))
    unique_ranges = set()
    used = defaultdict(int)
    for name, (pack, offset, length, raw_size, crc) in index["entries"].items():
        loc = (pack, offset, length)
        groups[(raw_size, crc, length)][loc].append(name)
        if loc not in unique_ranges:
            unique_ranges.add(loc)
            used[pack] += length

    by_pack = defaultdict(list)
    for key, members in groups.items():
        if len(members) > 1:
            for loc in members:
                by_pack[loc[0]].append((key, loc))
    exact = defaultdict(list)
    for pack, rows in sorted(by_pack.items()):
        data = rt_packs.no_links(generation, Path(pack)).read_bytes()
        size, sha = index["packs"][pack]
        if len(data) != size or rt_packs.digest(data) != sha:
            raise ValueError(f"Duplicate candidate shard checksum mismatch: {pack}")
        view = memoryview(data)
        for key, loc in sorted(rows, key=lambda row: row[1][1]):
            exact[(key, rt_packs.digest(view[loc[1]:loc[1] + loc[2]]))].append(loc)
        del view, data

    def read(loc):
        with rt_packs.no_links(generation, Path(loc[0])).open("rb") as stream:
            stream.seek(loc[1])
            data = stream.read(loc[2])
        if len(data) != loc[2]:
            raise ValueError(f"Short duplicate candidate: {loc[0]}")
        return data

    entries = {name: list(entry) for name, entry in index["entries"].items()}
    stats = {"duplicate_groups": 0, "relocated_paths": 0, "duplicate_bytes": 0}
    for (key, digest), locations in exact.items():
        if len(locations) < 2:
            continue
        # Prefer a densely live shard to make sparse-shard compaction useful.
        # Tie-breaking by the existing pack and offset is deterministic.
        canonical = min(locations, key=lambda loc: (
            -used[loc[0]] / index["packs"][loc[0]][0], loc))
        payload = read(canonical)
        if rt_packs.digest(payload) != digest:
            raise ValueError("Canonical duplicate source changed")
        stats["duplicate_groups"] += 1
        for loc in locations:
            if loc == canonical:
                continue
            if read(loc) != payload:
                raise ValueError("Duplicate digest collision or source changed")
            stats["duplicate_bytes"] += loc[2]
            for name in groups[key][loc]:
                entries[name][:3] = canonical
                stats["relocated_paths"] += 1
    return dict(index, entries=entries), stats


def build(generation, output, min_dead_fraction=0.8, progress=None, deduplicate=False):
    """Build a verified compact generation into a new, separate output root."""
    generation, output = Path(generation).resolve(), Path(output).resolve()
    if output.exists():
        raise ValueError("Output must be a new directory")
    if generation in output.parents or output in generation.parents:
        raise ValueError("Output must be separate from the source generation")
    # Installed packs live under project/rtpacks: never stage inside project.
    if generation.parent.name == "rtpacks" and generation.parent.parent in output.parents:
        raise ValueError("Output must be outside the source project")

    index, encoded = rt_packs.generation_index(generation)
    plan = compact_plan(index, min_dead_fraction)
    report = progress or (lambda _: None)
    if not deduplicate and not plan["selected_shards"]:
        raise ValueError("No shards meet the compaction threshold")
    report("Verifying source generation (all shards and decoded assets)...")
    rt_packs.verify(generation, index)
    working = index
    if deduplicate:
        report("Finding exact duplicate compressed asset streams...")
        working, stats = deduplicate_index(generation, index)
        plan = compact_plan(working, min_dead_fraction)
        plan.update(stats)
        report(json.dumps(plan, indent=2))
        if not plan["selected_shards"]:
            raise ValueError("No shards meet the compaction threshold after deduplication")
    if shutil.disk_usage(output.parent).free < plan["new_bytes"] + rt_packs.LIMIT:
        raise OSError("Not enough free disk space for a separate generation")

    selected = {row["pack"] for row in plan["selected_shards"]}
    entries = {name: list(entry) for name, entry in working["entries"].items()}
    packs = {}
    members = defaultdict(list)
    for name, entry in entries.items():
        members[entry[0]].append((name, entry))

    # A fresh temporary directory is ours alone; the original generation
    # remains untouched even if verification or writing fails.
    with tempfile.TemporaryDirectory(prefix=".compact-", dir=output.parent) as tmp:
        staging = Path(tmp)
        for number, (pack, (size, sha)) in enumerate(sorted(index["packs"].items()), 1):
            if number == 1 or number % 16 == 0 or number == len(index["packs"]):
                report(f"Staging shard {number}/{len(index['packs'])}: {pack}")
            src = generation / pack
            dst = staging / pack
            if pack not in selected:
                shutil.copyfile(src, dst)
                packs[pack] = [size, sha]
                continue

            # At most 49 MiB: check the original compressed bytes at read time.
            data = src.read_bytes()
            if len(data) != size or rt_packs.digest(data) != sha:
                raise ValueError(f"Source shard changed: {pack}")
            offsets = {}
            position = 0
            for _, entry in sorted(members[pack], key=lambda item: (item[1][1], item[1][2], item[0])):
                key = (entry[1], entry[2])
                if key not in offsets:
                    offsets[key] = position
                    position += key[1]
            if position == 0:
                continue  # no indexed assets: omit only this empty shard
            with dst.open("xb") as f:
                for offset, length in offsets:
                    f.write(data[offset:offset + length])
            for _, entry in members[pack]:
                entry[1] = offsets[(entry[1], entry[2])]
            packed = dst.read_bytes()
            packs[pack] = [len(packed), rt_packs.digest(packed)]
        identity = json.dumps({"entries": entries, "packs": packs}, sort_keys=True,
                              separators=(",", ":")).encode()
        new_generation = "v" + rt_packs.digest(identity)[:24]
        new_index = {"format": 1, "generation": new_generation,
                     "packs": packs, "entries": entries}
        if set(entries) != set(index["entries"]) or any(
                entry[3:] != index["entries"][name][3:] for name, entry in entries.items()):
            raise ValueError("Asset identity changed")
        if sum(v[0] for v in packs.values()) != plan["new_bytes"]:
            raise ValueError("Compaction size differs from plan")
        new_encoded = json.dumps(new_index, sort_keys=True, separators=(",", ":")).encode()
        if len(new_encoded) > rt_packs.LIMIT:
            raise ValueError("Index exceeds GitHub pack limit")
        (staging / "active.json").write_bytes(new_encoded)
        report("Verifying compact generation (all shards and decoded assets)...")
        rt_packs.verify(staging, new_index)
        if rt_packs.generation_index(generation)[1] != encoded:
            raise ValueError("Source index changed during compaction")

        # Publish only the staged output tree, not a game's active index.
        output.mkdir()
        final = output / new_generation
        staging.rename(final)
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generation", type=Path)
    parser.add_argument("--min-dead-fraction", type=float, default=0.8,
                        help="Compact shards at least this fraction unused (default: 0.8)")
    parser.add_argument("--output", type=Path,
                        help="New, separate directory to build; omit for a read-only plan")
    parser.add_argument("--deduplicate", action="store_true",
                        help="Alias byte-identical compressed streams by physical range")
    args = parser.parse_args()
    if not args.output or not args.deduplicate:
        index, _ = rt_packs.generation_index(args.generation)
        stats = {}
        if args.deduplicate:
            index, stats = deduplicate_index(args.generation, index)
        plan = compact_plan(index, args.min_dead_fraction)
        plan.update(stats)
        print(json.dumps(plan, indent=2), flush=True)
    if args.output:
        print("Verified compact generation:", build(args.generation, args.output,
                                                    args.min_dead_fraction,
                                                    progress=lambda msg: print(msg, flush=True),
                                                    deduplicate=args.deduplicate))


if __name__ == "__main__":
    main()
