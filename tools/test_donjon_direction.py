"""Exercise the live HUD, journal, compass target and local exit for story step 231."""
from pathlib import Path
import re
import sys

import playbot

TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
START = {"M148": (61, 15), "M149": (61, 11), "M150": (56, 9)}
EXPECTED = {
    "M148": [("entrance", "M148", 30.5, 5, "grey mud"),
             ("guards", "M148", 30.5, 15, "open cell"),
             ("squeak", "M149", 30.5, 8, "crawlspace"),
             ("cleared", "M149", 30.5, 8, "far passage")],
    "M149": [("stones", "M149", 30.5, 8, "safe footing"),
             ("warned", "M149", 30.5, 8, "third stone"),
             ("dust", "M149", 30.5, 12.5, "floor"),
             ("beyond", "M150", 28, 7, "jade dust")],
    "M150": [("troll", "M150", 28, 7, "escaped troll")],
}

def run(mid):
    tag = "donjon_dir_" + mid
    flags = "G100,G101,G054,G200,G201,G210,G211=1,G229,G230,G1227=231"
    if mid != "M148":
        flags += ",G224,G218"
    if mid == "M150":
        flags += ",G225,G226"
    _, late = playbot._launch(tag, mid, *START[mid], ["wait 2801", TRACE, "wait 301"],
                              vars_=flags, lv="39", lead="P100", quiet=True, hidden=True,
                              laptop=True, secs=90)
    log = (Path(__file__).resolve().parents[1]/"_art/preview/bot"/tag/"log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "[DONJON-OUT] 111" in log
    assert not re.search("AN ERROR|BOT evalf .* threw|compile error|Exception in thread",log)
    rows = re.findall(r"^\[DONJON-DIR\] (\w+) (M\d+) (\S+) (\S+) (\S+) (\S+) (\d) (.*)$", log, re.M)
    assert len(rows) == len(EXPECTED[mid]), rows
    for row, target in zip(rows, EXPECTED[mid]):
        label, dest, x, z, px, pz, hud, text = row
        assert (label, dest, float(x), float(z)) == target[:4], row
        assert hud == "1" and target[4] in text and "cellar stair" not in text, row
        if mid == dest:
            assert (float(px), float(pz)) == target[2:4], row
        else:
            assert abs(float(px)-30.5) <= 2 and float(pz) > 20, row
    print(mid, len(rows), "directions and guard cases OK")

if __name__ == "__main__":
    for mid in sys.argv[1:] or START:
        run(mid)
