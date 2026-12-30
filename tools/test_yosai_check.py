"""Keep the Yosai join press in M228 from starting another town conversation."""
import json
from pathlib import Path
import unittest

import gen_maps as gm


PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
CLEAR = gm.script("::rpgstage.searchpush = 0;")


def arm(page):
    return page["cmdblock"][-1]["cmdblocks"][0][0]


def count_clear(node):
    if isinstance(node, dict):
        return int(node == CLEAR) + sum(count_clear(c) for c in node.values())
    if isinstance(node, list):
        return sum(count_clear(c) for c in node)
    return 0


class YosaiCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.inn = cls.maps["M228"]["event"]["#100#"]

    def test_only_the_offer_consumes_the_press(self):
        first, offer = self.inn["page"]
        self.assertEqual(first["cmdblock"], [])
        self.assertNotIn("M228", gm.YOSAI_MEET)
        choice = arm(offer)
        self.assertEqual([choice["text0"], choice["text1"]], ["Travel with me.", "Not now."])
        join, decline = choice["cmdblocks"]
        full = offer["cmdblock"][-1]["cmdblocks"][1]
        self.assertEqual([c["cmd"] for c in join], [
            "cmd_showmsg", "cmd_memberop", "cmd_script", "cmd_compute", "cmd_showmsg"])
        self.assertEqual(join[1]["playerid"], "P132")
        self.assertEqual(join[3], gm.setf("G608"))
        self.assertEqual(offer["cmdblock"][0], CLEAR)
        self.assertEqual(offer["cmdblock"][1]["name"], "Togashi Yosai")
        self.assertIn("W = n < 4", offer["cmdblock"][2]["code"])
        self.assertEqual(len(offer["cmdblock"]), 4)
        self.assertEqual(count_clear(self.inn), 1)
        self.assertEqual([c["cmd"] for c in decline], ["cmd_showmsg"])
        self.assertEqual([c["cmd"] for c in full], ["cmd_showmsg"])

    def test_repeated_builds_and_other_inns(self):
        visited = set()
        for mid, area in self.maps.items():
            if not isinstance(area, dict):
                continue
            for key, actor in area.get("event", {}).items():
                if not isinstance(actor, dict) or actor.get("mdlid") != "EP309":
                    continue
                if "Travel with me." not in str(actor):
                    continue
                with self.subTest(mid=mid, event=key):
                    self.assertNotIn(mid, visited)
                    visited.add(mid)
                    expected = int((mid, key) == ("M228", "#100#"))
                    self.assertEqual(count_clear(actor), expected)
                    for _ in range(2):
                        src = gm.Events(None)
                        src.pos = lambda *args: actor["pos"]
                        gm.yosai_inn(src, *actor["pos"][::2], mid)
                        gm.party_npc_pass(src)
                        authored = src.ev["#1#"]
                        self.assertEqual(count_clear(authored), expected)
                        if mid == "M228":
                            self.assertEqual(authored["page"], actor["page"])
                            self.assertEqual(authored["reqs0"], actor["reqs0"])
        self.assertIn("M228", visited)
        self.assertTrue({"M220", "M223"} <= visited)


if __name__ == "__main__":
    unittest.main()
