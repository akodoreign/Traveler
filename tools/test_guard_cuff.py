"""The actor at the altar must have a source for his name on every branch."""
from copy import deepcopy
import re
import sys
import unittest

import egg_altar
from test_nezumi_guards import PROJECT, ROOT, load
from test_guard_armour import walk, CLOSE

CUFF = '::Rokugan.eggClue("cuff");'
LABEL = ['::Rokugan.eggBeat("cuff");', 620, CUFF, 2800, CLOSE, '::Rokugan.eggBeat("greet");', 550]
FIRST = ["981933482", "1208073975", "105909112", "-1497111817", "-1497127141", "60378300"]
CASES = {
    "unknown": [],
    "legacy": ["G043", "G018"],
    "told": ["G018", "G017"],
    "identified": ["G018", "G017", "G043", "G1756"],
}


class Cuff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = load(PROJECT / "data/map.json")["M133"]["event"]
        cls.scene = cls.events["#4#"]["page"][0]["cmdblock"]

    def test_name_before_dialogue(self):
        self.assertEqual(self.events["#4#"]["mdlid"], "EP348")
        self.assertEqual(self.scene[7]["text"], "Brought scout.")
        self.assertEqual(self.scene[8], egg_altar.read_stitching())
        self.assertTrue(self.scene[9]["text"].startswith("A Crab!"))
        self.assertEqual(self.scene[10]["name"], "Hiruma Natsuko")
        self.assertTrue(self.scene[10]["text"].endswith("Ryozo?"))
        self.assertTrue(self.scene[11]["text"].startswith("You know my name!"))
        for trial, flags in CASES.items():
            with self.subTest(trial=trial):
                state = dict.fromkeys(flags, True)
                # As on the live route, finish the already started scene.
                trace = list(walk(self.scene[:12], state))
                start = trace.index(FIRST[2])+1
                observed = trace[start:trace.index(FIRST[3])]
                self.assertEqual(observed, [] if trial == "identified" else LABEL)
                self.assertEqual([v for v in trace if v in FIRST], FIRST)
                self.assertEqual(state, dict.fromkeys([*flags, "G045"], True))
        # A stale recognition flag cannot confer knowledge of Satomi's story.
        self.assertEqual(list(walk([self.scene[8]], {"G1756": True})), LABEL)

    def test_staged_upgrade(self):
        events = deepcopy(self.events)
        del events["#4#"]["page"][0]["cmdblock"][8]
        egg_altar.altar(events)
        self.assertEqual(events, self.events)
        egg_altar.altar(events)
        self.assertEqual(events, self.events)

    def test_inspection(self):
        plugin = (PROJECT / "plugin/rokugan/RokuganEggAltar.sk").read_text("utf8")
        for text in ('text("Stitched on his cuff"', 'text("Seppun Ryozo"', 'joint(r,"handF")',
                     'focus(st,hand.x,hand.z,4.35)', 'key=="greet"', "card.removeFromParent()"):
            self.assertIn(text, plugin)


def engine(case, check):
    name = "guard_cuff_" + case
    shot = name + "_scene"
    shown = case != "identified"
    if not check:
        import playbot
        probe = "evalf " + str((ROOT / "tools/test_guard_cuff.sk").resolve())
        steps = ["wait 1650", "goto 58 28 8500", "talkto 58 30",
                 probe if shown else "wait 18200", "wait 300", "shot " + shot,
                 "until G1840 158000", "wait 960", "vars G017 G048 G1756 G1840"]
        flags = "G100,G101,G011,G012,G014,G015,G021,G022,G024,G040,G041,G042,G044,G1227=7".split(",")
        _, late = playbot.launch(name, "M133", 58, 18, steps, lead="P100", lv="32", quiet=True,
                                 vars_=",".join(flags + CASES[case]), choice="0,1,0",
                                 fast=False, hidden=True, secs=240, extra=["tank", "hear"])
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot+".png")).is_file()
    # Spoken dialogue can include "threw". Keep scanning all diagnostic lines.
    assert not any(" threw " in line for line in log.splitlines()
                   if not line.lstrip().startswith(("[RT] MSG ", "[RT] HEAR SAY ")))
    assert not any(s in log for s in ("AN ERROR", "NOT reached", "NOT set", "[RT] voice:"))
    assert "BOT var G1840 = true" in log
    # Without Satomi's trust there is no aunt option and persuasion cannot succeed.
    assert ("BOT var G048 = true" in log) == ("G017" in CASES[case])
    assert ("BOT var G1756 = true" in log) == (not shown)
    assert log.count("[RT] EGG clue cuff") == int(shown)
    if shown:
        assert log.index("HEAR END " + FIRST[2]) < log.index("[CUFF] attached 1") < log.index("HEAR SAY " + FIRST[3])
    for tag in ("SAY", "END", "CUT"):
        played = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in FIRST]
        assert played == ([] if tag == "CUT" else FIRST), (case, tag, played)
    print(case, "ok")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
