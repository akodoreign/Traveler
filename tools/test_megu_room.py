"""python -E tools/test_megu_room.py [--engine]"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import megu_room

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


class MeguTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.maps = {mid: maps[mid] for mid in ("M349", "M354", "M478")}
        cls.flags = json.loads((PROJECT / "data/gvar.json").read_bytes())

    def test_rebuild(self):
        import gen_maps
        for fresh in (False, True):
            m = deepcopy(self.maps)
            if fresh:
                m["M349"]["event"] = gen_maps.make("M349")[1].ev
                del m["M478"]
            megu_room.apply(m, self.flags)
            once = deepcopy(m)
            megu_room.apply(m, self.flags)
            self.assertEqual(once, m)
            self.assertEqual(m["M478"]["name"], megu_room.TITLE)
            for key in megu_room.FLAGS:
                self.assertIs(self.flags[key]["defval"], False)

    def test_investigation(self):
        town, room = [self.maps[k]["event"] for k in ("M349", "M478")]
        first, paid, done = town["#7#"]["page"]
        self.assertIn("No coin, no room", str(first))
        self.assertEqual(str(first).count("cmd_moneyop"), 1)
        self.assertNotIn("cmd_moneyop", str([paid, done, room]))
        self.assertEqual(paid["reqs"], [megu_room.flag("G1950")])
        self.assertEqual(done["reqs"], [megu_room.flag("G843")])
        self.assertIn("M478", str(town["#190#"]))
        self.assertIn("M349", str(room["#1#"]))
        self.assertEqual(room["#3#"]["page"][0]["reqs"],
                         [megu_room.flag("G1952"), megu_room.flag("G843", False)])
        self.assertIn("G1952", str(room["#2#"]))
        self.assertNotIn("G1227", str(room))
        self.assertNotIn("G1244", str(room))

    def test_assets_and_directions(self):
        env = PROJECT / "resource/native_environment"
        room = json.loads((env / "rows/M478.json").read_bytes())
        for key in [room["terrain"], *(v[0] for v in room["placements"])]:
            self.assertTrue((env / f"{key}.pm").exists(), key)
        self.assertTrue((env / "shutai_circle.mdl").read_bytes().startswith(b"SMDL"))
        bw = PROJECT / "data/mapdata"
        self.assertEqual((bw / "M478.bw").read_bytes(), (bw / "M354.bw").read_bytes())
        plugin = PROJECT / "plugin/rokugan"
        self.assertIn(megu_room.MARKER, (plugin / "RokuganMarker.sk").read_text(encoding="utf8"))
        data = (plugin / "RokuganMarkerData.sk").read_text(encoding="utf8")
        for key in ('M478 = ["M349"]', 'M478 = "P105"', '["M349>M478"]'):
            self.assertIn(key, data)


def engine():
    import playbot
    name = "megu_sake"
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))

    def visit(mid, x, z, tx, tz, flag="", dest="", tag=""):
        run = [f"warp {mid} {x} {z}", "wait 700", f"talkto {tx} {tz}"]
        if flag:
            run += [f"until {flag} 11000"]
        if dest:
            run += [f"untilmap {dest} 9500"]
        return run + ["wait 1200", check, f"shot {name}_{tag or flag or dest}"]

    steps = ["wait 1200", check, f"shot {name}_start"]
    steps += visit("M349", 96, 22, 96, 25, tag="decline")
    steps += visit("M349", 96, 22, 96, 25, tag="poor")
    steps += visit("M349", 96, 22, 96, 25, "G1950")
    steps += visit("M349", 101, 22, 101, 25, "G1951", "M478")
    steps += visit("M478", 13, 13, 13, 16, "G1952")
    steps += visit("M478", 7, 15, 7, 12, dest="M349")
    steps += visit("M349", 96, 22, 96, 25, tag="again")
    steps += visit("M349", 101, 22, 101, 25, dest="M478", tag="resume")
    steps += visit("M478", 21, 16, 21, 19, "G843")
    steps += visit("M478", 7, 15, 7, 12, dest="M349", tag="outside")
    steps += visit("M349", 96, 22, 96, 25, tag="done")
    steps += ["vars G843 G1950 G1951 G1952", "wait 800"]
    _, late = playbot.launch(name, "M349", 96, 22, steps, vars_="G840,G842,G869",
                             choice="1,0,0,0,0,0,0,0,0", lead="P105", lv="6",
                             extra=["clock 11"], hidden=True, quiet=True, secs=195)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[MEGU\] (.*)", log)]
    print(*rows, sep="\n")
    assert not late and "BOT finished" in log and "NOT set" not in log and "NOT reached" not in log
    assert "No coin, no room." in log and "CHOICE 1: Leave." in log
    assert log.count("A dingy room upstairs.") == 1 and "It's a very clean room." in log
    assert "MSG Shosuro Mitsue: Lines. Circles." in log
    assert all(f"var {key} = true" in log for key in ["G843", *megu_room.FLAGS])
    amount = int(rows[0][1])
    assert [int(r[1]) for r in rows] == [amount, amount, 19] + [amount - 20] * 9
    assert len({r[-1] for r in rows}) == 1
    assert [r[2] for r in rows] == ["M351"] * 3 + ["M349", "M478", "M478", "M349", "M349",
                                                 "M478", "M478", "M351", "M351"]
    assert rows[4][3] == "6.5" and rows[5][3] == rows[8][3] == "10.5" and rows[9][3] == "3.5"


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
