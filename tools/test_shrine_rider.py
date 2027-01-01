"""Run --engine journey or --engine postgame to decline once and then travel."""
from pathlib import Path
import json
import re
import sys
import unittest
import shrine_routes

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
NOTICE = shrine_routes.RIDE
AFTER = shrine_routes.AFTER
KEY = "-823396378"
TARGET = "evalf " + str(Path(__file__).with_suffix(".sk").resolve())
FIRST = "G1800,G1801,G1162,G1172,G1244=12"
CLEAR = FIRST + ",G1163,G1164,G1165,G1166,G1167,G1168,G1169,G1170,G1206,G1207,G1209"


class Rider(unittest.TestCase):
    def test_rider_pages(self):
        import gen_maps as gm
        from pack_voices import key

        events = json.loads((PROJECT / "data/map.json").read_bytes())["M445"]["event"]
        generated = gm.make("M445")[1].ev
        shrine_routes.stage({"M445": {"event": generated}})
        index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        for eid, notice, gate in (("#500#", NOTICE, [gm.flag("G1801"), gm.flag("G1207", False)]),
                                  ("#20#", AFTER, [gm.flag("G1207")])):
            actor = events[eid]
            self.assertEqual(actor["reqs0"], gate)
            self.assertEqual(actor["page"], generated[eid]["page"])
            narration, label, choices = actor["page"][0]["cmdblock"]
            self.assertEqual(key(narration["name"], narration["text"]), KEY)
            self.assertIn(KEY, index)
            self.assertEqual((label["name"], label["text"]), ("", notice))
            self.assertNotIn(key("", notice), index)
            self.assertEqual(choices["cmdblocks"][0][-1]["dest"]["mapid"], "M457")
            self.assertEqual(choices["cmdblocks"][1], [])


def approach():
    """From the stockade, walk to the ship, then the rider. Check all three."""
    import playbot
    name = "shrine_gate_clear"
    steps = ["wait 4610", "face 115 19", "wait 700", TARGET, "hold z 105", "wait 2170"]
    for x in (107, 101):
        steps += [f"goto {x} 19 7500", "wait 420", f"face {x} 17", "wait 780", TARGET,
                  "hold z 105", "wait 2910"]
    flags = CLEAR + ",G1218,G1220,G1221,G1363," + ",".join(f"G{i}" for i in range(1234, 1242))
    _, late = playbot._launch(name, "M445", 112, 19, steps, vars_=flags, lead="P100", choice="2,1,1",
                              lv="61", quiet=True, hidden=True, laptop=True, secs=95)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    print(*[s for s in log.splitlines() if "[RIDER]" in s], sep="\n")
    assert not late and "BOT finished" in log
    assert re.findall(r"\[RIDER\] D(-?\d+) ", log) == ["17", "21", "20"]
    assert "CHOICE 2: Leave it." in log and log.count("CHOICE 1: Not now.") == 2
    assert "CHOICE 0:" not in log and AFTER in log and shrine_routes.SAIL not in log
    assert not any(s in log for s in ("NOT reached", "BOT STUCK", "RESCUE", " threw ", "ERROR"))


def engine(case):
    import playbot

    if case == "approach":
        return approach()
    flags = FIRST
    if case == "postgame":
        flags = CLEAR
        x, z, notice, wrong = 101, 17, AFTER, NOTICE
    else:
        assert case == "journey"
        x, z, notice, wrong = 101, 17, NOTICE, AFTER
    name = "shrine_rider_" + case + ("_direct" if case == "postgame" else "")
    talk = [f"face {x} {z}", "wait 610", TARGET, "hold z 110"] if case == "postgame" else [f"talkto {x} {z}"]
    steps = ["wait 3380" if case == "postgame" else "wait 2100", *talk, "wait 12400",
             f"shot {name}_notice", "wait 10900" if case == "postgame" else "wait 6200",
             *talk, "untilmap M457 39500", "wait 1600", "pos"]
    sx, sz = x, z + 2
    _, late = playbot.launch(name, "M445", sx, sz, steps, vars_=flags, lead="P100", lv="61",
                             choice="1,0", extra=["hear"], quiet=True, hidden=True, fast=False, secs=105)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    print(case, [s for s in log.splitlines() if "HEAR END" in s or "HEAR SILENT" in s or "BOT pos" in s])
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "NOT set", "NOT reached", "BOT STUCK",
                                      "HEAR CUT", "AN ERROR", " threw "))
    assert log.count(f"HEAR END {KEY} ") == 2
    if case == "postgame":
        assert log.count("[RIDER] D20 ") == 2 and "[RIDER] D17 " not in log
    assert len([line for line in log.splitlines() if "HEAR SILENT" in line and notice in line]) == 2
    assert wrong not in log and re.search(r"BOT pos M457\b", log)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
