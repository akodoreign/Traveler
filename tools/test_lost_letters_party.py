"""Only an active Rensei should be addressed by name at the Garden port."""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import apply_dialog_fixes as fixes
import gen_maps as g
import test_dialog_reconciliation as reconciliation
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "fbd5022dc19a09cf2fb37f7adfbed5567a5d0371e0c08a4df8a034eb3330a606"


class Letters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((PROJECT / "data/map.json").read_bytes())
        import borrowed_poem
        for mid in ("M210","M216"):
            data[mid]=borrowed_poem.original(data[mid],mid)
        import crab_crossing
        for mid in ("M210","M216"):
            data[mid]=crab_crossing.original(data[mid],mid)
        import letter_fan
        cls.giver = letter_fan.original(data["M210"])["event"]["#96#"]
        cls.patrol = data["M216"]["event"]["#81#"]
        cls.index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_offer_and_original_chain(self):
        actor = deepcopy(self.giver)
        self.assertEqual(actor["mdlid"], "EP494")
        pages = actor["page"]
        pitch = pages[1]["cmdblock"]
        self.assertEqual(pages[1]["reqs"], [g.flag("G346"), g.flag("G1256", False)])
        self.assertEqual(pitch[2]["reqs"], [g.flag("G1321")])
        named, visiting = pitch[2]["cmdblocks"]
        self.assertEqual((len(named), len(visiting)), (1, 1))
        for cmd, wanted in ((named[0], "-583706869"), (visiting[0], "1858594295")):
            self.assertEqual(cmd["name"], "Daidoji courtier")
            self.assertEqual(key(cmd["name"], cmd["text"]), wanted)
        self.assertIn("-583706869", self.index)
        self.assertNotIn("1858594295", self.index)
        self.assertNotIn("Kakita", visiting[0]["text"])
        self.assertTrue(named[0]["text"].endswith("Kakita-sama."))
        self.assertTrue(visiting[0]["text"].endswith("Will you get it back for me? Discreetly."))
        pitch[2] = named[0]
        for n in (1, 2, 3, 8):
            self.assertEqual(pages[n]["cmdblock"].pop(), g.script("::rpgstage.searchpush = 0;"))
        before = {"M210": {"event": {"#96#": actor}}}
        data = json.dumps(before, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(data.encode()).hexdigest(), ORIGINAL)

    def test_acceptance_and_victory(self):
        pages = self.giver["page"]
        choice = pages[1]["cmdblock"][3]
        self.assertEqual([choice["text0"], choice["text1"]], ['"I\'ll do it."', '"Not now."'])
        yes, no = choice["cmdblocks"]
        self.assertFalse(no)
        self.assertEqual(yes[:2], [g.setf("G1256"), g.setf("G1244", 102)])
        self.assertEqual(pages[2]["reqs"], [g.flag("G1256"), g.flag("G1257", False)])
        self.assertEqual(pages[3]["reqs"], [g.flag("G1257"), g.flag("G1258", False)])
        prizes = pages[3]["cmdblock"]
        self.assertEqual(prizes[1], g.setf("G1258"))
        self.assertEqual([(c["itemid"], c["num"]) for c in prizes if c["cmd"] == "cmd_itemop"],
                         [("N000", 900), ("I001", 2)])
        self.assertEqual(pages[5]["reqs"], [g.flag("G1258"), g.flag("G1259", False)])
        road = self.patrol["page"][1]
        self.assertEqual(road["reqs"], [g.flag("G1257", False), g.flag("G1256")])
        battle, result = road["cmdblock"][0]["cmdblocks"][0][1:]
        self.assertEqual(battle["cmd"], "cmd_battle1")
        self.assertEqual(result["reqs"], [g.flag("RESULT", 1)])
        self.assertEqual(result["cmdblocks"][0][0], g.setf("G1257"))

    def test_source_fields_and_duplicate_pass(self):
        town = SimpleNamespace(mid="M210", hgt=defaultdict(lambda: 3))
        ev = g.Events(town)
        ev.n = 95
        g.side_quest_events(town, ev, "M210")
        self.assertEqual(ev.ev["#96#"]["page"], self.giver["page"])
        source = {"M210": {"event": {"#96#": self.giver}}}
        relevant = [f for f in fixes.FIXES if "M210" in str(f[1])]
        for _ in range(2):
            observed = reconciliation.DialogReconciliationTest().run_pass(deepcopy(source), relevant)
            self.assertEqual(observed, source)


if __name__ == "__main__":
    unittest.main()
