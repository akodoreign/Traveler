"""Guard and harbour master at Garden Under Shadow."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "624a5b5fcf14e167a74ae7bc04653b2960e052d3a9a583f2e3619b75c1f72ddd"


class GardenVisits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tide_chart import original
        sites = original(json.loads((PROJECT / "data/map.json").read_bytes())["M210"])["event"]
        cls.events = {n: sites[n] for n in ("#4#", "#16#")}

    def test_every_party_and_gate(self):
        for active, journey, started, chart, reserve in product((False, True), repeat=5):
            state = dict(G1321=active, G321=journey, G346=started, G363=chart, G1160=2 if reserve else 0)
            selected = {}
            for n, event in self.events.items():
                selected[n] = max(i for i, p in enumerate(event["page"]) if
                                  all(r["op"] == "==" and state[r["lvar"]] == r["rvar"]
                                      for r in p["reqs"] or ()))
            self.assertEqual(selected["#4#"], (2 if active else 3) if started else int(journey))
            self.assertEqual(selected["#16#"], 1 if chart else (0 if active else 2))

    def test_original_pages_and_contacts(self):
        original = deepcopy(self.events)
        index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        for key_, old in (("#4#", 2), ("#16#", 0)):
            pages = original[key_]["page"]
            added = pages.pop()
            expected = pages[old]
            line, alternate = (p["cmdblock"][0] for p in (expected, added))
            self.assertEqual(line["name"], alternate["name"])
            self.assertIn("Kakita-sama", line["text"])
            self.assertNotIn("Kakita", alternate["text"])
            self.assertIn(key(line["name"], line["text"]), index)
            self.assertNotIn(key(alternate["name"], alternate["text"]), index)
            self.assertEqual(added["cmdblock"][1:], expected["cmdblock"][1:])
            self.assertEqual(added["trigger"], expected["trigger"])
        self.assertEqual(original["#4#"]["page"][2]["cmdblock"][1]["dest"]["mapid"], "M211")
        chart = original["#16#"]["page"][0]["cmdblock"]
        self.assertEqual(chart[1]["itemid"], "I143")
        self.assertEqual(chart[-1], g.setf("G363"))
        self.assertEqual(chart.pop(-2), g.script("::rpgstage.searchpush = 0;"))
        digest = json.dumps({"M210": {"event": original}}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(digest.encode()).hexdigest(), ORIGINAL)

    def test_build(self):
        with patch.dict(g.DOOR_EV):
            made = g.garden_port()[1].ev
        for key_, event in self.events.items():
            self.assertEqual(event["page"][-1], made[key_]["page"][-1])


if __name__ == "__main__":
    unittest.main()
