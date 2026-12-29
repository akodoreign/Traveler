"""The quarters and palanquin follow the convoy. Chest placement is independent."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g
import pleasant_eaves

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent / "_tools/rpgcobo-tool/project"
ORIGINAL = "73b16a7170867bb297c559900068f2842e45dd3af9e17c05e8fe37ea1939ab51"


class Departure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.start = maps["M200"]["event"]
        cls.road = maps["M201"]["event"]
        cls.town = maps["M202"]["event"]
        cls.ends = [maps[mid]["event"][n]["page"][1]["cmdblock"][0]["cmdblocks"][0]
                    for mid, n in (("M208", "#5#"), ("M209", "#15#"))]

    def test_keep_the_bed_and_both_addresses(self):
        old = {"M200": {"event": {k: deepcopy(self.start[k]) for k in ("#9#", "#13#")}},
               "M202": {"event": {"#7#": deepcopy(self.town["#7#"])}}}
        early, late = old["M200"]["event"]["#9#"]["page"]
        self.assertEqual([early["trigger"], late["trigger"]], [1, 1])
        self.assertEqual(late["reqs"], [g.flag("G302")])
        self.assertEqual(late["cmdblock"], [g.narrate(
            "The students' quarters. There's room for another pupil where Rensei used to sleep.")])
        old["M200"]["event"]["#9#"]["page"].pop()
        self.assertEqual(old["M200"]["event"]["#13#"]["reqs0"].pop(), g.flag("G302", False))
        self.assertEqual(old["M202"]["event"]["#7#"]["reqs0"].pop(), g.flag("G321", False))
        raw = json.dumps(old, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(raw).hexdigest(), ORIGINAL)

    def test_both_returns_and_the_guard_choice(self):
        self.assertEqual(self.start["#13#"]["reqs0"], [g.flag("G301"), g.flag("G302", False)])
        self.assertEqual(self.road["#5#"]["reqs0"], [g.flag("G303", False)])
        self.assertEqual(self.road["#5#"]["moveaction"], "rt_follow")
        self.assertEqual(self.town["#7#"]["reqs0"], [g.flag("G302"), g.flag("G321", False)])
        import morishu_dawn as dawn
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        for i, (mid, visit) in enumerate((("M208", 84), ("M209", 89)), 1):
            with self.subTest(site=mid):
                victory, retreat = self.ends[i - 1][-1]["cmdblocks"]
                self.assertEqual(retreat[0]["dest"], dict(mapid="M207", evid=2))
                self.assertIn(dawn.setv(dawn.STATE, i), victory)
                page = maps[mid]["event"][f"#{visit}#"]["page"][0]
                self.assertEqual(page["reqs"], dawn.meets(i))
                home = page["cmdblock"][0]["cmdblocks"][0]
                self.assertIn(g.setf("G320"), home)
                self.assertIn(dawn.setv(dawn.STATE, 3), home)
                self.assertEqual(home[-1]["dest"]["mapid"], "M201")
        # Both returns finish with the same conversation at the palanquin.
        finish = self.road["#88#"]["page"][0]
        self.assertEqual(finish["reqs"], dawn.AFTER)
        farewell = finish["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(farewell.count(g.setf("G321")), 1)
        self.assertEqual(farewell[-1], dawn.setv(dawn.STATE, 0))

    def test_both_regeneration_paths(self):
        school = g.make("M200")[1].ev
        village = g.make("M202")[1].ev
        for n in ("#9#", "#13#"):
            self.assertEqual(school[n], self.start[n])
        self.assertEqual(village["#7#"], self.town["#7#"])
        # Include older overlays where the village staging has already run.
        old = deepcopy(self.town)
        old["#7#"]["reqs0"] = [g.flag("G302")]
        gvars = {}
        for _ in range(2):
            fresh = g.make("M202")[1].ev
            pleasant_eaves.retain(fresh, {"event": old})
            pleasant_eaves.apply({"M202": {"event": fresh}}, gvars)
            self.assertEqual(fresh["#7#"], self.town["#7#"])
            old = fresh


if __name__ == "__main__":
    unittest.main()
