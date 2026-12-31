"""Bake hip-following robe tracks for all personal victory and fidget banks.

Build tools/cpp/cloth_motion.cpp first. Then run
python -B tools/celebration_cloth.py OVERLAY [--solver EXE]
Use the packed banks as input unless --source points at a fresh native_celebrate
export. Only the sixteen panel tracks are replaced. Keep raw skeletal keys,
compressed Gendo timeline offsets, props, and any custom data byte-for-byte.
"""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile

import human_fit as hf

ROOT = "resource/native_celebrate/"
PANELS = {f"skirt{i}{s}" for i in range(8) for s in "ab"}
SPECIAL = {"W100":"sword", "tanto":"sword", "unarmed":"empty", "bokken":"blade",
           "club":"heavy", "match":"heavy", "yari":"pole", "yumi":"bow"}


def split(raw):
    """Keep untouched SMOT timeline records in the exact export encoding."""
    if raw[:5] != b"SMOT\0":
        raise ValueError("Expected SMOT v0")
    at, tracks = 6, {}
    for _ in range(raw[5]):
        start = at
        size, = struct.unpack_from(">H", raw, at)
        name = raw[at+2:at+2+size].decode("latin1")
        at += 2+size
        at += 3 + (12 if raw[at+2] else 0) + 68
        lo, hi = struct.unpack_from(">HH", raw, at)
        at += 4
        for _ in range(hi-lo+1):
            mask = raw[at]
            at += 1 + (0 if mask&1 else 6) + (0 if mask&2 else 6) + (0 if mask&4 else 8)
        if raw[at:at+4] != bytes(4) or name in tracks:
            raise ValueError(f"Bad timeline for {name}")
        at += 4
        tracks[name] = (lo, hi, raw[start:at])
    return tracks, raw[at:]


def groups(index, stem):
    private = stem.startswith("gendo_")
    key = stem.removeprefix("gendo_")
    group = SPECIAL.get(key,key) if private else key
    actors = index["actors"]
    for actor, row in actors.items():
        if private and actor != "trav_gendo":
            continue
        yield from row["groups"].get(group,{}).values()


def build(overlay, solver, source=None):
    def read(name):
        if source and (source/name).is_file():
            return (source/name).read_bytes()
        return hf.read(ROOT+name)
    index = json.loads(read("index.json"))
    if source:
        names = {p.name for p in source.glob("*.mot")}
    else:
        names = {k[len(ROOT):] for k in hf.packs()[1] if k.startswith(ROOT) and k.endswith(".mot")}
    if not names:
        raise ValueError("No celebration motions to bake")
    out = overlay/ROOT
    out.mkdir(exist_ok=True, parents=True)
    jobs, originals = [], {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in sorted(names):
            raw = read(name)
            tracks, tail = split(raw)
            base = {k:v for k,v in tracks.items() if k not in PANELS}
            lo, hi = base["pelvis"][:2]
            if len(base)!=50 or base["thighN"][:2] != (lo, hi):
                raise ValueError(f"Unexpected skeleton in {name}")
            clips = set()
            for seg in groups(index, Path(name).stem):
                # C++ accepts local, end-exclusive ranges. Actor-only banks
                # keep their original absolute start in the SMOT file.
                if lo <= seg["st"] <= seg["en"] <= hi:
                    clips.add((seg["st"]-lo, seg["en"]-lo+1, int(seg["loop"])))
            if not clips or {i for a,b,_ in clips for i in range(a,b)} != set(range(hi-lo+1)):
                raise ValueError(f"Unmapped frames in {name} ({lo}..{hi})")
            spans = ";".join(f"{a}:{b}:{loop}:{index['fps']}:0" for a,b,loop in sorted(clips))
            (tmp/name).write_bytes(raw)
            jobs.append(f"{name}\tsolved_{name}\t1\t{spans}")
            originals[name] = base, tail
        (tmp/"jobs.txt").write_text("\n".join(jobs)+"\n",encoding="ascii")
        subprocess.run([solver.resolve(),"jobs.txt","4"],cwd=tmp,check=True)
        for name, (base, tail) in originals.items():
            solved, _ = split((tmp/("solved_"+name)).read_bytes())
            panels = {k:v for k,v in solved.items() if k in PANELS}
            if set(panels)!=PANELS or any(v[:2]!=base["pelvis"][:2] for v in panels.values()):
                raise ValueError(f"Missing or misaligned panels in {name}")
            joined = {**base, **panels}
            data = b"SMOT\0" + bytes([len(joined)]) + b"".join(v[2] for v in joined.values()) + tail
            (out/name).write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("overlay",type=Path)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--solver",type=Path,default=Path(__file__).parent/"cpp/bin/cloth_motion.exe")
    args = parser.parse_args()
    build(args.overlay, args.solver, args.source)
