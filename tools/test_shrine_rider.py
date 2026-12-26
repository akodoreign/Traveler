"""Run --engine journey or --engine postgame to decline once and then travel."""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
NOTICE = "(The deep Shadowlands. Recommended level 61.)"
AFTER = "(The post-game: the deep Shadowlands, Lv 61+. Recommended level 61.)"
KEY = "-823396378"


class Rider(unittest.TestCase):
    def test_rider_pages(self):
        import gen_maps as gm
        from pack_voices import key

        events = json.loads((PROJECT / "data/map.json").read_bytes())["M445"]["event"]
        generated = gm.make("M445")[1].ev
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


def engine(case):
    import playbot

    flags = "G1800,G1801,G1162,G1172,G1244=12"
    if case == "postgame":
        flags += ",G1163,G1164,G1165,G1166,G1167,G1168,G1169,G1170,G1206,G1207,G1209"
        x, z, notice, wrong = 118, 19, AFTER, NOTICE
    else:
        assert case == "journey"
        x, z, notice, wrong = 101, 17, NOTICE, AFTER
    name = "shrine_rider_" + case
    talk = f"talkto {x} {z}"
    steps = ["wait 2100", talk, "wait 12400", f"shot {name}_notice", "wait 6200",
             talk, "untilmap M457 39500", "wait 1600", "pos"]
    # Approach the postgame rider from the east, clear of the adjacent stockade gate.
    sx, sz = (x + 2, z) if case == "postgame" else (x, z + 2)
    _, late = playbot.launch(name, "M445", sx, sz, steps, vars_=flags, lead="P100", lv="61",
                             choice="1,0", extra=["hear"], quiet=True, hidden=True, fast=False, secs=105)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    print(case, [s for s in log.splitlines() if "HEAR END" in s or "HEAR SILENT" in s or "BOT pos" in s])
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "NOT set", "NOT reached", "BOT STUCK",
                                      "HEAR CUT", "AN ERROR", " threw "))
    assert log.count(f"HEAR END {KEY} ") == 2
    assert len([line for line in log.splitlines() if "HEAR SILENT" in line and notice in line]) == 2
    assert wrong not in log and re.search(r"BOT pos M457\b", log)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
