"""Run Goro's lesson, round-trip the save in memory and inspect a real School menu."""
from pathlib import Path
import re
import sys

import playbot

TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
OUT = Path(__file__).resolve().parents[1] / "_art/preview/bot"
CASES = ("locked", "lesson", "eight", "known")


def run(case):
    assert case in CASES
    tag = "earth_school_" + case
    flags = "G054,G100,G101,G200,G201,G210,G230,G224,G225,G226,G1227=14"
    if case != "locked":
        flags += ",G214,G216"
    if case == "known":
        flags += ",G1224"
    party = ["P100", "P132"]
    if case == "eight":
        flags += ",G1363"
        party = ["P106", "P101", "P107", "P102", "P103", "P104", "P105", "P100"]
    steps = ["wait 2300", "warp M164 19 17", "wait 6941", "face 19 19", "wait 1176",
             "hold z 182", "wait 4500", "untilmap M164 72000", "wait 1810", TRACE,
             "warp M148 61 30", "until G213 24000", "untilmap M148 152000", "wait 1600", TRACE]
    _, late = playbot._launch(tag, "M903", 27, 22, steps, lead=party[0], party=",".join(party[1:]),
                              vars_=flags, lv="39", choice="0", quiet=True, hidden=True, fast=True,
                              laptop=True, extra=[tag, "encinc 0"], secs=285)
    log = (OUT/tag/"log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "VICTORY!!" in log
    assert not re.search("AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error", log)
    got = int(case != "locked")
    slot = party.index("P100")
    assert log.count("Natsuko learns the Crab kata Striking as Earth") == int(case in ("lesson", "eight"))
    assert "Hiruma Goro:" in log
    assert f"[EARTH-SAVE] slot={slot} flag={got} skill={got}" in log
    assert f"[EARTH-SCHOOL] flag={got} skill={got} count={got}" in log
    assert f"[EARTH-RETURN] M148 slot={slot} flag={got}" in log
    print(case, "save, School entry and formation verified", flush=True)


if __name__ == "__main__":
    for label in sys.argv[1:] or CASES:
        run(label)
