"""M288 blessing, old flag states, the free companion and her clue.
Use --engine for normal-speed testplay or --check to review saved logs.
"""
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
from test_gallery import ROOT, PROJECT, commands

NAME = "Village Survivor"
ART = "npc_village_survivor"
PLEA, WALK, ROAD, OFFER, JOIN = "2076818005", "-345546661", "-1130642145", "1732083576", "454194254"
NARRATION, NOTICE = "-920171624", "-1213503384"
ALL = (PLEA, WALK, ROAD, OFFER, JOIN)
CASES = ("decline", "bless", "ask", "join", "leave", "reenter", "follower", "spent", "away")


class Survivor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT/"data/map.json").read_bytes())
        cls.vo = PROJECT/"resource/voice_en"
        cls.index = json.loads((cls.vo/"index.json").read_bytes())["lines"]
        ev = cls.world["M288"]["event"]
        cls.meet, cls.hire = ev["#14#"], ev["#20#"]
        cls.follow, = (e for e in ev.values() if e.get("moveaction") == "rt_follow"
                       and any(req["lvar"] == "G293" and req["rvar"] == 35 for req in e.get("reqs0") or []))

    def test_source(self):
        import gen_maps as gen
        import hire_departure
        import hirelings
        person, = (h for h in hirelings.HIRELINGS if h["n"] == 35)
        self.assertEqual((person["leader"], person["price"], person["charges"]), ("Haruki", 0, 3))
        self.assertEqual(self.follow["msg"], person["bark"])
        _, ev = gen.kyuden_isawa()
        ev.ev = {"#14#": ev.ev["#14#"]}
        ev.n = 19
        gen.hire_npc(ev, 70, 17, person)
        hire_departure.apply({"M288": {"event": ev.ev}})
        for actual, eid in [(self.meet, "#14#"), (self.hire, "#20#")]:
            expected = ev.ev[eid]
            for field in ("mdlid", "page", "reqs0"):
                self.assertEqual(actual[field], expected[field])

    def test_existing_saves(self):
        actors = [self.meet, self.hire, self.follow]
        self.assertTrue(all(e["mdlid"] == "EP575" for e in actors))
        self.assertEqual(self.meet["pos"], self.hire["pos"])
        # No new flags or migration. Old saves can resume on either side of G663.
        for started, blessed, number, visible in [
                (False, False, 0, []), (True, False, 0, [0]), (True, False, 34, [0]),
                (True, True, 0, [1]), (True, True, 34, [1]), (True, True, 35, [2]),
                (True, False, 35, [2]), (False, True, 0, [1])]:
            flags = dict(G651=started, G663=blessed, G293=number)

            def matched(q):
                self.assertIn(q["op"], ("==", "!="))
                return (flags[q["lvar"]] == q["rvar"]) == (q["op"] == "==")

            self.assertEqual([i for i, e in enumerate(actors) if all(map(matched, e["reqs0"]))], visible)

    def test_choices(self):
        _, blessing = self.meet["page"][0]["cmdblock"]
        yes, no = blessing["cmdblocks"]
        self.assertEqual(no, [])
        self.assertEqual((yes[-1]["lvar"], yes[-1]["rvar"]), ("G663", True))
        self.assertEqual(key("", yes[0]["text"]), NARRATION)
        _, after = self.hire["page"][0]["cmdblock"]
        accept, leave, ask = after["cmdblocks"]
        self.assertEqual(leave, [])
        self.assertEqual(key(NAME, ask[0]["text"]), ROAD)
        self.assertEqual(len(ask), 1)
        self.assertNotIn("MONEY", str(after))
        self.assertNotIn("cmd_moneyop", str(after))
        self.assertNotIn("Coin first", str(after))
        self.assertEqual([(c["lvar"], c["rvar"]) for c in accept if c["cmd"] == "cmd_compute"],
                         [("G293", 35), ("G294", 3)])
        self.assertEqual(key("", accept[-1]["text"]), NOTICE)
        self.assertIn("hireFarewell", str(accept[0]))

    def test_profile(self):
        seen = {}
        for mid, area in self.world.items():
            for eid, event in area.get("event", {}).items():
                for c in commands(event):
                    if c.get("name") == NAME:
                        self.assertEqual(mid, "M288")
                        seen[key(NAME, c["text"])] = (eid, c["emo"])
                    if c.get("name") == "Refugee":
                        self.assertEqual(mid, "M368")
                        self.assertNotEqual(self.index[key("Refugee", c["text"])][0], 55)
        self.assertEqual(seen, {PLEA: ("#14#", "worried"), WALK: ("#14#", "determined"),
                                ROAD: ("#20#", "sad"), OFFER: ("#20#", "happy"), JOIN: ("#20#", "determined")})
        cast = json.loads((ROOT/"tools/voice_recorder/cast.json").read_bytes())
        self.assertEqual([n for n, v in cast["map"].items() if v == "village_survivor"], [NAME])
        self.assertEqual({k for k, value in self.index.items() if value[0] == 55}, set(ALL))
        data = (self.vo/"voice55.pak").read_bytes()
        pos = 0
        for k in ALL:
            _, offset, size = self.index[k]
            self.assertEqual(offset, pos)
            self.assertEqual(data[pos:pos+4], b"OggS")
            pos += size
        self.assertEqual(pos, len(data))

    def test_follower(self):
        chosen = self.hire["page"][0]["cmdblock"][1]["cmdblocks"][2][0]
        script = (PROJECT/"plugin/rokugan/RokuganVoice.sk").read_text("utf8")
        self.assertIn('[35] = { model = "EP575", name = "Village Survivor", emo = "sad", area = "M288"', script)
        self.assertIn('cue = "' + self.follow["msg"] + '"', script)
        self.assertIn('text = "' + chosen["text"] + '"', script)
        self.assertIn("stage == ::rpgstage && stage.mapid == line.area", script)
        self.assertIn("q.rvar == n", script)
        self.assertTrue((PROJECT/"resource/bust"/ART/"neutral.png").exists())
        for family in ("memory_dark", "memory_faces"):
            self.assertTrue((PROJECT/"resource/efx"/family/(ART+".webp")).is_file())


def engine(case, check=False):
    name = "survivor_" + case
    probe = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    flags = "G651,G630,G1227=78,G650=2,G652,G655"
    if case not in ("decline", "bless"):
        flags += ",G663"
    if case in ("follower", "spent", "away"):
        flags += ",G293=35,G294=2"
    mid, x, z = ("M101", 60, 19) if case == "away" else ("M288", 96, 23)
    if case == "spent":
        # Approach from the east, clear of the servant passing the gate.
        x, z = 97, 22
    expected, answer, final, wait = {
        "decline": ([PLEA], 1, "0 0 0 0 1 0 0", 10000),
        "bless": ([PLEA, NARRATION, WALK], 0, "1 0 0 0 0 1 0", 29000),
        "ask": ([OFFER, ROAD], 2, "1 0 0 0 0 1 0", 17000),
        "join": ([OFFER, JOIN, NOTICE], 0, "1 35 3 0 0 0 1", 18000),
        "leave": ([OFFER], 1, "1 0 0 0 0 1 0", 9000),
        "reenter": ([OFFER, OFFER, ROAD], "1,2", "1 0 0 0 0 1 0", 9000),
        "spent": ([OFFER, ROAD], 2, "1 0 0 0 0 1 0", 17000),
        "follower": ([ROAD], 0, "1 35 2 0 0 0 1", 9000),
        "away": ([], 0, "1 35 2 0 0 0 1", 4500),
    }[case]
    steps = ["wait 2500", probe]
    if case not in ("follower", "away"):
        steps += ["wait 3500" if case == "spent" else "wait 1250", "talkto 96 21"]
    steps += ["wait 1800", probe, "shot " + name + "_scene", "wait " + str(wait), probe]
    if case == "reenter":
        steps += ["warp M101 60 19", "untilmap M101 12000", "wait 1600",
                  "warp M288 96 23", "untilmap M288 12000", "wait 2300", probe,
                  "talkto 96 21", "wait 17000", probe]
    if not check:
        import playbot
        _, late = playbot.launch(name, mid, x, z, steps, lead="P104", lv="30", vars_=flags, choice=str(answer),
                                 hidden=True, quiet=True, fast=False, secs=90,
                                 extra=["hear", "clock 11", "survivorcase " + case])
        assert not late
    folder = ROOT/"_art/preview/bot"/name
    log = (folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder/(name+"_scene.png")).exists()
    assert not any(bad in log for bad in (" threw ", "AN ERROR", "BOT STUCK", "Exception in thread", "[RT] voice:"))
    for kind in ("SAY", "END"):
        keys = re.findall(r"HEAR " + kind + r" (-?\d+)", log)
        assert [k for k in keys if k in ALL + (NARRATION, NOTICE, "-2109858375")] == expected, (case, keys)
    assert not any("HEAR CUT " + k in log for k in expected)
    if case in ("away", "follower"):
        assert "[SURVIVOR] follower closed" in log
    if expected:
        assert "[SURVIVOR] visible " + ART in log
    if case == "spent":
        assert "hireling Village Survivor goes home" in log
    states = re.findall(r"\[SURVIVOR\] " + mid + r" (\d+ \d+ \d+ \d+ \d+ \d+ \d+)", log)
    assert states[-1] == final, (case, states, final)
    if case == "reenter":
        assert states[-3:] == [final] * 3
    print(case, final, "PASS")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--engine", "--check"):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
