"""The body under every outfit (C++: tools/cpp/body_trim.cpp): all skin an eye could reach stays, closed-in skin goes.
    python -X utf8 -E tools/body_trim.py [PATTERN ...]     after hand_forge.py and garment_fit.py; results -> remaster/out/resource/native_human/under/
"""
from pathlib import Path
import json
import re
import struct
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
OUT = "resource/native_human/under/"
READ = hf.read
hf.read = lambda n: (WORK / "out" / n).read_bytes() if n.endswith(".mot") and (WORK / "out" / n).exists() else READ(n)      # the new motions, with cloth bones
CALM = [("fist", c, t) for c, t in (("stand", 0), ("walk", .1), ("walk", .6), ("run", .2), ("run", .7), ("seiza", .5), ("talk", .5), ("rei", .5))] + [("blade", "guard", .5)]


def write_poses(path):
    roster = json.loads(hf.read("resource/native_chara/roster.json"))
    clips = {}
    for v in roster.values():
        if isinstance(v, dict) and "animap" in v:
            clips.setdefault(v["motion"], {c["id"]: c for c in v["animap"]})
    rest = hf.bind()
    bones = sorted(rest)
    with open(path, "wb") as f:
        f.write(struct.pack("<i", len(bones)) + b"".join(b.encode().ljust(32, b"\0") for b in bones) + struct.pack("<i", len(CALM)))
        for bank, clip, t in CALM:
            c = clips[bank][clip]
            world = hf.frame("native_chara/motion_" + bank, int((c["st"] + (c["en"] - c["st"]) * t) * 8))
            for b in bones:
                f.write((np.linalg.inv(rest[b]) @ world.get(b, rest[b]))[:, :3].astype("<f4").tobytes())


def newest(name):
    done = WORK / "out" / name
    if done.exists():
        return done
    kept = WORK / "trim_in" / name
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(hf.read(name))
    return kept


def main():
    patterns = sys.argv[1:]
    index = json.loads(hf.read("resource/native_tailoring/index.json"))
    meshes = {}                                                             # garment model -> bodies that can wear it
    skins = {}
    listing = {n for n in hf.packs()[1]} | {p.relative_to(WORK / "out").as_posix() for p in (WORK / "out/resource").rglob("*.mdl")}
    for n in sorted(x for x in hf.packs()[1] if x.startswith("resource/native_human/") and x.endswith(".pm")):
        d = re.search(r'modeldata = "([^"]+)\.mdl"', hf.read(n).decode("utf8", "replace"))
        if d and re.search(r"^(shared_(fe)?male|.*_body_hd|.*_soft_body)$", d[1]):
            skins[n.rsplit("/", 1)[1][:-3]] = d[1]
    bodies = sorted(set(skins.values()))
    for group in ("items", "defaults", "costumes", "wearerBodyFits"):
        for key, record in index[group].items():
            name = index["repaired"].get(record["mesh"], record["mesh"])
            if f"resource/native_tailoring/{name}.mdl" not in listing:
                continue
            own = [b for b in bodies if key.split(":")[0] in b] if group in ("defaults", "wearerBodyFits") else [b for b in bodies if "grandmother" not in b]
            person = skins.get(key.split(":")[0])
            meshes.setdefault(name, set()).update([person] if person and group in ("defaults", "wearerBodyFits") else own or ["shared_male", "shared_female"])
    for who in ("trav_rensei", "side_actor_a", "side_actor_b", "side_actor_c"):   # the stage robes (RokuganKabukiWardrobe.sk)
        meshes[who + "_kabuki"] = {skins.get(who, "shared_male")}
    for kinds in index.get("sewn", {}).values():                            # the new clothes (tools/loom.py)
        for wear in kinds.values():
            for look in wear["m"] + wear["f"]:
                meshes[look[0]] = set(bodies)
    for n in listing:                                                       # the wrestlers' belts bring their own bare body (RokuganMawashi.sk)
        stem = n.rsplit("/", 1)[1][:-4]
        if n.startswith("resource/native_tailoring/mawashi_") and "_decal" not in stem and stem + "_fit" not in index["repaired"].values():
            meshes[stem] = set(bodies) - {"side_grandmother_soft_body"}
    poses = WORK / "calm.bin"
    write_poses(poses)
    lines = []
    for name, wear in sorted(meshes.items()):
        if patterns and not any(p in name for p in patterns):
            continue
        cloth = newest(f"resource/native_tailoring/{name}.mdl")
        for b in sorted(wear):
            out = WORK / "out" / OUT / f"{name}~{b}.tri"
            out.parent.mkdir(parents=True, exist_ok=True)
            lines.append("\t".join((str(cloth), str(newest(f"resource/native_human/{b}.mdl")), str(out), "-")))
    (WORK / "out" / OUT / "index.json").write_text(json.dumps(skins, indent=1), encoding="utf8")
    (WORK / "trim_jobs.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    r = subprocess.run([HERE / "cpp/bin/body_trim.exe", poses, WORK / "trim_jobs.txt", "10"], capture_output=True, text=True)
    rows = r.stdout.splitlines()
    print("\n".join(rows[:10]), r.stderr)
    print(len(rows), "of", len(lines), "under-bodies;", sum("FAILED" in x for x in rows), "failed")


if __name__ == "__main__":
    main()
