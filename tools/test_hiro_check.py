"""The opening conversation consumes its own Check. Later visits keep their lines."""
import json
from pathlib import Path
import unittest
import gen_maps as gm


class HiroCheck(unittest.TestCase):
    def test_only_the_offer_consumes_check(self):
        maps = json.loads((Path(__file__).resolve().parents[1] /
                           "_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        talk = maps["M418"]["event"]["#500#"]
        self.assertEqual(talk["reqs0"], [gm.flag("G1801"), gm.flag("G1054")])
        fresh, again, cured = talk["page"]
        clear = gm.script("::rpgstage.searchpush = 0;")
        commands = fresh["cmdblock"]
        self.assertEqual(commands[:-1], gm.HIRO_OFFER)
        self.assertEqual(commands[0], clear)
        self.assertEqual([c.get("name") for c in commands[1:4]], ["Hiro", "Sayo", "Hiro"])
        self.assertEqual(commands[4], gm.setf("G1802"))
        self.assertEqual(commands[5]["text"], "Objective: return to Tomie Cho's hut beyond the paddies and find Hiro at the old well.")
        self.assertEqual((commands[6]["lvar"], commands[6]["rvar"]), ("G1227", 249))
        self.assertEqual(again["reqs"], [gm.flag("G1802")])
        self.assertEqual(cured["reqs"], [gm.flag("G1803")])
        self.assertEqual(again["cmdblock"], [gm.say("Hiro", "I'll meet you at the old well near Tomie's hut.")])
        self.assertEqual(cured["cmdblock"], [gm.say("Hiro", "It's still quiet. Thank you.")])
        self.assertEqual([p["trigger"] for p in talk["page"]], [2, 2, 2])
        self.assertEqual(str(talk).count(clear["code"]), 1)
