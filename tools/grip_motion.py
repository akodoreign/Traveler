"""Hands that hold, fingers that live (C++: tools/cpp/grip_motion.cpp).
    python -X utf8 -E tools/grip_motion.py [PATTERN ...]   every motion of a human figure, as released -> E:/TravelerStage/remaster/grip_in (once),
                                                           results -> remaster/out
"""
import collections
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
ROOT, FOES = "resource/native_chara/", "resource/native_foe/"
REACH = {"pole": (13, .66), "blade": (1.4, .55), "short": (1.0, .52), "iai": (1.4, .55), "club": (4, .72), "bow": (.5, .55), "gun": (1.5, .7), "fist": (0, .55)}
FIST = re.compile(r"^(slash|punch|atk|stick|critical|void_critical|guard|shield)")


def source(name):
    kept = WORK / "grip_in" / name
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(hf.read(name))
    return kept


def main():
    names = [n for n in hf.packs()[1] if n.endswith(".mot") and (n.startswith(ROOT) or n.startswith(FOES))]
    names += [p.relative_to(WORK / "grip_in").as_posix() for p in (WORK / "grip_in").rglob("*.mot")]
    clips = collections.defaultdict(dict)
    for root, file in ((ROOT, "roster"), (FOES, "index")):
        for key, person in json.loads(hf.read(root + file + ".json")).items():
            if isinstance(person, dict) and "animap" in person:
                name = ROOT + f"motion_{person['motion']}.mot" if root == ROOT else FOES + key + ".mot"
                for a in person["animap"]:
                    kind = 2 if a["id"].startswith("point") else 1 if FIST.match(a["id"]) else 0
                    st, en = int(a["st"]), int(-(-a["en"] // 1))
                    clips[name][st, en] = (int(a["loop"]), max(kind, clips[name].get((st, en), (0, 0))[1]))
    lines = []
    for n in sorted(set(names)):
        if sys.argv[1:] and not any(p in n for p in sys.argv[1:]):
            continue
        data = source(n).read_bytes()
        if b"indexN1" not in data or b"handF" not in data:
            continue
        family = next((k for k in REACH if k in Path(n).stem.split("_")), "blade")
        slide, thick = REACH[family]
        flat = ";".join(f"{st}:{en}:{lp}:{k}" for (st, en), (lp, k) in sorted(clips.get(n, {}).items())) or "0:0:0:0"
        out = WORK / "out" / n
        out.parent.mkdir(parents=True, exist_ok=True)
        lines.append(f"{source(n)}\t{out}\t{8 if b'fine' in data else 1}\t{slide}\t{thick}\t{flat}")
    (WORK / "grip_jobs.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    r = subprocess.run([HERE / "cpp/bin/grip_motion.exe", WORK / "grip_jobs.txt", "10"], capture_output=True, text=True)
    rows = r.stdout.splitlines()
    print("\n".join(rows[:14] if len(rows) > 14 else rows), r.stderr)
    print(len(rows), "of", len(lines), "motions;", sum("FAILED" in x for x in rows), "failed")


if __name__ == "__main__":
    main()
