"""python -E tools/test_willow_teahouse.py [--engine [--resume]]"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import willow_teahouse as willow

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


def walk(value):
    if isinstance(value, list):
        for v in value:
            yield from walk(v)
    elif isinstance(value, dict):
        if value.get("cmd"):
            yield value
        for v in value.values():
            yield from walk(v)


class Teahouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.maps = {k: maps[k] for k in ("M354", "M586", "M588", "M497")}
        cls.flags = json.loads((PROJECT / "data/gvar.json").read_bytes())

    def test_rebuild_and_other_memory(self):
        import gen_maps
        for fresh in (False, True):
            m = deepcopy(self.maps)
            if fresh:
                m["M588"]["event"] = gen_maps.make("M588")[1].ev
                del m["M497"]
            source = deepcopy(m)
            willow.apply(m, self.flags)
            once = deepcopy(m)
            willow.apply(m, self.flags)
            self.assertEqual(once, m)
            if not fresh:
                self.assertEqual(once, source)
            self.assertEqual(m["M586"], source["M586"])
            for key, v in source["M588"]["event"].items():
                if key not in ("#8#", "#9#", "#10#"):
                    self.assertEqual(m["M588"]["event"][key], v, key)
            self.assertIn("G1667", str(m["M588"]["event"]["#12#"]))
            self.assertIn("G1970", str(m["M588"]["event"]["#10#"]))
            self.assertIn("G1227", str(m["M588"]["event"]["#194#"]))

    def test_rewards_and_interrupted_visits(self):
        garden = self.maps["M588"]["event"]
        events = self.maps["M497"]["event"]
        self.assertIn("M497", str(garden["#190#"]))
        self.assertIn("M588", str(events["#1#"]))
        self.assertIn(willow.flag("G1971", False), garden["#8#"]["reqs0"])
        self.assertIn(willow.flag("G838", False), events["#2#"]["page"][-1]["reqs"])
        parcel = events["#5#"]["page"][0]
        self.assertEqual(parcel["reqs"], [willow.flag("G1975"), willow.flag("G838", False)])
        checks = [c for c in walk(parcel) if c["cmd"] == "cmd_if"]
        self.assertEqual([c["reqs"] for c in checks], [[willow.flag("G833", n, ">=")] for n in (1, 2, 3)])
        for count in range(4):
            items = [(c["itemid"], c["num"]) for test in checks if count >= test["reqs"][0]["rvar"]
                     for c in walk(test["cmdblocks"][0]) if c["cmd"] == "cmd_itemop"]
            self.assertEqual(items, [("I018", 2), ("I198", 2), ("W145", 1)][:count])
        self.assertEqual(sum(c["cmd"] == "cmd_itemop" for c in walk(events)), 3)
        self.assertEqual(events["#6#"]["page"][1]["reqs"], [willow.flag("G838"), willow.flag("G1976", False)])
        self.assertEqual(events["#7#"]["page"][0]["reqs"], [willow.flag("G1976"), willow.flag("G1977", False)])
        self.assertIn(willow.flag("G1978"), garden["#191#"]["reqs0"])
        self.assertIn(willow.flag("G1979"), garden["#194#"]["page"][0]["reqs"])
        self.assertNotIn("G839", str([c for c in walk(events) if c["cmd"] == "cmd_compute"]))
        self.assertIn(willow.setv("G839"), list(walk(garden["#194#"])))
        self.assertIn("M347", str(garden["#194#"]))
        self.assertNotIn("G1398", str(events))

    def test_room_props_and_navigation(self):
        import cave_mouths
        env, bw = PROJECT / "resource/native_environment", PROJECT / "data/mapdata"
        data = json.loads((env / "rows/M497.json").read_bytes())
        for key in [data["terrain"], *(v[0] for v in data["placements"]), "willow_papers", "willow_parcel"]:
            self.assertTrue(cave_mouths.read(key + ".pm"), key)
            self.assertTrue(cave_mouths.read(key + ".mdl").startswith(b"SMDL"), key)
        self.assertEqual((bw / "M497.bw").read_bytes(), (bw / "M354.bw").read_bytes())
        plugin = PROJECT / "plugin/rokugan"
        self.assertIn(willow.MARKER, (plugin / "RokuganMarker.sk").read_text(encoding="utf8"))
        markers = (plugin / "RokuganMarkerData.sk").read_text(encoding="utf8")
        for s in ('M497 = ["M588"]', 'M497 = "P105"', '["M588>M497"]', '["M588>M347"] = [[["G1978"'):
            self.assertIn(s, markers)
        self.assertEqual(json.loads((ROOT / "tools/_objectives.json").read_bytes())[270:282],
                         list(willow.OBJECTIVES))


def engine(resume=False):
    import playbot
    name = "willow_resume" if resume else "willow_orders"
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    steps = ["until G1970 12500", "wait 850", check, f"shot {name}_pond"]

    def visit(x, z, tx, tz, tag, flag="", mid="", answer=0):
        steps.extend([f"goto {x} {z} 13000", "wait 260", f"answer {answer}", f"talkto {tx} {tz}"])
        if mid:
            steps.append(f"untilmap {mid} 12000")
        if flag:
            steps.append(f"until {flag} 9000")
        steps.extend(["wait 1150", check, f"shot {name}_{tag}"])

    if not resume:
        visit(101, 53, 101, 56, "decline", answer=1)
    visit(101, 53, 101, 56, "inside", "G1971", "M497")
    visit(15, 14, 15, 17, "orders", "G1972")
    visit(21, 17, 21, 20, "map", "G1973")
    visit(19, 17, 19, 20, "papers", "G1974")
    visit(15, 14, 15, 17, "dreams", "G1975")
    if not resume:
        # Interrupt the handoff before taking anything. The parcel, clock
        # and cue must survive a real door round trip.
        visit(8, 15, 8, 12, "break", mid="M588")
        visit(101, 53, 101, 56, "back", mid="M497")
        visit(15, 15, 15, 18, "parcel", "G838")
    visit(24, 19, 24, 16, "servant", "G1976")
    visit(24, 16, 24, 13, "face", "G1977")
    visit(11, 18, 11, 15, "tray", "G1978")
    visit(8, 15, 8, 12, "garden", mid="M588")
    visit(108, 24, 108, 21, "guard", "G1979")
    visit(109, 10, 109, 7, "town", "G839", "M347")
    steps.extend(["vars G837 G838 G839 G1398 G1970 G1971 G1972 G1973 G1974 G1975 G1976 G1977 G1978 G1979",
                  "wait 780"])
    flags = "G831,G832,G834,G835,G836,G837," + ("G1398=7" if resume else "G833=3")
    _, late = playbot.launch(name, "M586" if resume else "M588", 50 if resume else 101, 13 if resume else 52,
                             steps, vars_=flags, lead="P105", lv="12", choice="0", hidden=True, quiet=True,
                             extra=["clock 19" if resume else "clock 13"], secs=260)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[WILLOW\] (.*)", log)]
    print(*rows, sep="\n")
    assert not late and "BOT finished" in log and "NOT set" not in log and "NOT reached" not in log
    assert "missing scene actor" not in log and "Exception in thread" not in log
    assert "BOT STUCK" not in log and "var G1398 = 0" in log
    for key in ("G837", "G838", "G839", *willow.FLAGS):
        assert f"var {key} = true" in log
    objectives = ([271, 272, 273, 274, 275] if resume else [271, 271, 272, 273, 274, 275, 276, 276, 276])
    objectives += [277, 278, 279, 280, 281, 282, 229]
    assert [int(r[3]) for r in rows] == objectives
    assert [r[10] for r in rows[-5:]] == ["maid"] * 5
    assert [r[11] for r in rows[-5:]] == ["0", "1", "1", "1", "0"]
    assert [r[4:7] for r in rows[-3:]] == [["M588", "54.0", "10.5"], ["M588", "54.5", "3.5"],
                                           ["M348", "21.0", "9.0"]]
    assert rows[-1][0] == "M347" and all(r[13] == "0" for r in rows)
    assert log.count("MSG Shosuro Norie: Orders.") == 1
    assert log.count("MSG Guard: Evening, girl.") == 1
    assert "Evening, sir. Mind the step." in log
    if resume:
        assert all(r[1:3] == ["0", "19"] and r[7:10] == ["0", "0", "0"] for r in rows)
        assert "For your trouble." not in log
    else:
        assert [r[2] for r in rows] == ["13", "13"] + ["18"] * (len(rows)-2)
        assert all(r[7:10] == ["0", "0", "0"] for r in rows[:-7])
        assert all(r[7:10] == ["2", "2", "1"] for r in rows[-7:])
        assert rows[6][12] == rows[8][12] == "1.00"
        assert log.count("MSG : Got Norie's Kozuka.") == 1


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine("--resume" in sys.argv)
    else:
        unittest.main()
