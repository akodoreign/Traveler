"""The Crane epilogue gives the specific direction once, including on regeneration."""
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import checkpoint_objectives as cp
import gen_maps as g

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent / "_tools/rpgcobo-tool/project"
ORIGINAL = "627eb8f2ea48079f181384febe3400ff8fcdd5755bf55635d2b8f1cc9dbf461d"


def commands(event):
    return event["page"][1]["cmdblock"][0]["cmdblocks"][0]


class CraneSignpost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        events = json.loads((PROJECT / "data/map.json").read_bytes())["M509"]["event"]
        import white_silk
        cls.pages = {"M509": {"event": {"#16#": white_silk.original(events), "#107#": events["#107#"]}}}

    def test_epilogue_and_legacy_signpost(self):
        old = deepcopy(self.pages)
        events = old["M509"]["event"]
        ending = commands(events["#16#"])
        self.assertEqual(ending.pop(), g.setf("G1230"))
        self.assertEqual(ending[-1], {"cmd": "cmd_compute", "desc": "RT objective",
                                     "lvar": "G1227", "op": "=", "rvar": 220})
        self.assertEqual(ending[-2]["text"], g.CHAPTER_END_OBJ["The Play No One Performs"])
        notice = commands(events["#107#"])
        self.assertEqual(notice[0], g.setf("G1230"))
        self.assertEqual((notice[2]["lvar"], notice[2]["rvar"]), ("G1227", 212))
        page = events["#107#"]["page"][1]
        self.assertEqual(page["reqs"], [g.flag("G1230", False), g.flag("G1235", False), g.flag("G434")])
        self.assertEqual(page["reqs"], page["cmdblock"][0]["reqs"])
        for c in (page, page["cmdblock"][0]):
            self.assertEqual(c["reqs"].pop(1), g.flag("G1235", False))
        raw = json.dumps(old, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(raw.encode()).hexdigest(), ORIGINAL)

    def test_old_export_and_regeneration(self):
        original = (TOOLS / "_objectives.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "plugin/rokugan").mkdir(parents=True)
            registry = Path(tmp) / "_objectives.json"
            registry.write_bytes(original)
            with patch.object(g, "PROJ", tmp), patch.object(g, "HERE", tmp), patch.object(g, "open", io.open, create=True):
                for count in (3, 1, 0):
                    maps = deepcopy(self.pages)
                    tail = commands(maps["M509"]["event"]["#16#"])
                    if count:
                        del tail[-count:]
                    for _ in range(2):
                        g.chapter_end_pass(maps)
                        g.objective_pass(maps)
                        self.assertFalse(cp.apply(maps))
                        self.assertEqual(maps, self.pages)
                        self.assertEqual(json.loads(registry.read_bytes()), json.loads(original))


if __name__ == "__main__":
    unittest.main()
