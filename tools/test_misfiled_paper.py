"""Misfiled papers at the Doji archives. The current party can return to an unopened box."""
import ast
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import gen_maps as g
from pack_voices import key

TOOLS = Path(__file__).resolve().parent
PROJ = TOOLS.parent / "_tools/rpgcobo-tool/project"


class Misfiled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.box = json.loads((PROJ / "data/map.json").read_bytes())["M508"]["event"]["#15#"]
        cls.closed, cls.opened = cls.box["page"]
        cls.narration, cls.test = cls.closed["cmdblock"]
        yes, no = cls.test["cmdblocks"]
        cls.menu, = yes
        cls.guide, = no
        cls.accept, cls.decline = cls.menu["cmdblocks"]
        cls.empty, = cls.opened["cmdblock"]

    def test_unclaimed_in_an_old_save(self):
        code = ast.parse((TOOLS / "gen_data.py").read_bytes())
        registry = next(s.value for s in code.body if isinstance(s, ast.Assign)
                        and getattr(s.targets[0], "id", None) == "STAGED_FLAGS")
        flags = [name for flag, name in ast.literal_eval(registry) if flag == "G1679"]
        self.assertEqual(len(flags), 1)
        record = json.loads((PROJ / "data/gvar.json").read_bytes())["G1679"]
        self.assertEqual(record, {"defval": False, "type": 1, "name": flags[0]})
        self.assertIsNone(self.closed["reqs"])
        self.assertEqual(self.opened["reqs"], [g.flag("G1679")])
        self.assertEqual([p["trigger"] for p in self.box["page"]], [1, 1])
        self.assertIsNone(self.box["reqs0"])

    def test_presence(self):
        self.assertEqual(self.test["cmd"], "cmd_if")
        self.assertEqual(self.test["reqs"], [g.flag("G1322")])
        self.assertEqual(self.guide, g.narrate("(Kitsuki Gendo can decipher this label.)"))
        self.assertEqual(self.menu["cmd"], "cmd_choices")
        self.assertEqual([self.menu["text0"], self.menu["text1"]], ["Discern with Gendo.", "Leave it."])
        self.assertEqual(self.decline, [])
        self.assertEqual(self.empty, g.narrate("(The lining is folded back. The box is empty.)"))

    def test_label_before_sorting(self):
        label, read, clue, sort, turn, release, stow, claim, grant, stored = self.accept
        self.assertEqual([label, read, sort, turn], [
            g.script('::Rokugan.misfiledBeat("label");'), {"cmd": "cmd_wait", "time": 1690},
            g.script('::Rokugan.misfiledBeat("sort");'), {"cmd": "cmd_wait", "time": 2150}])
        self.assertEqual(clue["name"], "Kitsuki Gendo")
        self.assertIn("Three years", clue["text"])
        self.assertIn("Three dots", clue["text"])
        self.assertEqual(release, g.script("::rpgstage.searchpush = 0;"))
        self.assertEqual(stow, g.script("W = ::Rokugan.stowPaperOverflow();"))
        receipt = g.got("I280", "Old Paper", 3)[1]
        self.assertEqual(stored, g.if_([g.flag("W")], [
            g.narrate("Got Old Paper x3. The extra went into storage.")], [receipt]))
        self.assertEqual(claim, g.setf("G1679"))
        self.assertEqual([grant, receipt], g.got("I280", "Old Paper", 3))
        self.assertEqual(grant["cmd"], "cmd_itemop")

    def test_original_voice(self):
        lines = json.loads((PROJ / "resource/voice_en/index.json").read_bytes())["lines"]
        self.assertEqual(self.narration["name"], "")
        self.assertEqual(key("", self.narration["text"]), "-1724777316")
        self.assertIn("-1724777316", lines)

    def test_generator(self):
        class Height:
            def __getitem__(self, point):
                return 9
        m = SimpleNamespace(hgt=Height(), mid="M508")
        events = g.Events(m)
        events.n = 10
        with patch.object(g, "fill"), patch.dict(g.DOOR_EV):
            g.doji_stacks(m, events)
        rebuilt = events.ev["#15#"]
        self.assertEqual(rebuilt["page"], self.box["page"])
        self.assertEqual(rebuilt["reqs0"], self.box["reqs0"])
        self.assertEqual([a + 4 for a in rebuilt["pos"][::2]], self.box["pos"][::2])


if __name__ == "__main__":
    unittest.main()
