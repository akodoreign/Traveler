"""Verify the shrine's clear notice against both the storm and the calm voyage."""
from copy import deepcopy
from itertools import product
import unittest

import orochi_return
import shrine_return
from pack_voices import key
from test_nezumi_guards import PROJECT, VO, load


def page(room, event, index=0):
    return room["event"][f"#{event}#"]["page"][index]


class ClearSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        room = load(PROJECT / "data/map.json")["M445"]
        cls.base = shrine_return.original(room, "M445")
        staged = {"M445": deepcopy(cls.base)}
        shrine_return.stage(staged)
        cls.shrine = staged["M445"]

    def test_only_the_unvoiced_notice_changes(self):
        before = deepcopy(self.base)
        before_line = page(before, 19, 1)["cmdblock"][0]["cmdblocks"][0][6]
        self.assertEqual(key(before_line["name"], before_line["text"]), "241228002")
        before_line["text"] = shrine_return.NOTICE
        self.assertEqual(self.shrine, before)
        self.assertEqual(shrine_return.original(self.shrine, "M445"), self.base)
        repeated = {"M445": deepcopy(self.shrine)}
        shrine_return.stage(repeated)
        self.assertEqual(repeated["M445"], self.shrine)
        voice, notice, menu = page(self.shrine, 19, 1)["cmdblock"][0]["cmdblocks"][0][-3:]
        lines = load(VO / "index.json")["lines"]
        self.assertEqual(key(voice["name"], voice["text"]), "452497474")
        self.assertIn("452497474", lines)
        self.assertNotIn("19", load(VO / "events.json").get("M445", {}))
        self.assertNotIn("241228002", lines)
        self.assertNotIn(key(notice["name"], notice["text"]), lines)
        self.assertEqual((menu["text0"], menu["text1"]), ("Save. (The clear save)", "Don't save."))
        (save,), skip = menu["cmdblocks"]
        self.assertEqual((save["key"], skip), ("menu_save", []))

    def test_destinations_on_first_clear_and_replay(self):
        room = self.shrine
        gate = page(room, 19, 1)
        self.assertEqual(gate["reqs"], gate["cmdblock"][0]["reqs"])
        sail, = page(room, 21)["cmdblock"]
        self.assertEqual(sail["reqs"], [dict(lvar="G1221", op="==", rvar=True)])
        for bits in product((False, True), repeat=6):
            cleared, credits, back, _, _, calm = bits
            flags = dict(zip(("G1207", "G1206", "G1209", "G1801", "G1218", "G1221"), bits))
            def active(reqs):
                return all(r["op"] == "==" and flags[r["lvar"]] == r["rvar"] for r in reqs)
            self.assertEqual(active(gate["reqs"]), cleared and credits and not back)
            if active(gate["reqs"]):
                for event in (20, 21):
                    self.assertTrue(active(room["event"][f"#{event}#"]["reqs0"]))
                ride = page(room, 20)["cmdblock"][-1]
                boat = sail["cmdblocks"][0 if active(sail["reqs"]) else 1][-1]
                self.assertEqual("calm" in boat["text0"], calm)
                self.assertEqual(ride["cmdblocks"][0][-1]["dest"]["mapid"], "M457")
                self.assertEqual(boat["cmdblocks"][0][-1]["dest"]["mapid"], "M491")
        raw = {"M445": orochi_return.original(self.base, "M445")}
        shrine_return.stage(raw)
        orochi_return.stage(raw)
        self.assertEqual(raw["M445"], self.shrine)


if __name__ == "__main__":
    unittest.main()
