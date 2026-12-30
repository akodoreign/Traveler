"""A loan by Sanae, the river crossing, and Rensei's departure are distinct facts."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "b89a8fae28a1c3c07bb08b5eaa839b3527e5c4f7157f861346c1bcce922b46fc"


def branch(case, yes):
    return case["cmdblocks"][int(not yes)]


class FordGuest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((PROJECT / "data/map.json").read_bytes())
        import river_table
        data["M276"]=river_table.original(data["M276"])
        import hunger_breaks
        data["M276"]=hunger_breaks.original(data["M276"])
        import truce_post
        data["M275"]=truce_post.original(data["M275"])
        cls.ford = {m: {"event": {eid: data[m]["event"][eid]}}
                    for m, eid in (("M275", "#6#"), ("M276", "#11#"))}
        cls.index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_same_action_and_notice_on_regeneration(self):
        old = deepcopy(self.ford)
        first = branch(old["M275"]["event"]["#6#"]["page"][0]["cmdblock"][0], True)
        last = branch(old["M276"]["event"]["#11#"]["page"][0]["cmdblock"][0], True)
        self.assertEqual(first[2]["reqs"], [g.flag("G1235")])
        join = branch(first[2], True)
        self.assertEqual(join[3:], g.ford_join())
        self.assertEqual(last[18:20], g.ford_leave())
        self.assertEqual(branch(g.S03_CL4[1], True)[3:], join[3:])
        self.assertEqual(g.BOSS_CL4[15:17], last[18:20])
        self.assertEqual(last[7]["gid"], 75)
        self.assertEqual(last[17], g.cross_leave("P104", note=False)[0])
        self.assertIn('!had && ("P101" in ::Rokugan.crossGuests())', join[3]["code"])
        self.assertIn('here ? ("P101" in ::Rokugan.crossGuests()) : (::rpgvar.G1235 && ::rpgvar.G556 == 1)', last[18]["code"])
        for commands, at, action in ((join, 3, g.cross_join), (last, 18, g.cross_leave)):
            script = action("P101", note=False)[0]
            self.assertEqual(commands[at]["code"].count(script["code"]), 1)
            self.assertEqual(commands[at + 1]["reqs"], [g.flag("W")])
            self.assertEqual(len(commands[at + 1]["cmdblocks"]), 1)
            notice, = branch(commands[at + 1], True)
            commands[at:at + 2] = [script, notice]
        departure = str(key(last[19]["name"], last[19]["text"]))
        self.assertEqual(departure, "368821792")
        self.assertIn(departure, self.index)
        self.assertNotIn(str(key(join[4]["name"], join[4]["text"])), self.index)
        raw = json.dumps(old, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(raw.encode()).hexdigest(), ORIGINAL)

    def test_all_four_councils_and_crossing_orders(self):
        entry = self.ford["M275"]["event"]["#6#"]["page"][0]["cmdblock"][0]
        choice = branch(entry, True)[4]
        self.assertEqual(choice["reqs"], [g.flag("G1235"), g.ATSUKO_OK])
        labels = {1: "Rensei.", 2: "Daidoji Atsuko.", 3: "I'll go myself."}
        for walked in (False, True):
            for released in (False, True):
                menu, = branch(choice, walked and released)
                if not (walked and released):
                    self.assertEqual(menu["reqs"], [g.flag("G1235")])
                    menu, = branch(menu, walked)
                    if not walked:
                        self.assertEqual(menu["reqs"], [g.ATSUKO_OK])
                        menu, = branch(menu, released)
                actors = [3]
                if released:
                    actors.insert(0, 2)
                if walked:
                    actors.insert(0, 1)
                self.assertEqual(len(menu["cmdblocks"]), len(actors))
                for n, route in enumerate(actors):
                    self.assertEqual(menu["text" + str(n)], labels[route])
                    action = menu["cmdblocks"][n]
                    self.assertEqual(action[0], g.setf("G556", route))
                    if route == 1:
                        self.assertEqual(action[-2], g.cross_leave("P101", note=False)[0])
                        self.assertIn("wades into the dark", action[-1]["text"])


if __name__ == "__main__":
    unittest.main()
