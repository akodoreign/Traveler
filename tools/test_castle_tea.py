"""The optional invitation in Goroso's guest room leaves the free mat available."""
import hashlib
import itertools
import json
import unittest
from copy import deepcopy
from pathlib import Path

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "956db2e82c4cf38ebae646494ce533b34dd8ccaf5cba643324792b99d424ee7d"


class CastleTea(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = json.loads((PROJECT / "data/map.json").read_bytes())["M207"]["event"]
        cls.mat = cls.room["#9#"]
        cls.tea = cls.mat["page"][1]

    def test_guest_room(self):
        previous = deepcopy(self.mat)
        extra = previous["page"].pop()
        release = g.script("::rpgstage.searchpush = 0;")
        self.assertEqual(previous["page"][0]["cmdblock"].pop(), release)
        self.assertEqual(extra["cmdblock"][-1], release)
        self.assertEqual(extra["trigger"], 1)
        guest = {"M207": {"event": {"#9#": previous}}}
        raw = json.dumps(guest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), ORIGINAL)
        old, new = (p["cmdblock"] for p in self.mat["page"])
        self.assertEqual(old[0], new[0])
        self.assertEqual(old[1]["cmdblocks"], new[1]["cmdblocks"][:2])
        self.assertEqual(new[1]["text0"], "Rest and save.")
        self.assertEqual(new[1]["text1"], "Not yet.")
        self.assertEqual(new[1]["text2"], "Send tea to the court. (50 zeni)")
        self.assertEqual(new[1]["cmdblocks"][1], [])
        self.assertNotIn("G342", str(new[1]["cmdblocks"][0]))
        self.assertNotIn("cmd_moneyop", str(new[1]["cmdblocks"][0]))
        self.assertIn("menu_save", str(new[1]["cmdblocks"][0]))
        self.assertNotIn("G342", str(self.room["#8#"]))
        self.assertNotIn("cmd_moneyop", str(self.room["#8#"]))
        for _ in range(2):
            self.assertEqual(g.make("M207")[1].ev["#9#"], self.mat)

    def test_option(self):
        for heard, picked, resolved in itertools.product((False, True), repeat=3):
            for standing in (-1, 0, 1, 2, 3):
                values = dict(G316=heard, G329=picked, G320=resolved, G342=standing)
                visible = all({"==": v == c["rvar"], "<=": v <= c["rvar"]}[c["op"]]
                              for c in self.tea["reqs"] for v in [values[c["lvar"]]])
                self.assertEqual(visible, heard and not picked and not resolved and standing <= 0)
        self.assertEqual([v["lvar"] for v in self.tea["reqs"]], ["G316", "G329", "G320", "G342"])

    def test_payment(self):
        order, = self.tea["cmdblock"][1]["cmdblocks"][2]
        self.assertEqual(order["reqs"], [{"lvar": "MONEY", "op": ">=", "rvar": 50}])
        paid, poor = order["cmdblocks"]
        self.assertEqual(len(poor), 1)
        self.assertEqual(poor[0]["text"], "(You need 50 zeni to send tea.)")
        self.assertEqual(poor[0]["cmd"], "cmd_showmsg")
        self.assertEqual(paid[:4], [g.script("::rpgstage.searchpush = 0;"),
                                   {"cmd": "cmd_moneyop", "op": 1, "amount": 50},
                                   g.setf("G342", 3), g.in_party("P101")])
        self.assertEqual(len(paid), 5)
        self.assertEqual(paid[4]["reqs"], [g.flag("W")])
        lines = [poor[0], *(u[0] for u in paid[4]["cmdblocks"])]
        index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        for c in lines:
            self.assertEqual(c["name"], "")
            self.assertNotIn(str(key("", c["text"])), index)
        for cash in (0, 49, 50, 51, 100):
            coin, standing = cash, 0
            for _ in range(2):
                if standing <= 0 and coin >= order["reqs"][0]["rvar"]:
                    coin -= paid[1]["amount"]
                    standing = paid[2]["rvar"]
            self.assertEqual((coin, standing), (cash - 50, 3) if cash >= 50 else (cash, 0))


if __name__ == "__main__":
    unittest.main()
