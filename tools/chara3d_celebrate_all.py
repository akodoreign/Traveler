"""Build and verify the companions' victory celebrations and battle fidgets (resource/native_celebrate).

  python -E tools/chara3d_celebrate_all.py            build the banks, props and index, then verify
  python -E tools/chara3d_celebrate_all.py --check    verify the built files and re-run the choreography checks
These are new loose files under their own names, so the packed banks in rtpacks are left as they are.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from chara3d_sheet import blender_exe
from rig3d import ROOT
import celebrations as show
import celebration_cloth as cloth

OUT = ROOT / "_tools/rpgcobo-tool/project/resource/native_celebrate"


def blender(job):
    with tempfile.TemporaryDirectory() as temp:
        data = Path(temp) / "celebrate.json"
        data.write_text(json.dumps(job), encoding="utf-8")
        subprocess.run([blender_exe(), "-b", "--factory-startup", "--threads", "4", "--python-exit-code", "1",
                        "--python", str(ROOT / "tools/blender/chara3d_celebrate.py"), "--", str(data)], check=True)


def prop_names():
    return [*(f"{name}_{side}" for name in show.HAND_PROPS for side in "NF"), *show.BODY_PROPS]


def verify():
    index = show.index()
    if json.loads((OUT / "index.json").read_text(encoding="utf-8")) != json.loads(json.dumps(index)):
        raise ValueError("Celebration index is out of date: rebuild")
    banks = [f"{group}.mot" for group in show.GROUPS]
    expected = {"index.json", *banks, *(p + ext for p in prop_names() for ext in (".mdl", ".pm"))}
    actual = {p.name for p in OUT.iterdir() if p.is_file()}
    if actual != expected:
        raise ValueError(f"Missing celebration assets {sorted(expected - actual)}; unexpected {sorted(actual - expected)}")
    for name in banks:
        with (OUT / name).open("rb") as stream:
            if not cloth.PANELS.issubset(cloth.split(stream.read())[0]):
                raise ValueError(f"Invalid motion file: {name}")
    for name in prop_names():
        if f'modeldata = "{name}.mdl"' not in (OUT / f"{name}.pm").read_text() or not (OUT / f"{name}.mdl").stat().st_size:
            raise ValueError(f"Invalid prop model: {name}")
    used = set()
    for actor, entry in index["actors"].items():
        for group, segments in entry["groups"].items():
            for variant in entry["variants"].values():
                if not segments[variant["chain"][-1]]["loop"] or any(segments[s]["loop"] for s in variant["chain"][:-1]):
                    raise ValueError(f"{actor}: a variant must end in its one looping segment")
            for segment in segments.values():
                used.update(p[0] for p in segment["props"])
    unknown = used - set(show.HAND_PROPS) - set(show.BODY_PROPS)
    if unknown:
        raise ValueError(f"Unknown props {sorted(unknown)}")
    variants = sum(len(entry["variants"]) for entry in index["actors"].values())
    print(f"Verified {len(index['actors'])} performers, {variants} celebration variants and "
          f"{sum(len(e['fidgets']) for e in index['actors'].values())} fidgets across {len(show.GROUPS)} weapon groups "
          f"({len(show.KINDS)} kinds), {len(prop_names())} props")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--solver", type=Path, default=ROOT / "tools/cpp/bin/cloth_motion.exe")
    args = parser.parse_args()
    if not args.check:
        OUT.mkdir(parents=True, exist_ok=True)
        blender({"out": str(OUT), "groups": list(show.GROUPS)})
        (OUT / "index.json").write_text(json.dumps(show.index(), indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                        newline="\n")
        cloth.build(OUT.parents[1], args.solver, OUT)
    else:
        blender({"out": str(OUT), "groups": list(show.GROUPS), "check_only": True})
    verify()


if __name__ == "__main__":
    main()
