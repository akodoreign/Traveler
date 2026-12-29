"""Both pulleys and the pit still work when the player returns after the forest."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "0735371c9ba35846b6026c1a5d5fbb15eafa74f1f8063fe04a874e1a67cc8a82"


class Canopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = json.loads((PROJECT / "data/map.json").read_bytes())["M203"]["event"]
        import pulley_forest
        for n in (5,6,7):
            cls.events[f"#{n}#"] = pulley_forest.original(cls.events,n)
        cls.lines = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_existing_recordings_and_original_commands(self):
        subset = {n: deepcopy(self.events[n]) for n in ("#5#", "#6#", "#7#")}
        for k, bound, neutral in (("#5#", "-844387461", "-1054766561"),
                                  ("#6#", "-1254068266", "-1025838171"),
                                  ("#7#", "-1275661744", "-1614818290")):
            commands = subset[k]["page"][0]["cmdblock"]
            if k != "#7#":
                self.assertEqual(commands[1]["cmdblocks"][1], [])
                commands = commands[1]["cmdblocks"][0]
                self.assertEqual(commands.pop(-2), g.script("::rpgstage.searchpush = 0;"))
            self.assertEqual(commands[0]["reqs"], [g.flag("G1321")])
            active, guest = commands[0]["cmdblocks"]
            self.assertEqual((len(active), len(guest)), (1, 1))
            for cmd, expected in ((active[0], bound), (guest[0], neutral)):
                self.assertEqual(cmd["name"], "")
                self.assertEqual(key("", cmd["text"]), expected)
            self.assertIn("Rensei", active[0]["text"])
            self.assertNotIn("Rensei", guest[0]["text"])
            self.assertIn(bound, self.lines)
            self.assertNotIn(neutral, self.lines)
            commands[0] = active[0]
        source = {"M203": {"event": subset}}
        exact = json.dumps(source, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(exact.encode()).hexdigest(), ORIGINAL)

    def test_repeats_and_damage(self):
        for k, flag in (("#5#", "G307"), ("#6#", "G308")):
            first, repeat = self.events[k]["page"]
            self.assertEqual(first["cmdblock"][1]["cmdblocks"][0][-1], g.setf(flag))
            self.assertEqual(repeat["reqs"], [g.flag(flag)])
            self.assertEqual(len(repeat["cmdblock"]), 1)
        pit = self.events["#7#"]
        self.assertEqual(pit["reqs0"], [g.flag("G308", False), g.flag("G328", False)])
        action = pit["page"][0]["cmdblock"]
        self.assertIn("!p.isDead()", action[1]["code"])
        self.assertIn("Math.max( 1, p.HP - p.MAXHP / 10)", action[1]["code"])
        self.assertEqual(action[-2], g.setf("G328"))
        self.assertEqual(action[-1]["dest"], {"mapid": "M203", "pos": [61, None, 4.5, 0]})
        exit_cmd = self.events["#9#"]["page"][0]["cmdblock"][-1]
        self.assertEqual(exit_cmd["dest"], {"mapid": "M203", "pos": [47, None, 10, 0]})
        road = self.events["#2#"]
        self.assertEqual(road["reqs0"], [g.flag("G310")])
        self.assertEqual(road["dest"]["mapid"], "M204")
        self.assertEqual(self.events["#3#"]["page"][1]["reqs"], [g.flag("G310")])

    def test_generator_except_published_pit_coordinates(self):
        generated = g.mountains_cloak_1()[1].ev
        for k in ("#5#", "#6#", "#7#"):
            source = generated[k]["page"]
            target = self.events[k]["page"]
            if k == "#7#":
                self.assertEqual(source[0]["cmdblock"][-1]["dest"]["mapid"], "M203")
                source[0]["cmdblock"][-1]["dest"] = target[0]["cmdblock"][-1]["dest"]
            self.assertEqual(source, target)


if __name__ == "__main__":
    unittest.main()
