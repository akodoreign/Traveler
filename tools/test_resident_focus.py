"""Check normal resident targeting after culling, changing shifts and changing maps.

    python tools/test_resident_focus.py --engine all
    python tools/test_resident_focus.py --verify all
"""
from pathlib import Path
import sys

import playbot

CASES = ("again", "late")
TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
OUT = Path(__file__).resolve().parents[1] / "_art/preview/bot"


def check(x, z, tag):
    return [f"face {x} {z}", "wait 770", TRACE, "shot @name_" + tag, "hold z 114", "wait 3760"]


def engine(case):
    name = "resident_" + case
    shrine = ["warp M285 129 21", *check(129, 23, "altar")]
    stall = ["warp M285 17 26", "wait 1750", *check(20.5, 26.5, "stall")]
    if case == "again":
        args = ["clock 12.45"]
        commands = ["wait 7590", *shrine, "goto 121.5 18.25 9530", *check(121.5, 15.74, "soup"),
                    *stall, "warp M285 129 21", "wait 2100", *check(129, 23, "returned"), *stall,
                    "warp M935 17 10", "untilmap M935 27000", "wait 3000", "warp M285 17.5 26.5",
                    "untilmap M285 27000", "wait 4100", *check(20.5, 26.5, "reentry")]
    elif case == "late":
        args = ["clock 17.24", "focusclock"]
        commands = ["wait 7410", *shrine, *stall, TRACE, "wait 2220", TRACE,
                    "shot @name_asleep", "wait 1940", *check(20.5, 26.5, "awake"),
                    "warp M285 121 18", "wait 1820", *check(121.5, 15.74, "soup")]
    else:
        raise ValueError(case)
    _, timed_out = playbot._launch(
        name, "M285", 128, 20.9, [s.replace("@name", name) for s in commands]+["wait 680"],
        vars_="G614,G645,G616", choice="2,2", lead="P104", lv="39", party="",
        hidden=True, quiet=True, fast=True, extra=[args[0], "encinc 0", *args[1:]], secs=188)
    assert not timed_out, name
    verify(case)


def verify(case):
    log = (OUT / ("resident_" + case) / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log
    for problem in ("BOT jump", "BOT STUCK", "NOT reached", "SCRIPT ERROR", "threw"):
        assert problem not in log, problem

    def rows(prefix):
        return [s.split()[1:] for s in log.splitlines() if s.startswith(prefix)]

    trace = rows("[RESIDENT] ")
    ine = rows("[RESIDENT-POS] 5 ")
    ume = rows("[RESIDENT-POS] 8 ")
    assert len(trace) == len(ine) == len(ume)
    # id, event, name, body xyz, scheduled xz, hidden, awake, visible, triggerable, mode
    assert ine[0][2] == "Ine" and ine[0][8:12] == ["0", "0", "0", "0"]
    assert ine[0][3:6] == ["10.250", "2.000", "13.250"], ine[0]
    for pos in ine + ume:
        assert pos[10] == pos[9], pos
        if pos[8] == "0":
            assert abs(float(pos[3]) - float(pos[6])) < .02, pos
            assert abs(float(pos[5]) - float(pos[7])) < .02, pos
        assert (pos[11] == "1") == (pos[8] == "0" and pos[10] == "1"), pos
    assert trace[0][1:3] == ["64.750", "10.750"], trace[0]
    targets = [int(row[3]) for row in trace]
    visits = 2 if case == "again" else 1
    assert log.count("MSG : The treaty shrine:") == visits
    assert log.count("CHOICE 2: Leave.") == visits
    if case == "again":
        assert targets == [20, 1700007, 1700004, 20, 1700004, 1700004], targets
        assert "MSG Ume:" in log and log.count("MSG Ine:") == 3
        assert ine[3][8:12] == ["0"] * 4 and ume[2][8:12] == ["0"] * 4
        for frame in (2, 4, 5):
            assert ine[frame][8:12] == ["0", "1", "1", "1"]
    else:
        assert case == "late" and len(trace) == 6
        assert targets[:2] == [20, 1700004] and targets[3] != 1700004 and targets[4] == 1700004, targets
        assert 2 <= float(trace[3][0]) < 3 and 12 <= float(trace[4][0]) < 13
        assert log.count("MSG Ine:") == 2
        assert ine[3][8:12] == ["1", "0", "0", "0"] and float(ine[3][4]) < 0
        assert ine[4][8:12] == ["0", "1", "1", "1"]
        assert ume[4][8:12] == ["0"] * 4 and ume[5][8:12] == ["0", "1", "1", "1"]
        assert targets[5] == 1700007 and "MSG Ume:" in log
    print(case, targets, "PASS", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine", "--verify"):
        raise SystemExit("Specify --engine or --verify and all, again or late")
    for name in CASES if sys.argv[2] == "all" else sys.argv[2:]:
        (engine if sys.argv[1] == "--engine" else verify)(name)
