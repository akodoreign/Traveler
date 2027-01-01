"""Seigen's two later encounters must not renumber the umbrella hunt on a rebuild."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import gen_maps as g
import people_quests
import road_companion
import iaijutsu_advice

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"


class PassHunt(unittest.TestCase):
    def test_umbrella_and_both_escort_encounters(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        road = maps["M201"]["event"]
        original = deepcopy(road)
        self.assertEqual(road["#85#"]["reqs0"], [g.flag("G2532"), g.flag("G2533", False)])
        for slot in ("#86#", "#87#"):
            self.assertIn("G1637", str(road[slot]["page"]))
        ids = {}
        for _ in range(2):
            people_quests.apply(maps, g)
            road_companion.stage(maps, ids)
            import paper_rain
            paper_rain.stage(maps)
            # The hunt is rebuilt before Rensei gets the wooden sword option.
            iaijutsu_advice.stage(maps)
            self.assertIn("Offer a bout for the umbrellas.", str(road["#85#"]["page"]))
            self.assertEqual(ids["G1637"], road_companion.DESC)
            self.assertEqual(road, original)
            self.assertEqual([k for k, e in road.items() if e.get("memo") == "people"], ["#85#"])
