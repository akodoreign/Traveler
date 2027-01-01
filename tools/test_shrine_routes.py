"""Check all four departures and the actual room graph. --engine reads the live journal."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import re
import sys
import unittest

import orochi_return
from pack_voices import key
import shrine_routes as routes
import storm_witness
import hiruma_trail


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
HINTS = {
    "M457": "Shinomen gate", "M458": "waymarker", "M460": "thorns",
    "M461": "wall towers", "M462": "war room", "M184": "east",
    "M185": "lord's hall", "M186": "keep", "M463": "Okura",
    **{f"M{i}": "scout's chant" for i in (459, 465, 466, 467, 468, 469)},
}


def walk(commands):
    for c in commands:
        yield c
        for block in c.get("cmdblocks", []):
            yield from walk(block)


class ShrineRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())
        for mid in hiruma_trail.BEATS:
            cls.maps[mid] = hiruma_trail.original(cls.maps[mid], mid)
        for mid in storm_witness.CUES:
            cls.maps[mid] = storm_witness.original(cls.maps[mid], mid)
        cls.old = routes.original(cls.maps["M445"])
        cls.room = deepcopy(cls.old)
        routes.stage({"M445": cls.room})

    def test_only_four_silent_notices(self):
        index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        expected = deepcopy(self.old)
        for num in (20, 500, 21, 501):
            row = expected["event"][f"#{num}#"]["page"][0]["cmdblock"]
            if num in (20, 500):
                self.assertEqual(key("", row[0]["text"]), "-823396378")
                old, new = routes.RIDERS[num]
            else:
                (guard,) = row
                calm, row = guard["cmdblocks"]
                self.assertEqual(calm[0]["text0"], "Sail out on calm seas. (Two days)")
                self.assertEqual([q["name"] for q in row[:3]], ["", "Sailor", "Ship's master"])
                old, new = routes.STORM
            self.assertTrue(all(key(q["name"], q["text"]) in index for q in row[:-2]))
            self.assertEqual(row[-2]["text"], old)
            self.assertTrue(all(key("", s) not in index for s in (old, new)))
            row[-2]["text"] = new
        self.assertEqual(expected, self.room)
        self.assertEqual(routes.original(self.room), self.old)

    def test_both_departures_and_menus(self):
        for joined, clear, calm in product((True, False), repeat=3):
            flags = dict(G1801=joined, G1207=clear, G1221=calm)
            visits = []
            for num in (20, 500, 21, 501):
                event = self.room["event"][f"#{num}#"]
                if not all(flags[q["lvar"]] == q["rvar"] for q in event["reqs0"]):
                    continue
                visits.append(num)
                commands = event["page"][0]["cmdblock"]
                if num in (20, 500):
                    dest = "M457"
                    self.assertIn("Shinomen gate", commands[-2]["text"])
                    self.assertIn("61", commands[-2]["text"])
                else:
                    dest = "M491"
                    commands = commands[0]["cmdblocks"][0 if calm else 1]
                    if calm:
                        self.assertEqual(len(commands), 1)
                    else:
                        self.assertIn("sail south", commands[-2]["text"])
                        self.assertIn("95+", commands[-2]["text"])
                menu = commands[-1]
                move, stay = menu["cmdblocks"]
                self.assertEqual((menu["text1"], stay), ("Not now.", []))
                self.assertEqual(move[-1]["dest"]["mapid"], dest)
            self.assertEqual(visits, [20, 21] if clear else [500, 501] if joined else [])

    def test_directions_match_transfers_and_fights(self):
        def body(mid, event, page=0):
            return self.maps[f"M{mid}"]["event"][f"#{event}#"]["page"][page]["cmdblock"]

        for mid, eid, dest in ((457, 6, 458), (458, 2, 459), (469, 2, 460), (460, 5, 461),
                               (461, 3, 462), (461, 80, 184), (461, 81, 186), (186, 1, 462),
                               (462, 4, 185), (184, 2, 185), (185, 3, 463)):
            exits = [c["dest"]["mapid"] for c in walk(body(mid, eid)) if c["cmd"] == "cmd_mapmove"]
            self.assertEqual(exits, [f"M{dest}"], (mid, eid))
        self.assertIn("scout's chant", body(458, 5)[0]["text"])
        sea = self.maps["M491"]["event"]["#6#"]
        x, _, z, _ = sea["pos"]
        for n, p in ((501, 1), (21, 2)):
            storm = body(445, n)[0]["cmdblocks"][1]
            sx, _, sz, _ = storm[-1]["cmdblocks"][0][-1]["dest"]["pos"]
            self.assertEqual(sx, x/2)
            self.assertLess(z/2, sz)
            self.assertEqual({c["dest"]["mapid"] for c in walk(body(491, 6, p))
                              if c["cmd"] == "cmd_mapmove"}, {"M464"})
        self.assertEqual(body(464, 3)[1]["text0"], "Call to it.")
        for mid, eid, p, expected in ((463, 3, 1, 172), (463, 4, 0, 172),
                                      (464, 2, 1, 173), (464, 3, 0, 173)):
            self.assertEqual([c["gid"] for c in walk(body(mid, eid, p))
                              if c["cmd"] == "cmd_battle1"], [expected])

    def test_raw_and_repeated_generation(self):
        import gen_maps as g
        fresh = {"M445": {"event": g.make("M445")[1].ev}}
        orochi_return.stage(fresh)
        for _ in range(2):
            routes.stage(fresh)
            for num in (20, 500, 21, 501):
                eid = f"#{num}#"
                self.assertEqual(fresh["M445"]["event"][eid]["page"], self.room["event"][eid]["page"])
                self.assertEqual(fresh["M445"]["event"][eid]["pos"], self.maps["M445"]["event"][eid]["pos"])

    def test_departures_do_not_compete_with_the_stockade(self):
        events = self.maps["M445"]["event"]
        legacy = {"M445": deepcopy(self.maps["M445"])}
        for late, early, old, x in ((20, 500, [118, 4, 19, 2], 101), (21, 501, [114, 4, 17, 2], 107)):
            legacy["M445"]["event"][f"#{late}#"]["pos"] = old
            self.assertEqual({eid for eid, actor in events.items() if actor.get("pos") == [x, 4, 17, 2]},
                             {f"#{late}#", f"#{early}#"})
        self.assertEqual(events["#17#"]["pos"], [115, 4, 19, 2])
        for _ in range(2):
            routes.place_departures(legacy)
            self.assertEqual(legacy["M445"], self.maps["M445"])
        legacy["M445"]["event"]["#500#"]["reqs0"].pop()
        with self.assertRaises(ValueError):
            routes.place_departures(legacy)

    def test_compass_and_journal_both_use_the_real_actors(self):
        plugin = PROJECT / "plugin/rokugan"
        marker = (plugin / "RokuganMarker.sk").read_text(encoding="utf8")
        data = (plugin / "RokuganMarkerData.sk").read_text(encoding="utf8")
        row = next(s for s in data.splitlines() if s.startswith("\tM445 = [["))
        exits = json.loads(row.split(" = ")[1].rstrip(","))
        for quest, first, late, dest in ((12, 500, 20, "M457"), (13, 501, 21, "M491")):
            branch = marker.split(f"case {quest}:", 1)[1].split("case ", 1)[0]
            sites = [item for item in exits if item[0] == dest]
            self.assertEqual(len(sites), 2)
            for num in (first, late):
                event = self.maps["M445"]["event"][f"#{num}#"]
                x, _, z, _ = event["pos"]
                reqs = [[r["lvar"], r["op"], r["rvar"]] for r in event["reqs0"]]
                self.assertIn([dest, x/2, z/2, 1, .5, reqs], sites)
                self.assertIn(f'return ["M445",{x/2},{z/2}];', branch)

    def test_journal_hints(self):
        src = (PROJECT / "plugin/rokugan/RokuganJournal.sk").read_text(encoding="utf8")
        self.assertNotIn("Oni no Okura's hall, then the keep", src)
        for mid, phrase in HINTS.items():
            if phrase == "scout's chant":
                self.assertIn(f'"{mid}"', src)
            else:
                self.assertRegex(src, rf'{mid} = "[^"]*{re.escape(phrase)}')
        self.assertIn("Crab rider", src)
        self.assertIn("ship's master", src)
        self.assertIn("east end of the deck", src)


def sea():
    from test_journey_targets import CHECK, GATES, run
    from test_shrine_rider import TARGET
    talk = ["face 107 17", "wait 650", TARGET, "hold z 115"]
    flags = GATES.replace("=11", "=13") + ",G1363," + ",".join(f"G{i}" for i in range(1234, 1242))
    rows, log = run("southsea", "M445", 107, 19, flags,
                    [CHECK, *talk, "wait 1600", "untilmap M445 25000", "wait 900", CHECK, *talk, "untilmap M491 33000",
                     "wait 2610", CHECK, "pos", "hold down 1770", "wait 2200", "pos"],
                    choice="1,0,1", extra=("encinc 0",))
    assert rows[:2] == [["M445", "13", "M445", "53.5", "8.5", "1", "0", "0"]] * 2
    assert rows[-1][:3] == ["M491", "13", "M464"]
    assert log.count("[RIDER] D501 ") == log.count(routes.SAIL) == 2
    assert "CHOICE 0: Sail out to the storm." in log and "BOT MAP M464" not in log
    assert "The water turns. Something enormous turns with it." in log
    assert log.count("CHOICE 1: Not now.") == 2


def engine():
    import playbot
    tag = "shrine_directions"
    script = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    _, late = playbot._launch(tag, "M903", 27.5, 22.5, ["wait 4800", script, "wait 800"],
                              hidden=True, quiet=True, fast=True, laptop=True, secs=70)
    log = (ROOT / "_art/preview/bot" / tag / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "[ROUTE-TEXT] restored M903" in log
    assert not re.search("ERROR|compile error|threw|Exception in thread", log)
    rows = re.findall(r"^\[ROUTE-TEXT\] (\d+) (M\d+) (.+)$", log, re.M)
    notices = {(int(q), mid): text for q, mid, text in rows}
    assert len(rows) == len(notices) == 35
    for mid, term in HINTS.items():
        assert term in notices[10, mid] == notices[12, mid]
    for key_, term in (((10, "M445"), "father's map"), ((12, "M445"), "Crab rider"),
                       ((13, "M445"), "ship's master"), ((13, "M491"), "southwest"),
                       ((13, "M464"), "east end of the deck")):
        assert term in notices[key_], key_
    print("35 journal readings, legacy and reunited paths, closure and restoration passed.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--engine"]:
        engine()
    elif sys.argv[1:] == ["--engine", "sea"]:
        sea()
    else:
        unittest.main()
