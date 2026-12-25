"""Clothes that hold together in every move (C++: tools/cpp/garment_fit.cpp).
    python -X utf8 -E tools/garment_fit.py [PATTERN ...]    the outfits as the game has them -> E:/TravelerStage/remaster/garment_in (once)
                                                            results -> remaster/out (human_remaster.py try / route_repack.py append)
"""
from pathlib import Path
import json
import struct
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import garment_check as gc  # noqa: E402
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
PATTERNS = [a for a in sys.argv[1:] if not a.startswith("--")]
DIR = "resource/native_tailoring/"


READ = hf.read
hf.read = lambda n: (WORK / "out" / n).read_bytes() if n.endswith(".mot") and (WORK / "out" / n).exists() else READ(n)      # the new motions, with cloth bones


def write_poses(path):
    todo = gc.poses()
    bones = sorted(hf.bind())
    rest = hf.bind()
    inverse = {b: np.linalg.inv(rest[b]) for b in bones}
    with open(path, "wb") as f:
        f.write(struct.pack("<i", len(bones)))
        for b in bones:
            f.write(b.encode().ljust(32, b"\0"))
        f.write(struct.pack("<i", len(todo)))
        for bank, i in todo:
            world = hf.frame(bank, i)
            for b in bones:
                f.write((inverse[b] @ world.get(b, rest[b]))[:, :3].astype("<f4").tobytes())
    return len(todo)


def source(name):
    """The model from before this tool, kept once."""
    kept = WORK / "garment_in" / name
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(hf.read(name))
    return kept


def main():
    names = {n for n in hf.packs()[1] if n.startswith(DIR) and n.endswith(".mdl")}
    names = sorted(names | {p.relative_to(WORK / "garment_in").as_posix() for p in (WORK / "garment_in").rglob("*.mdl")})   # ("try" takes names out of the index)
    known, jobs = set(names), []
    for n in names:
        stem = n[:-4]
        if "_decal" in stem or stem + "_fit.mdl" in known or (PATTERNS and not any(p in n for p in PATTERNS)):
            continue
        if "--rest" in sys.argv and (WORK / "out" / n).exists():
            continue
        model = hf.Mesh(source(n).read_bytes())
        weights = model.weights()
        if (weights.sum(0) > 20).sum() < 5:
            continue                                                    # hats, masks: they sit on one bone
        crest = (stem[:-4] + "_decal_fit" if stem.endswith("_fit") else stem + "_decal") + ".mdl"
        parts = [n] + ([crest] if crest in known else [])
        row = []
        for p in parts:
            out = WORK / "out" / p
            out.parent.mkdir(parents=True, exist_ok=True)
            row += [str(source(p)), str(out)]
        jobs.append((len(model.stream[hf.POSITION]), "\t".join(row)))
    count = write_poses(WORK / "poses.bin")
    jobs.sort(reverse=True)
    (WORK / "garment_jobs.txt").write_text("\n".join(j for _, j in jobs), encoding="utf8")
    print(len(jobs), "garments,", count, "poses", flush=True)
    r = subprocess.run([str(HERE / "cpp/bin/garment_fit.exe"), str(WORK / "poses.bin"), str(WORK / "garment_jobs.txt"), "8", *(str(WORK / "out/resource/native_human" / b) for b in ("shared_male.mdl", "shared_female.mdl"))], capture_output=True, text=True)
    (WORK / "garment_report.txt").write_text(r.stdout, encoding="utf8")
    # The general fitter can transfer skirt bones back from the shared hip wrap.
    from mawashi_binding import refit
    for _, job in jobs:
        fitted = Path(job.split("\t")[1])
        if fitted.name.startswith("mawashi_") and fitted.is_file() and r.returncode == 0:
            refit(fitted)
    lines = r.stdout.splitlines()
    print("\n".join(lines[:12] if len(lines) > 12 else lines), r.stderr.strip())
    print(sum("FAILED" in x for x in lines), "failed")


if __name__ == "__main__":
    main()
