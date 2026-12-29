"""Sanae leaves the lantern garden with the other guests after the meeting."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import gen_maps as g

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "059e6f5a04a8a6c3a612499ff0e0c4cc75b78ead5f89b42d629f223042ce36fb"


class Reception(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = json.loads((PROJECT / "data/map.json").read_bytes())["M211"]["event"]
        import garden_toast
        cls.events = garden_toast.original(cls.events)
        cls.lady = cls.events["#6#"]

    def test_night_only(self):
        before = [g.flag("G347", False)]
        for n in (2, 3, 4, 5, 6, 8, 9, 10):
            self.assertEqual(self.events["#%d#" % n]["reqs0"], before)
        self.assertEqual(self.lady["page"][0]["reqs"], before)
        self.assertEqual(self.lady["page"][0]["cmdblock"], [])
        scene = self.events["#10#"]["page"][0]["cmdblock"]
        heard = [i for i, c in enumerate(scene) if c.get("name") == "Doji Sanae"]
        self.assertTrue(heard)
        self.assertLess(max(heard), scene.index(g.setf("G347")))
        self.assertEqual(self.events["#11#"]["reqs0"], [g.flag("G347")])

    def test_same_prop(self):
        original = deepcopy(self.lady)
        original["reqs0"] = original["page"][0]["reqs"] = None
        data = json.dumps({"M211": {"event": {"#6#": original}}}, ensure_ascii=False,
                          sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(data.encode()).hexdigest(), ORIGINAL)
        with patch.dict(g.DOOR_EV):
            made = g.lantern_garden()[1].ev["#6#"]
        self.assertEqual(self.lady, {**made, "pos": self.lady["pos"]})


if __name__ == "__main__":
    unittest.main()
