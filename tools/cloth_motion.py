"""Skirts that swing with the legs (C++: tools/cpp/cloth_motion.cpp).
    python -X utf8 -E tools/cloth_motion.py [PATTERN ...]    after grip_motion.py: adds the cloth bones to every human motion in remaster/out
"""
import collections
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
ROOT, FOES = "resource/native_chara/", "resource/native_foe/"


def travel(clip):
    return 300 if clip.startswith(("run", "dash", "sprint")) else 105 if clip.startswith("walk") else 0


def main():
    names = {n for n in hf.packs()[1] if n.endswith(".mot") and "streamers" not in n}
    names |= {p.relative_to(WORK / "grip_in").as_posix() for p in (WORK / "grip_in").rglob("*.mot")}
    clips = collections.defaultdict(dict)
    for root, file in ((ROOT, "roster"), (FOES, "index")):
        for key, person in json.loads(hf.read(root + file + ".json")).items():
            if isinstance(person, dict) and "animap" in person:
                name = ROOT + f"motion_{person['motion']}.mot" if root == ROOT else FOES + key + ".mot"
                for a in person["animap"]:
                    at = int(a["st"]), int(-(-a["en"] // 1))
                    was = clips[name].get(at, (0, 0, 0))
                    clips[name][at] = (int(a["loop"]) | was[0], max(float(a["spd"]), was[1]), max(travel(a["id"]), was[2]))
    lines = []
    for n in sorted(names):
        if sys.argv[1:] and not any(p in n for p in sys.argv[1:]):
            continue
        done = WORK / "out" / n
        if not done.exists():
            data = hf.read(n) if not (WORK / "grip_in" / n).exists() else (WORK / "grip_in" / n).read_bytes()
            if b"thighN" not in data or b"footF" not in data or b"pelvis" not in data:
                continue
            done.parent.mkdir(parents=True, exist_ok=True)
            done.write_bytes(data)
        data = done.read_bytes()
        if b"thighN" not in data or b"footF" not in data or b"pelvis" not in data:
            continue
        flat = ";".join(f"{st}:{en}:{lp}:{sp:.3f}:{wi}" for (st, en), (lp, sp, wi) in sorted(clips.get(n, {}).items())) or "0:0:0:8:0"
        lines.append(f"{done}\t{done}\t{8 if b'fine' in data else 1}\t{flat}")
    (WORK / "cloth_jobs.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    r = subprocess.run([HERE / "cpp/bin/cloth_motion.exe", WORK / "cloth_jobs.txt", "10"], capture_output=True, text=True)
    rows = r.stdout.splitlines()
    print("\n".join(rows[:14]), r.stderr)
    print(len(rows), "of", len(lines), "motions;", sum("FAILED" in x for x in rows), "failed")


if __name__ == "__main__":
    main()
