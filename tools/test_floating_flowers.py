"""python -E tools/test_floating_flowers.py [--engine [--legacy]]"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import floating_flowers as ff

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


class FloatingFlowers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.maps = {k: maps[k] for k in ("M354", "M424", "M425", "M479", "M496")}
        cls.flags = json.loads((PROJECT / "data/gvar.json").read_bytes())

    def test_rebuild_both_and_each_parent(self):
        import gen_maps
        fresh = {k: gen_maps.make(k)[1].ev for k in ("M424", "M425")}
        for rebuild in ((), ("M424",), ("M425",), tuple(fresh)):
            m = deepcopy(self.maps)
            if "M424" in rebuild:
                del m["M479"], m["M496"]
            for k in rebuild:
                m[k]["event"] = deepcopy(fresh[k])
            before = deepcopy(m)
            ff.apply(m, self.flags)
            once = deepcopy(m)
            ff.apply(m, self.flags)
            self.assertEqual(m, once)
            if not rebuild:
                self.assertEqual(before, once)
            self.assertEqual(m["M424"]["event"]["#7#"]["page"][0],
                             before["M424"]["event"]["#7#"]["page"][0])
            self.assertEqual(m["M424"]["event"]["#7#"]["page"][-1],
                             before["M424"]["event"]["#7#"]["page"][-1])
            for key in ff.FLAGS:
                self.assertIs(self.flags[key]["defval"], False)

    def test_search_progress_and_old_saves(self):
        town, den, room, office = (self.maps[k]["event"] for k in ("M424", "M425", "M479", "M496"))
        first, second, resume, complete = town["#7#"]["page"]
        self.assertTrue(all(key in str(first) for key in ("G1069", "G1070", "G1083", "G1068")))
        self.assertEqual(second["reqs"], [ff.flag("G1068")])
        self.assertEqual(resume["reqs"], [ff.flag("G1960")])
        self.assertEqual(complete["reqs"], [ff.flag("G1071")])
        self.assertNotIn("cmd_hpmp", str(resume))
        self.assertNotIn("M425", str(town))
        self.assertIn("M686", str(town["#107#"]))
        self.assertEqual(room["#3#"]["page"][0]["reqs"], [ff.flag("G1961"), ff.flag("G1962", False)])
        self.assertIn("G1088", str(office["#2#"]))
        self.assertEqual(office["#3#"]["page"][1]["reqs"], [ff.flag("G1964"), ff.flag("G1071", False)])
        repeat = office["#6#"]["page"][0]
        self.assertEqual(repeat["reqs"], [ff.flag("G1071")])
        self.assertIn("M425", str(repeat))
        self.assertNotIn("G232", str([resume, room, office]))
        self.assertIn("M496", str(den["#2#"]))
        self.assertEqual(den["#190#"]["mdlid"], den["#4#"]["mdlid"])
        self.assertEqual(den["#4#"]["reqs0"][-1], ff.flag("G1093"))
        self.assertIn(ff.flag("G1093", False), den["#190#"]["page"][0]["reqs"])
        self.assertIn("sceneWalk(190,", str(den["#3#"]))

    def test_repeat_lines_follow_the_same_availability_as_the_first_line(self):
        from itertools import product
        town = self.maps["M424"]["event"]
        for key, clue, flags, visible in (
            ("#8#", "G1085", ("G1965",), lambda away: not away),
            ("#19#", "G1083", ("G1067", "G1068"), lambda met, night: met and not night),
        ):
            e = town[key]
            for bits in product((False, True), repeat=1+len(flags)):
                state = dict(zip((clue,)+flags,bits))
                picked = next((i for i in (1, 0) if all(
                    q["op"] == "==" and state[q["lvar"]] == q["rvar"]
                    for q in e["page"][i]["reqs"] or e["reqs0"])), None)
                self.assertEqual(picked, int(bits[0]) if visible(*bits[1:]) else None)
        legacy = deepcopy(self.maps)
        for key in ("#8#", "#19#"):
            legacy["M424"]["event"][key]["page"][1]["reqs"] = town[key]["page"][1]["reqs"][:1]
        ff.town_and_rooms(legacy)
        self.assertEqual(legacy, self.maps)

    def test_rooms_and_markers(self):
        import cave_mouths
        env, bw = PROJECT / "resource/native_environment", PROJECT / "data/mapdata"
        for mid in ff.ROOMS:
            row = json.loads((env / "rows" / (mid + ".json")).read_bytes())
            for name in [row["terrain"], *(p[0] for p in row["placements"])]:
                self.assertTrue(cave_mouths.read(name + ".pm"), name)
            self.assertEqual((bw / (mid + ".bw")).read_bytes(), (bw / "M354.bw").read_bytes())
        for key in ("guest", "street"):
            self.assertTrue(cave_mouths.read(f"flowers_{key}_prints.mdl").startswith(b"SMDL"))
        plugin = PROJECT / "plugin/rokugan"
        self.assertIn(ff.MARKER, (plugin / "RokuganMarker.sk").read_text(encoding="utf8"))
        data = (plugin / "RokuganMarkerData.sk").read_text(encoding="utf8")
        for key in ('M479 = ["M424"]', 'M496 = ["M424", "M425"]', 'M479 = "P107"', 'M496 = "P107"',
                    '["M424>M479"]', '["M496>M425"]'):
            self.assertIn(key, data)
        self.assertNotIn('["M424>M425"]', data)
        self.assertNotIn('["M424", 41.5, 12.5, [["G1069"', data)
        self.assertEqual(json.loads((ROOT / "tools/_objectives.json").read_bytes())[265:270],
                         list(ff.OBJECTIVES))


def engine(legacy=False):
    import playbot
    name = "flowers_return" if legacy else "flowers_night"
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    steps = ["wait 1400", check]

    def visit(px, pz, tx, tz, tag, cond="", mid=""):
        steps.extend([f"goto {px} {pz} 10000", "wait 360", f"talkto {tx} {tz}"])
        if mid:
            steps.append(f"untilmap {mid} 14000")
        if cond:
            steps.append(f"until {cond} 11500")
        steps.extend(["wait 1250", check, f"shot {name}_{tag}"])

    flags = "G1066,G1067,G1068,"
    if legacy:
        flags += "G1070,G1071,G1093,G1227=156"
        choices = "0,0,0,0,0"
    else:
        flags += "G1069,G232=15"
        choices = "0,1,0,0,0,0,0,0,0,0,0,0"
        visit(83, 22, 83, 25, "decline")
        visit(83, 22, 83, 25, "wake", "G1966", "M479")
        visit(22, 18, 22, 21, "bed", "G1961")
        visit(11, 17, 11, 14, "prints", "G1962")
        visit(8, 15, 8, 12, "trail", mid="M424")
    visit(35, 24, 35, 27, "table", mid="M496")
    if not legacy:
        visit(19, 14, 19, 17, "hatch", "G1964")
    visit(19, 14, 19, 17, "den", "G1093", "M425")
    visit(33, 19, 30, 19, "return", mid="M496")
    visit(8, 15, 8, 12, "street", mid="M424")
    steps += ["vars G1960 G1961 G1962 G1963 G1964 G1965 G1966 G1967 G1069 G1070 G1071 G1093", "wait 750"]
    _, late = playbot.launch(name, "M424", 35 if legacy else 83, 24 if legacy else 22, steps, vars_=flags,
                             choice=choices, lead="P107", lv="27", extra=["clock 1" if legacy else "clock 12"],
                             hidden=True, quiet=True, secs=220)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[FLOWERS\] (.*)", log)]
    print(*rows, sep="\n")
    assert not late and "BOT finished" in log and "NOT set" not in log and "NOT reached" not in log
    assert "missing scene actor" not in log
    assert "BOT STUCK" not in log and "var G1965 = false" in log
    assert all("var " + key + " = true" in log for key in ("G1071", "G1093"))
    assert [row[0] for row in rows[-4:]] == ["M496", "M425", "M496", "M424"]
    assert [row[4] for row in rows[-3:]] == ["M426", "M496", "M426"]
    assert rows[-4][8] == rows[-2][8] == "1.00"
    if legacy:
        assert all(row[1:4] == ["0", "1", "156"] for row in rows)
        assert all(f"var {key} = false" in log for key in ff.FLAGS)
        assert "var G1070 = true" in log and "var G1069 = false" in log
        assert "The loose mat." in log and "[JINNAI]" not in log
    else:
        assert [int(row[3]) for row in rows] == [0, 0, 266, 267, 268, 268, 269, 270, 156, 156, 156]
        assert [row[5:7] for row in rows[2:7]] == [["11.0", "10.5"], ["5.5", "7.0"], ["4.0", "6.0"],
                                                      ["17.5", "13.5"], ["9.5", "8.5"]]
        assert [row[7] for row in rows] == ["15"] * 2 + ["0"] * 9
        assert [row[1:3] for row in rows] == [["0", "12"]] * 2 + [["0", "22"]] * 9
        assert rows[5][8] == "1.00" and rows[6][8] == "0.00" and rows[-1][8] == "-1.00"
        assert "CHOICE 1: Come back later." in log and "var G1069 = true" in log
        assert all(f"var {key} = true" in log for key in ff.FLAGS if key != "G1965")
        seen = [float(v) for v in re.findall(r"\[JINNAI\] ([\d.]+)", log)]
        assert len(seen) == 3 and seen[0] < seen[1] < seen[2]


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine("--legacy" in sys.argv)
    else:
        unittest.main()
