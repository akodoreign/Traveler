"""python -E tools/test_dreaming_carp.py [--engine [--solo]]
Run each engine case in a separate command. This game allows one instance per engine folder.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import dreaming_carp as carp

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


class DreamingCarpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = {"M354": json.loads((PROJECT / "data/map.json").read_bytes())["M354"]}
        cls.flags = json.loads((PROJECT / "data/gvar.json").read_bytes())

    def test_single_rebuild(self):
        import gen_maps
        for events in (gen_maps.make("M354")[1].ev, self.maps["M354"]["event"]):
            maps = {"M354": {"event": deepcopy(events)}}
            carp.apply(maps, self.flags)
            once = deepcopy(maps)
            carp.apply(maps, self.flags)
            self.assertEqual(maps, once)
            self.assertEqual(str(maps).count("'itemid': 'I195'"), 1)
            self.assertEqual(str(maps).count("'itemid': 'I196'"), 1)
            self.assertIn("P136", str(maps))
        for name in carp.FLAGS:
            self.assertIs(self.flags[name]["defval"], False)

    def test_table_and_pillow(self):
        ev = self.maps["M354"]["event"]
        self.assertEqual(ev["#4#"]["mdlid"], "EP630")
        self.assertEqual(ev["#194#"]["mdlid"], "EP675")
        self.assertNotIn("EP631", str(ev))  # Rui follows the party.
        self.assertIn("G865", str(ev["#191#"]))
        self.assertIn("G865", str(ev["#196#"]))
        self.assertEqual(ev["#196#"]["mdlid"], "EP630")
        self.assertEqual(ev["#1#"]["dest"]["mapid"], "M351")
        self.assertNotIn("Dawn at the Dreaming Carp. The box", str(ev))
        self.assertNotIn("iron. She wakes.", str(ev))
        for part in ("chest", "lid"):
            file = PROJECT / "resource/native_environment" / f"kudo_iron_{part}.pm"
            self.assertIn(f"hoshi_storehouse_{part}.mdl", file.read_text(encoding="utf8"))
        plugin = PROJECT / "plugin/rokugan"
        self.assertIn(carp.MARKER, (plugin / "RokuganMarker.sk").read_text(encoding="utf8"))
        goals = json.loads((ROOT / "tools/_objectives.json").read_bytes())
        self.assertEqual(goals[259:265], list(carp.OBJECTIVES))

    def test_reload_at_each_boundary(self):
        ev = self.maps["M354"]["event"]

        def live(state):
            # Save round trip. An omitted switch in a pre-expansion save is false.
            state = json.loads(json.dumps(state))
            return [eid for eid in (5, 191, 192, 193, 196) for page in ev[f"#{eid}#"]["page"]
                    if page["trigger"] and all(state.get(r["lvar"], False) == r["rvar"] for r in page["reqs"])]

        self.assertEqual(live({}), [])
        self.assertEqual(live({"G859": True, "G877": True, "G861": True}), [])
        state = {"G859": True}
        for step, actor in [(0,5), (1,191), (2,192), (3,192), (5,193), (6,191), (7,196)]:
            self.assertEqual(live(state), [actor])
            state[f"G194{step}"] = True
        self.assertEqual(live(state), [])
        state.update(G877=True, G861=True)
        self.assertEqual(live(state), [])


def engine(cases=(False,)):
    import playbot
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    for solo in cases:
        name = "carp_solo" if solo else "carp_full"

        def visit(x, z, bx, bz, done=None, shot=None):
            run = [f"warp M354 {x} {z}", "wait 700", f"talkto {bx} {bz}"]
            if shot:
                run += ["wait 950", f"shot {name}_{shot}"]
            return run + ([f"until {done} 11500"] if done else ["wait 1200"]) + [
                "wait 1350", check, f"shot {name}_end{done}"]

        flags = "G845,G848,G849,G853,G854,G855,G856,G859,G876"
        if solo:
            # Reopen the inn after tea at 01:00. The DN_SCENES hook must not
            # send Mitsue ahead another day. Leave while the lid is open.
            flags += ",G1940,G1941,G1227=261"
            steps = ["wait 1100", check]
        else:
            flags += ",G865"
            steps = ["until G1940 8000", "wait 1200", check, f"shot {name}_start"]
            steps += visit(17, 15, 17, 18)
            steps += visit(17, 15, 17, 18, "G1941", "tea")
        steps += visit(23, 18, 23, 21, "G1942", "dream")
        if solo:
            steps += ["warp M351 34 19", "untilmap M351 9000", "wait 700",
                      "warp M354 23 18", "untilmap M354 9000", "wait 1200", check]
        steps += visit(23, 18, 23, 21, "G1943", "close")
        steps += visit(12, 13, 9, 13, "G1945", "courier")
        steps += visit(17, 15, 17, 18, "G1946", "read")
        steps += visit(12, 13, 9, 13, "G861", "farewell")
        steps += visit(17, 15, 17, 18)  # No second delivery or reward.
        steps += ["vars G859 G860 G861 G865 G877 G1941 G1942 G1943 G1944 G1945 G1946 G1947", "wait 800"]
        _, late = playbot.launch(name, "M354", 23, 18, steps, vars_=flags,
                                 choice="0,0,0" if solo else "1,0,0,0,0,0", lead="P105", lv="18",
                                 party="P105" if solo else "P105,P136", extra=["clock 1" if solo else "clock 12"],
                                 hidden=True, quiet=True, secs=185)
        log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
        rows = [line.split() for line in re.findall(r"\[CARP\] (.*)", log)]
        print(*rows, sep="\n")
        assert not late and "BOT finished" in log and "NOT set" not in log and "missing scene actor" not in log
        expected = ([261, 262, 262] if solo else [260, 260, 261, 262]) + [263, 264, 265, 110, 110]
        assert [int(row[3]) for row in rows] == expected
        assert all(row[7] == ("1.40" if row[3] == "262" else "0.00") for row in rows)
        assert all(row[8] == ("solo" if solo or row[3] == "110" else "Rui") for row in rows)
        assert [r[4] for r in rows[-2:]] == ["M359", "M359"]
        assert [r[-2:] for r in rows[-3:]] == [["1", "1"]] * 3
        assert all(r[-2:] == ["0", "0"] for r in rows[:-3])
        assert log.count("MSG : Got The Iron Box.") == 1
        assert ("MSG Yoritomo Rui:" in log) != solo
        assert "var G1944 = false" in log and "var G877 = true" in log and "var G860 = true" in log
        times = [(int(r[1]), int(r[2])) for r in rows]
        assert times == ([(0,1)] * 4 + [(0,6)] * 4 if solo else
                         [(0,12), (0,12), (1,6), (1,22), (1,22)] + [(2,6)] * 4)
        if not solo:
            assert "CHOICE 1: Come back later." in log


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine(("--solo" in sys.argv,))
    else:
        unittest.main()
