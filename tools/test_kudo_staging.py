"""Kudo investigation, chamber delivery, river summons and recruitment.
python -E tools/test_kudo_staging.py [--engine]
"""
from copy import deepcopy
import itertools
import json
from pathlib import Path
import re
import sys
import unittest

import kudo_staging as kudo

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


class KudoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.maps = {mid: raw[mid] for mid in ("M351", "M352", "M353", "M373")}
        cls.flags = json.loads((PROJECT / "data/gvar.json").read_bytes())

    def test_single_and_mixed_rebuilds(self):
        import gen_maps as gm
        source = {mid: gm.make(mid)[1].ev for mid in ("M351", "M352", "M353")}
        for rebuilt in itertools.product((True, False), repeat=3):
            with self.subTest(regenerated=rebuilt):
                maps = deepcopy(self.maps)
                for mid, fresh in zip(source, rebuilt):
                    if fresh:
                        maps[mid]["event"] = deepcopy(source[mid])
                kudo.apply(maps, self.flags)
                snapshot = deepcopy(maps)
                kudo.apply(maps, self.flags)
                self.assertEqual(maps, snapshot)
                self.assertEqual(str(maps["M353"]["event"]["#7#"]).count('joinReady( "P136"'), 1)
                self.assertNotIn('joinReady( "P136"', str(maps["M351"]))
                recruit = str(maps["M353"]["event"]["#7#"])
                self.assertIn("::Rokugan.partyCount() < ::Rokugan.partyCap()", recruit)
                self.assertNotIn("P132", recruit)
                self.assertIn("G1906", str(maps["M353"]["event"]["#5#"]))
                self.assertEqual(str(maps["M352"]).count("takeDisguise("), 1)
                self.assertEqual(maps["M373"]["event"]["#3#"]["mdlid"], "EP629")

    def test_map_door_and_target_contract(self):
        bw = PROJECT / "data/mapdata"
        self.assertEqual((bw / "M373.bw").read_bytes(), (bw / "M352.bw").read_bytes())
        env = PROJECT / "resource/native_environment"
        row = json.loads((env / "rows/M373.json").read_bytes())
        for key in [row["terrain"], *(pose[0] for pose in row["placements"]),
                    *(entry["pose"][0] for entry in row["storyPlacements"])]:
            self.assertTrue((env / (key + ".pm")).exists(), key)
        self.assertEqual(row["storyPlacements"][0]["reqs"], [kudo.flag("G1902")])
        plugin = PROJECT / "plugin/rokugan"
        self.assertIn(kudo.MARKER, (plugin / "RokuganMarker.sk").read_text(encoding="utf8"))
        data = (plugin / "RokuganMarkerData.sk").read_text(encoding="utf8")
        for required in ('M352 = ["M351", "M373"]', 'M373 = ["M352"]', 'M373 = "P105"', '["M352>M373"]'):
            self.assertIn(required, data)
        self.assertIn("M373 = true", (plugin / "RokuganCompassData.sk").read_text(encoding="utf8"))
        self.assertNotIn('["M351", 55.0, 10.5, [["G853"', data)
        for key in kudo.FLAGS:
            self.assertIs(self.flags[key]["defval"], False)

    def test_legacy_and_resume_points(self):
        hall, up, quay, guest = [self.maps[mid]["event"] for mid in ("M352", "M373", "M351", "M353")]

        def page(event, **state):
            # Reload at each boundary. Old saves omit all the G1900 series.
            state = json.loads(json.dumps(state))

            def ok(gates):
                for req in gates or []:
                    value = state.get(req["lvar"], False)
                    if req["op"] == ">=" and value < req["rvar"]:
                        return False
                    if req["op"] == "==" and value != req["rvar"]:
                        return False
                return True

            if ok(event.get("reqs0")):
                return next((p for p in reversed(event["page"]) if ok(p["reqs"])), None)

        self.assertIsNotNone(page(hall["#7#"], G848=True))
        self.assertIsNotNone(page(hall["#7#"], G858=True))
        self.assertIsNone(page(hall["#190#"], G1900=True, G858=True))
        self.assertIsNone(page(hall["#2#"]))
        self.assertIsNotNone(page(hall["#2#"], G1901=True))
        self.assertIsNotNone(page(up["#2#"], G1901=True))
        self.assertIsNone(page(up["#2#"], G1901=True, G1902=True))
        self.assertIn("Return to the hall.", str(page(up["#1#"], G849=True)))
        self.assertIsNone(page(quay["#8#"], G876=True, G849=True, G851=1))
        legacy = dict(G876=True, G849=True, G851=2)
        self.assertIsNotNone(page(quay["#8#"], **legacy))
        self.assertIsNone(page(quay["#8#"], **legacy, G1903=True))
        self.assertIn("P136", str(page(guest["#7#"], **legacy, G1903=True)))
        self.assertIsNone(page(guest["#7#"], **legacy, G1903=True, G853=True))


def engine():
    import playbot
    name = "kudo_staging"
    check = "evalf " + str(Path(__file__).resolve().with_name("test_scorpion_governor.sk"))

    def visit(mid, x, z, tx, tz, done=None, shot=None):
        steps = [f"warp {mid} {x} {z}", "wait 800", f"talkto {tx} {tz}"]
        if shot:
            steps += ["wait 350", f"shot {name}_{shot}"]
        return steps + ([f"until {done} 12000"] if done else ["wait 800"]) + ["wait 1350", check]

    steps = ["until G1906 16000", "wait 2000", check, f"shot {name}_chart"]
    steps += visit("M352", 20, 14, 20, 16, "G852", "hana")
    steps += visit("M352", 16, 14, 16, 17, "G1900")
    steps += visit("M352", 13, 18, 13, 21)
    steps += visit("M352", 13, 18, 13, 21, "G858", "pillar")
    steps += visit("M352", 9, 17, 9, 20, "G1901") + [f"shot {name}_held"]
    steps += visit("M352", 23, 17, 26, 17) + ["untilmap M373 9000", check, f"shot {name}_upper"]
    steps += visit("M373", 16, 14, 16, 17, "G1902", "supper") + [f"shot {name}_plate"]
    steps += visit("M373", 6, 15, 6, 12, "G849") + ["untilmap M352 9000", check]
    steps += visit("M351", 34, 19, 34, 16, "G1903", "quay")
    steps += visit("M353", 15, 13, 15, 16, "G853", "council")
    steps += ["vars G849 G851 G858 G853 G865 G1901 G1902 G1903 G1904 G1905 G1906 G1907", "wait 1200"]
    _, late = playbot.launch(name, "M353", 13, 14, steps, vars_="G845,G848", choice="0,0,1,0,0,0,0,0,1",
                             lead="P105", lv="9", extra=["clock 12"], hidden=True, quiet=True, secs=215)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[KUDO\] (.*)", log)]
    print(*rows, sep="\n")
    assert not late and "BOT finished" in log and "NOT set" not in log and "missing scene actor" not in log
    assert "CHOICE 1: Come back later." in log
    assert len({r[1] for r in rows}) == 1
    wanted = [
        ("M353", 12, 109, "M352", 1, "served"), ("M352", 12, 109, "M352", 2, "maid"),
        ("M352", 12, 250, "M352", 2, "maid"), ("M352", 20, 251, "M352", 3, "maid"),
        ("M352", 20, 252, "M352", 3, "held"), ("M373", 20, 252, "M373", 3, "held"),
        ("M373", 20, 258, "M373", 3, "served"), ("M352", 20, 253, "M351", 3, "served"),
        ("M351", 20, 254, "M353", 3, "served"), ("M353", 20, 108, "M355", 3, "served")]
    for row in rows:
        if wanted and (row[0], int(row[2]), int(row[3]), row[4], int(row[7]), row[8]) == wanted[0]:
            wanted.pop(0)
    assert not wanted, wanted
    assert rows[-1][-1] == "Rui" and all(r[-1] == "solo" for r in rows[:-1])
    for f in ("G849", "G858", "G853", "G865", "G1902", "G1903", "G1906", "G1907"):
        assert f"var {f} = true" in log
    for f in ("G1901", "G1904", "G1905"):
        assert f"var {f} = false" in log


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
