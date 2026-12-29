"""The day's work of the towns as motions (C++: tools/cpp/town_motion.cpp, then grip_motion.cpp and cloth_motion.cpp).
    venv/Scripts/python -X utf8 -E tools/town_motion.py      -> remaster/out/resource/native_chara/town.mot + plugin/rokugan/RokuganTownMoves.sk
"""
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
WORK = Path("E:/TravelerStage/remaster")
BASE = WORK / "grip_in/resource/native_chara/motion_fist.mot"
OUT = WORK / "out/resource/native_chara/town.mot"
TABLE = HERE.parent / "_tools/rpgcobo-tool/project/plugin/rokugan/RokuganTownMoves.sk"
CLIPS = "stand=0:7;walk=8:16;run=16:22;seiza=101:102.8"
#   how thick the handle is, for the fingers (one bank, one thickness)
SLIDE, THICK = 2.0, .8


def run(tool, *args):
    r = subprocess.run([str(HERE / "cpp/bin" / (tool + ".exe")), *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(tool + ": " + r.stdout[-800:] + r.stderr)
    return r.stdout


def main():
    raw, held = WORK / "town_raw.mot", WORK / "town_held.mot"
    rows = [x.split("\t") for x in run("town_motion", BASE, raw, CLIPS).splitlines()]
    clips = [(n, int(a), int(b), int(lp)) for n, a, b, lp, _ in rows]
    jobs = WORK / "town_jobs.txt"
    jobs.write_text(f"{raw}\t{held}\t1\t{SLIDE}\t{THICK}\t" + ";".join(f"{a}:{b}:{lp}:0" for _, a, b, lp in clips) + "\n", encoding="utf8")
    print(run("grip_motion", jobs, 2).strip())
    fast = {"chase": 300, "go": 105, "carry": 100, "load": 85, "yoke": 95, "lamp": 95, "spear": 95}
    field = .015 * .75 * 1.25                                                # metres for a unit of the figure, as people stand on the field
    round_ = {n: (34 / .6 if n != "chase" else 64) * field for n in fast}
    jobs.write_text(f"{held}\t{OUT}\t1\t" + ";".join(f"{a}:{b}:{lp}:30:{fast.get(n, 0)}" for n, a, b, lp in clips) + "\n", encoding="utf8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    print(run("cloth_motion", jobs, 2).strip())
    run("town_motion", "tools", OUT)                                         # what is held the right way round (the bone is bound mirrored)
    TABLE.write_text("//\tMade by tools/town_motion.py: the clips of /resource/native_chara/town.mot (from, to, goes round, metres walked in a round), 30 frames a second.\n"
                     "::Rokugan.TOWN_CLIPS <- {\n" + "".join(f"\tt_{n} = [{a}, {b}, {'true' if lp else 'false'}, {round_.get(n, 0):.3f}],\n" for n, a, b, lp in clips) + "};\n",
                     encoding="utf8", newline="\n")
    print(len(clips), "clips,", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
