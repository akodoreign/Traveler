"""Retain the Lion checkpoint at Pleasant Eaves, including its pre-departure cue."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import unittest
import gen_maps as g

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "7d7c604ae59fc6cf17410f5a91dfc936003d0f505a4fb2ab68f12a911943c0e2"


class Beiden(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.town = world["M202"]["event"]
        cls.road = world["M477"]

    def test_original_prompt_and_movement(self):
        old = deepcopy(self.town["#13#"])
        late = old["page"].pop()
        raw = {"M202": {"event": {"#13#": old}}}
        digest = sha256(json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())
        self.assertEqual(digest.hexdigest(), ORIGINAL)
        first = old["page"][0]
        self.assertEqual(first["trigger"], 5)
        self.assertIn("Lady Sanae's business is in the forest.", first["cmdblock"][0]["text"])
        self.assertEqual(first["cmdblock"][1]["pos"], [-2.0, 0])
        reference = deepcopy(first)
        reference["reqs"] = [g.flag("G321")]
        reference["cmdblock"][0] = g.narrate(
            "A Lion checkpoint bars the way here. The Beiden hill road leaves from the south side of the village.")
        self.assertEqual(late, reference)

    def test_south_to_the_hill_road_and_back(self):
        portal = self.town["#151#"]
        self.assertEqual(portal["dest"], {"mapid": "M477", "evid": 1})
        self.assertLess(portal["pos"][2], self.town["#22#"]["pos"][2])
        self.assertEqual(self.road["name"], "The Beiden hill road")
        north = self.road["event"]["#157#"]
        self.assertGreater(north["pos"][2], self.road["event"]["#1#"]["pos"][2])
        self.assertEqual(north["reqs0"], [g.flag("G1301")])
        self.assertEqual(north["dest"], {"mapid": "M202", "evid": 22})

    def test_rebuild_keeps_the_page_at_the_same_site(self):
        rebuilt = g.make("M202")[1].ev["#13#"]
        rebuilt["pos"] = self.town["#13#"]["pos"]
        self.assertEqual(rebuilt, self.town["#13#"])
