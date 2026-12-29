"""Four road greetings on first audience and repeat visits."""
import hashlib
import itertools
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "c24e593b832a1f11c1ef9543fe59624435296f25e0cbe8e9ee1697300e6c33a8"
GREETINGS = {
    ("M202", 12): (None, "-1644853769", "160811402"),
    ("M205", 5): ("G313", "809475395", "1226241544"),
    ("M205", 8): ("G311", "748920250", "816037656"),
    ("M206", 8): ("G343", "1547596029", "-12134625"),
}


def speech(actor, flags):
    for i in (1, 0):
        page = actor["page"][i]
        needs = page.get("reqs") or actor.get("reqs" + str(i)) or []
        if all(q["op"] == "==" and flags[q["lvar"]] == q["rvar"] for q in needs):
            return actor[page["wvarmap"]["W"]]


class CraneWelcome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())

    def test_roles(self):
        old, fresh = {}, {}
        for mid, slot in GREETINGS:
            if mid not in fresh:
                fresh[mid] = g.make(mid)[1].ev
            eid = f"#{slot}#"
            actor = self.world[mid]["event"][eid]
            self.assertEqual(dict(fresh[mid][eid], pos=actor["pos"]), actor)
            self.assertEqual(len(actor["page"]), 2)
            for page in actor["page"]:
                self.assertEqual(page["trigger"], 2)
                self.assertEqual(page["cmdblock"], [{"cmd": "cmd_macro", "macroid": "X012", "retvar": None}])
            old.setdefault(mid, {"event": {}})["event"][eid] = {
                k: v for k, v in actor.items() if k not in ("page", "visitor")
            }
        payload = json.dumps(old, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(hashlib.sha256(payload.encode()).hexdigest(), ORIGINAL)

    def test_presence_and_story(self):
        for (mid, slot), (gate, model, visitor) in GREETINGS.items():
            actor = self.world[mid]["event"][f"#{slot}#"]
            self.assertEqual((key("", actor["msg"]), key("", actor["visitor"])), (model, visitor))
            for rope, tea, hall, late, reserve, index in itertools.product(
                    (False, True), (False, True), (False, True), (False, True), (0, 2), (-1, 0, 1, 7)):
                flags = dict(G311=rope, G313=tea, G343=hall, G1207=late, G1160=reserve, G1321=index >= 0)
                line = actor["msg" if index >= 0 else "visitor"]
                expected = line if not gate or flags[gate] else None
                self.assertEqual(speech(actor, flags), expected, (mid, slot, flags))


if __name__ == "__main__":
    unittest.main()
