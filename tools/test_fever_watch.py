"""Python 3.11 unit tests. Live routes: --engine leave, stay, resume, late.

Run stay and resume separately so a new engine loads the mid-shift save.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
import uuid

import fever_watch as watch
from test_temple_hospital import run, PROJECT, ROOT

CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G630,G651,G650=5,G652,G653,G654,G655,G658,G1227=81"
OFFER = ["wait 1000", CHECK, "goto 28 20 9000", "untilmap M289 9000", "wait 950", CHECK]


def walk(cmds):
    for cmd in cmds:
        yield cmd
        for branch in cmd.get("cmdblocks", []):
            yield from walk(branch)


class FeverWatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps = {mid: maps[mid] for mid in ("M289", "M290")}
        cls.council = maps["M519"]["event"]["#17#"]
        cls.kuzushi = maps["M295"]["event"]["#3#"]
        cls.gvars = json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_partial_regeneration(self):
        import gen_maps
        import temple_hospital
        baseline = {m: gen_maps.make(m)[1].ev for m in self.maps}
        for pick in range(4):
            maps = deepcopy(self.maps)
            for i, m in enumerate(maps):
                if pick & (1 << i):
                    maps[m]["event"] = deepcopy(baseline[m])
            watch.apply(maps, self.gvars)
            snapshot = deepcopy(maps)
            watch.apply(maps, self.gvars)
            self.assertEqual(snapshot, maps)
            if not pick:
                self.assertEqual(maps, self.maps)
            for mid, slots in (("M289", (4,206,207)), ("M290", (6,215,216,217,218))):
                for slot in slots:
                    event = f"#{slot}#"
                    self.assertEqual(maps[mid]["event"][event], self.maps[mid]["event"][event])
        for name in watch.FLAGS:
            self.assertIs(self.gvars[name]["defval"], False)
        self.assertFalse(set(temple_hospital.FLAGS) & set(watch.FLAGS))

    def test_offer_and_both_outcomes(self):
        road = self.maps["M289"]["event"]
        ward = self.maps["M290"]["event"]
        pg = road["#4#"]["page"][1]
        self.assertEqual(pg["reqs"], [watch.flag("G650",5,">="), watch.flag("G660",False), watch.flag("G1995",False)])
        self.assertEqual(road["#206#"]["mdlid"], ward["#6#"]["mdlid"])
        self.assertEqual(ward["#217#"]["mdlid"], ward["#6#"]["mdlid"])
        stay, go = pg["cmdblock"][-1]["cmdblocks"]
        self.assertEqual(go[-3:], watch.council())
        self.assertNotIn("G661", str(go))
        self.assertEqual(go[0]["name"], "Isawa Haruki")
        self.assertIn(watch.obj(283),stay)
        self.assertNotIn(watch.treat(), stay)
        for event, n in ((road["#207#"],284), (ward["#216#"],285)):
            branch = list(walk(event["page"][0]["cmdblock"]))
            self.assertEqual(branch.count(watch.treat()),1)
            self.assertEqual(branch.count(watch.obj(n)),1)
            self.assertNotIn("G661",str(branch))
            self.assertTrue(all(not c["cmdblocks"][1] for c in branch if c["cmd"]=="cmd_choices"))
        finish = ward["#217#"]["page"][0]
        self.assertIn(watch.flag("G660", False), finish["reqs"])
        close = list(walk(finish["cmdblock"]))
        for c in watch.close_day():
            self.assertEqual(close.count(c),1)
        self.assertNotIn(watch.treat(),close)
        self.assertIn(watch.flag("G660"), self.council["page"][1]["reqs"])
        self.assertIn("G661", str(self.kuzushi))
        self.assertEqual(ward["#215#"]["page"][0]["reqs"], [watch.flag("G674"),watch.flag("G1996",False)])

    def test_marker_and_objectives(self):
        marker = (PROJECT/"plugin/rokugan/RokuganMarker.sk").read_text(encoding="utf8")
        self.assertIn(watch.MARKER,marker)
        self.assertLess(marker.index("JOURNAL_QUESTS"), marker.index(watch.MARKER))
        self.assertEqual(self.council["pos"][::2], [52,48])
        for path in (ROOT/"tools/_objectives.json",PROJECT/"plugin/rokugan/RokuganObjectives.sk"):
            data = path.read_bytes()
            self.assertNotIn(b"\n", data.replace(b"\r\n", b""))
            for step in watch.OBJECTIVES:
                self.assertEqual(data.count(step.encode()),1)


def leave():
    steps = OFFER + ["goto 1 20 15000", "untilmap M288 12000", "wait 1100", CHECK]
    log, rows = run("leave", "M289", 40, 20, steps, "1", FLAGS)
    assert rows[0][4:7] == ["M289", "14.5", "10.0"]
    assert len(rows) == 3 and rows[-1][0] == "M288"
    assert all(r[1:7] == ["5", "240", "000010", "M519", "26.0", "24.0"] for r in rows[1:])
    assert "Every hour I stay" in log and "Another day of treatments" not in log


def stay():
    import playbot
    path = Path("tmp") / ("vigil_" + uuid.uuid4().hex + ".bin")
    steps = OFFER + [
        "goto 79 20 16000", "wait 500", "shot ward_stay_well", "talkto 79 23", "wait 900", CHECK,
        "goto 70 20 5000", "goto 79 20 5500", "talkto 79 23", "until G1996 12000", "wait 750", CHECK,
        "goto 89 20 7000", "goto 89 24 7000", "untilmap M290 12000", "wait 1200",
        "shot ward_stay_bed", "goto 13 15 6000", "talkto 13 18", "wait 1100", CHECK,
        "goto 7 12 8000", "untilmap M289 10000", "wait 900", CHECK,
    ]
    log, rows = run("stay", "M289", 40, 20, steps, "0,1,0,1", FLAGS, ["watchstate "+path.as_posix()])
    assert "[WATCH] saved second patient" in log
    assert [r[0] for r in rows] == ["M289"]*4+["M290", "M289"]
    assert all(r[1:7] == ["5", "283", "100000", "M289", "39.5", "11.5"] for r in rows[1:3])
    assert "207" in rows[2][8:]  # The patient streams in when the player reaches the well.
    assert all(r[1:7] == ["6", "284", "110000", "M290", "6.5", "9.0"] and float(r[7])<1. for r in rows[3:])
    assert "216" in rows[-2][8:] and "207" not in rows[-1][8:]
    src = Path(playbot.TOOL)/path
    (ROOT/"_art/preview/bot/ward_stay/state.bin").write_bytes(src.read_bytes())
    src.unlink()


BED = ["goto 13 15 7000", "talkto 13 18", "until G1997 11500", "wait 1200", CHECK]
# Approach from the aisle. Walking to the tile directly in front of the elder
# puts the two models on top of each other in the ward camera.
ELDER = ["goto 10 14 6500", "talkto 14 13", "until G660 12500", "untilmap M290 11000",
         "wait 1050", CHECK, "shot ward_finish_day", "talkto 14 13", "wait 950", CHECK]


def finish(log, rows):
    assert rows[-3][1:7] == ["7", "285", "111000", "M290", "7.0", "6.5"]
    assert {"217", "218"}.issubset(rows[-3][8:]) and "6" not in rows[-3][8:]
    assert all(r[1:7] == ["7", "240", "111011", "M519", "26.0", "24.0"] for r in rows[-2:])
    assert log.count("Another day of treatments") == 1


def resume():
    import playbot
    payload = (ROOT/"_art/preview/bot/ward_stay/state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot = next(n for n in range(90, 97) if not (saves/f"save{n:03d}.bin").exists())
    dest = saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        steps = ["untilmap M290 26000", "wait 2350", CHECK,
                 "goto 7 12 7000", "untilmap M289 12000", "wait 1000", CHECK,
                 "goto 89 20 6000", "goto 89 24 6000", "untilmap M290 12000", "wait 1050", CHECK]
        log, rows = run("finish", "M903", 17, 11, steps+BED+ELDER, "0,0,0,0", "G000",
                        [f"loadsave {slot}"], pinned=True)
        assert "LOADSAVE done on M290" in log
        assert [r[0] for r in rows[:3]] == ["M290", "M289", "M290"]
        assert all(r[1:7] == ["6", "284", "110000", "M290", "6.5", "9.0"] for r in rows[:3])
        assert 12. <= float(rows[-3][7]) < 13.
        assert 24. <= float(rows[-2][7]) < 25.
        finish(log, rows)
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


def late():
    log, rows = run("late", "M290", 7, 14, ["wait 1000", CHECK]+BED+ELDER, "0,0",
                    FLAGS.replace("G650=5","G650=6").replace("G1227=81","G1227=284")+",G1995,G1996,G674",
                    ["watchlate"])
    assert "Wait until" not in log
    assert all(26. <= float(r[7]) < 27. for r in rows)
    finish(log, rows)


if __name__ == "__main__":
    if "--engine" in sys.argv:
        {c.__name__: c for c in (leave, stay, resume, late)}[sys.argv[-1]]()
    else:
        unittest.main()
