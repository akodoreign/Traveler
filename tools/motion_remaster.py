"""Smooth in-betweens and life for the people's motions, with tools/cpp/motion_remaster.cpp.
python -X utf8 -E tools/motion_remaster.py [--check]
    originals -> E:/TravelerStage/remaster/motion_in (once), results -> remaster/out (then human_remaster.py try / route_repack.py append)
    also writes the roster with the clips that end 1/FINE frame earlier (they used to end in the next clip's first pose)
    and with the slow breath of the clips that stood still. --check: how far the poses are from the old ones, joint by joint."""
import collections
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402
import motfile  # noqa: E402

WORK, FINE = Path("E:/TravelerStage/remaster"), 8
ROOT, FOES = "resource/native_chara/", "resource/native_foe/"
FLAGS = {"motion_fist": "sdhb"}                                     # s = back in two bends, d = head trails, h = hands trail, b = breathe
BREATH = {"stand": 3.4, "stand_f": 3.4, "stand_b": 3.4, "idle": 3.4, "fight": 1.9, "sick": 5.0, "seiza": 4.2}   # seconds for one breath


def original(name):
    """The untouched file, kept from the first run on."""
    kept = WORK / "motion_in" / name
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(hf.read(name))
    return kept


def main():
    roster, foes = (json.loads(original(n + ".json").read_bytes()) for n in (ROOT + "roster", FOES + "index"))
    clips, users = collections.defaultdict(dict), collections.defaultdict(list)      # motion file -> its clips, the lists that play it
    for key, person in [*roster.items(), *foes.items()]:
        if isinstance(person, dict) and "animap" in person:
            name = f"{ROOT}motion_{person['motion']}.mot" if key in roster and person is roster[key] else f"{FOES}{key}.mot"
            if not hf.exists(name):
                continue
            users[name].append(person["animap"])
            for a in person["animap"]:
                clips[name][a["st"], a["en"]] = (bool(a["loop"]), a["spd"])
    arms = [n for n in hf.packs()[1] if n.startswith("resource/native_weapons/combat_") and n.endswith(".mot")]
    for name in arms:                                        # played with the frame numbers of whoever carries the weapon
        for other in [n for n in clips if n.startswith(ROOT)]:
            clips[name].update(clips[other])
    lines = []
    for name, all_ in sorted(clips.items()):
        (WORK / "out" / name).parent.mkdir(parents=True, exist_ok=True)
        flat = ";".join(f"{st}:{en}:{int(lp)}:{fps}" for (st, en), (lp, fps) in sorted(all_.items()) if en > st)
        lines.append(f"{original(name)}\t{WORK / 'out' / name}\t{FINE}\t{FLAGS.get(Path(name).stem, 'sdb')}\t{flat}")
    jobs = WORK / "motion_jobs.txt"
    jobs.write_text("\n".join(lines) + "\n", encoding="utf8")
    if "--check" not in sys.argv:
        done = subprocess.run([HERE / "cpp/bin/motion_remaster.exe", jobs], capture_output=True, text=True)
        rows = done.stdout.splitlines()
        print(*(r for r in rows if r.startswith("FAILED")), sep="\n")
        ends = breaths = 0
        for row in rows:
            if row.startswith("FAILED"):
                continue
            path, size, tail, breath = row.split("\t")
            tail, breath = ({tuple(map(int, t.split(":"))) for t in x.split()[1:]} for x in (tail, breath))
            ends, breaths = ends + len(tail), breaths + len(breath)
            for animap in users[Path(path).relative_to(WORK / "out").as_posix()]:
                for a in animap:
                    span = a["st"], a["en"]
                    if span in tail:
                        a["en"] -= 1 / FINE
                    if span in breath and a["loop"]:
                        a["spd"] = round((a["en"] - a["st"]) / BREATH.get(a["id"], 3.6), 4)
        print(len(rows), "motions,", ends, "clips end in their own pose now,", breaths, "breathe")
        for name, data in ((ROOT + "roster", roster), (FOES + "index", foes)):
            (WORK / "out" / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    far = collections.Counter()
    for name in clips:
        a, b = (motfile.load(p)["parts"] for p in (original(name), WORK / "out" / name))
        for p, q in zip(a, b):
            x, y = (np.array([k["q"] for k in r["keys"]]) for r in (p, q))
            x, y = (v / np.linalg.norm(v, axis=1, keepdims=True) for v in (x, y[::FINE]))
            far[p["name"]] = max(far[p["name"]], round(float(np.degrees(2 * np.arccos(np.clip(np.abs((x * y).sum(1)), 0, 1))).max()), 1))
    print("farthest from an old pose, in degrees:", {k: v for k, v in far.items() if v > .3})


if __name__ == "__main__":
    main()
