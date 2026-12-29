"""The mountain road still writes the same objective slot on older saves."""
import io
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import gen_maps as g

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent / "_tools/rpgcobo-tool/project"
ORIGINAL = "9ac103c85afb3827253783011c5d3d09c367f29d8ad8e5d7ad526f6ff73217ff"
PROMPT = "Follow the road away from the Academy. Pleasant Eaves is four days ahead, beneath Beiden Pass in Lion lands."


class CraneRoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m = json.loads((PROJECT / "data/map.json").read_bytes())["M201"]["event"]
        cls.events = {"M201": {"event": {k: m[k] for k in ("#3#", "#86#", "#87#")}}}

    def test_scene_and_follower(self):
        before = deepcopy(self.events)
        events = before["M201"]["event"]
        scene = events["#87#"]["page"][0]["cmdblock"]
        self.assertEqual(scene[-2], g.narrate("Objective: " + PROMPT))
        self.assertEqual(scene[-1], {"cmd": "cmd_compute", "lvar": "G1227", "op": "=",
                                      "rvar": 16, "desc": "RT objective"})
        scene[-2]["text"] = "Objective: Pleasant Eaves, a village under Beiden Pass, in Lion lands. Four days west."
        # Recombine the road script to preserve the complete original digest,
        # excluding only the movement, two walking prompts and checkpoint.
        import road_companion as r
        intro = events["#3#"]
        first = intro["page"][1]
        self.assertEqual(first["reqs"], [r.flag("G333",False), *r.ROAD])
        intro["spawndist"] = 1
        guard = first["cmdblock"][0]
        first["reqs"] = deepcopy(guard["reqs"])
        lines = guard["cmdblocks"][0]
        for n in ("#86#", "#87#"):
            lines.extend(events.pop(n)["page"][0]["cmdblock"])
        lines[:] = [c for c in lines if c["cmd"] not in ("cmd_wait", "cmd_script")
                    and c.get("lvar")!=r.STAGE and c.get("text") not in (r.WALK, r.ASK)]
        raw = json.dumps(before, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(raw).hexdigest(), ORIGINAL)
        self.assertEqual(g.S02_CR1[-1], g.narrate("Objective: " + PROMPT))

    def test_stable_save_number(self):
        table = (TOOLS / "_objectives.json").read_bytes()
        self.assertEqual(json.loads(table)[15], PROMPT)
        source = (PROJECT / "plugin/rokugan/RokuganObjectives.sk").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outputs = root / "plugin/rokugan"
            outputs.mkdir(parents=True)
            store = root / "_objectives.json"
            store.write_bytes(table)
            events = deepcopy(self.events)
            with patch.object(g, "HERE", tmp), patch.object(g, "PROJ", tmp), patch.object(g, "open", io.open, create=True):
                for _ in range(2):
                    g.objective_pass(events)
                    self.assertEqual(events, self.events)
                    self.assertEqual(json.loads(store.read_bytes()), json.loads(table))
                    self.assertEqual((outputs / "RokuganObjectives.sk").read_text("utf8").splitlines(),
                                     source.decode("utf8").splitlines())


if __name__ == "__main__":
    unittest.main()
