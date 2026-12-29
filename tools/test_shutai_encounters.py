"""python -E tools/test_shutai_encounters.py [--engine [--failure]]
Run each engine case in a separate command. This game allows one instance per engine folder.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import shutai_encounters as sc

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


class ShutaiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.town = json.loads((PROJECT / "data/map.json").read_bytes())["M349"]["event"]
        cls.flags = json.loads((PROJECT / "data/gvar.json").read_bytes())

    def test_rebuild(self):
        import gen_maps
        for src in (self.town, gen_maps.make("M349")[1].ev):
            maps = {"M349": {"event": deepcopy(src)}}
            sc.apply(maps, self.flags)
            once = deepcopy(maps)
            sc.apply(maps, self.flags)
            self.assertEqual(once, maps)
            self.assertEqual(str(maps).count("'mdlid': 'EP627'"), 1)
            self.assertEqual(maps["M349"]["event"]["#3#"]["price"], 30)
        self.assertEqual(self.flags["G1955"]["defval"], 0)

    def test_junctions(self):
        ev = self.town
        man = ev["#6#"]["page"]
        self.assertEqual(man[1]["moveaction"], "rt_follow")
        self.assertEqual(man[2]["moveaction"], "rt_follow")
        self.assertEqual(man[-1]["reqs"], [sc.flag("G842")])
        self.assertEqual(man[-1]["moveaction"], "stop")
        self.assertEqual(ev["#191#"]["page"][0]["trigger"], 5)
        self.assertEqual(ev["#4#"]["page"][-1]["reqs"], [sc.flag("G844")])
        self.assertNotIn("Rokugan.roll", str(ev["#4#"]))
        self.assertEqual(ev["#3#"]["role"], "hotel")
        self.assertIn("Honor -1", str(ev["#193#"]))
        self.assertIn("Rokugan.roll( 70)", str(ev["#193#"]))
        self.assertIn(sc.MARKER, (PROJECT / "plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf8"))


def engine(successes=(True,)):
    import playbot
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    for success in successes:
        name = "shutai_shadow" if success else "shutai_late"
        steps = ["wait 1100", check, f"shot {name}_start"]
        if success:
            # Walk on the street, stop under the curtain, meet an actual follower.
            steps += ["goto 52 20 9000", "wait 600", check, f"shot {name}_tail",
                      "goto 63 20 8000", "until G1953 7000", "wait 1300", check, f"shot {name}_curtain",
                      "goto 65 25 9000", "until G842 9500", "wait 1300", check, f"shot {name}_met"]
        steps += ["warp M349 54 22", "wait 900", "talkto 54 25", "until G1954 8000", "wait 1000", check]
        steps += ["warp M349 58 21", "wait 750", "talkto 58 24", "wait 1350", check]
        steps += ["warp M349 58 21", "wait 750", "talkto 58 24", "wait 1250", f"shot {name}_wife",
                  "until G844 8500", "wait 2800", check, f"shot {name}_after"]
        steps += ["warp M349 54 22", "wait 850", "talkto 54 25", "wait 1200", check,
                  "vars G842 G844 G1953 G1954 G1955 G060", "wait 800"]
        _, late = playbot.launch(name, "M349", 38, 20, steps,
                                vars_="G840,G869,G060=11" if success else "G840,G869,G842,G060=9",
                                choice="0,1,0", lead="P105", lv="6", extra=["clock 11" if success else "clock 18"],
                                hidden=True, quiet=True, secs=155)
        log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
        rows = [line.split() for line in re.findall(r"\[SHUTAI\] (.*)", log)]
        print(*rows, sep="\n")
        assert not late and "BOT finished" in log and "NOT set" not in log and "missing scene actor" not in log
        assert "CHOICE 1: Come back later." in log and "CHOICE 0: Wait for the innkeeper's wife." in log
        assert log.count("[SHUTAI roll] 70") == 1
        assert "Bloodless. I said nothing." in log
        assert ("Both of them bloodless." in log) == success
        assert ("Honor -1" in log) != success
        assert [r[-1] for r in rows[-4:]] == ["0", "0", "1", "1"]
        assert all(r[2] == "29.0" for r in rows[-4:-2])
        assert rows[-1][-2] == ("11" if success else "8")
        assert rows[-1][6:8] == ["25.00", "12.50"]
        assert float(rows[-3][0]) - float(rows[-4][0]) < .15
        if success:
            assert float(rows[1][4]) > float(rows[0][4]) + 2.0
            assert 1.2 < float(rows[1][8]) - float(rows[1][4]) < 3.5
            assert rows[2][2:4] == ["32.5", "12.5"]
            assert "var G842 = true" in log and "MSG Shosuro Noburo:" in log
            assert 18.0 <= float(rows[-1][0]) < 18.2
        else:
            assert "MSG Shosuro Noburo:" not in log
            assert 18.2 <= float(rows[-1][0]) < 18.5


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine(("--failure" not in sys.argv,))
    else:
        unittest.main()
