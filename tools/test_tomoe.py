"""Tomoe's desk reminders follow the actual handoff at Hoshi-no-Ichi.
For live checks run --engine pre, escort, arrived, done or orders separately.
"""
from pathlib import Path
from itertools import product
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
M = json.loads((PROJECT / "data/map.json").read_bytes())
OFFICE = M["M110"]["event"]
DESK = OFFICE["#2#"]
SPEAKER = "Hida Tomoe"
REMINDERS = (
    "Still in one piece? Good. See that you stay that way.",
    "Leave means leave, Hiruma. The cart won't wait.",
    "The cart made it, Hiruma. Now take that leave.",
)


class Tomoe(unittest.TestCase):
    def test_regen(self):
        import gen_maps

        self.assertEqual(DESK, gen_maps.make("M110")[1].ev["#2#"])
        self.assertEqual(DESK["mdlid"], "EP327")
        self.assertEqual(len(DESK["page"]), 3)
        for page in DESK["page"]:
            self.assertEqual(page["trigger"], 2)
            line, = page["cmdblock"]
            self.assertEqual((line["name"], line["cmd"]), (SPEAKER, "cmd_showmsg"))
            self.assertIn(line["emo"], {"happy", "determined", "worried"})

    def test_all_leave_flags(self):
        for ordered, arrived, complete in product((False, True), repeat=3):
            flags = dict(G011=ordered, G012=arrived, G054=complete)
            pages = [p for p in DESK["page"] if all(
                r["op"] == "==" and flags[r["lvar"]] == r["rvar"] for r in p["reqs"] or [])]
            expected = 0 if complete or not ordered else 2 if arrived else 1
            self.assertEqual(pages[-1]["cmdblock"][0]["text"], REMINDERS[expected], flags)

    def test_delivery_is_after_unloading(self):
        handoff = M["M103"]["event"]["#14#"]["page"][-1]["cmdblock"][0]["cmdblocks"][0]
        arrived, = [i for i, c in enumerate(handoff) if c.get("lvar") == "G012" and c.get("rvar") is True]
        self.assertTrue(any(c.get("name") == "Cart Driver" for c in handoff[:arrived]))
        self.assertTrue(any(c.get("name") == "Merchant" for c in handoff[:arrived]))


def engine(case):
    import playbot

    flags, reply = {
        "pre": ("G100", 0),
        "escort": ("G010,G011", 1),
        "arrived": ("G010,G011,G012", 2),
        "done": ("G010,G011,G012,G054", 0),
        "orders": ("G010", 1),
    }[case]
    name = "tomoe_" + case
    steps = ["wait 2250"]
    if case == "orders":
        steps += ["wait 87000", "until G011 20000"]
    steps += ["talkto 21 19", "wait 2150", f"shot {name}_reply", "wait 3350", "pos"]
    _, late = playbot.launch(name, "M110", 24, 15, steps, vars_=flags, lead="P100", lv="5",
                             extra=["hear"], quiet=True, hidden=True, fast=False, secs=158)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    actual = re.findall(r"MSG Hida Tomoe: (.+)", log)
    print(case, list(dict.fromkeys(actual)), "complete voice clips", log.count("HEAR END"))
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "NOT set", "NOT reached", "BOT STUCK",
                                      "HEAR CUT", "AN ERROR", " threw "))
    assert actual[-1] == REMINDERS[reply]
    assert set(REMINDERS).intersection(actual) == {REMINDERS[reply]}
    if case == "orders":
        assert len(set(actual)) == 10
        assert log.count("HEAR END") >= 16
    else:
        assert not log.count("HEAR SAY")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
