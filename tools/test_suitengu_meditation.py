"""M220 Suitengu meditation, including a visiting party without the chapter lead."""
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
WITH = "Rensei kneels and asks the sea to stay underneath, where it belongs. (MP restored.)"
WITHOUT = "You kneel and listen to the waves lap against the quay. (MP restored.)"


class Suitengu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entry = json.loads((PROJECT / "data/map.json").read_bytes())["M220"]["event"]["#26#"]
        import suitengu_step
        room = suitengu_step.original({"event": {"#26#": entry}}, "M220")
        cls.intro, cls.options = room["event"]["#26#"]["page"][0]["cmdblock"]
        cls.pray, cls.meditate, cls.leave = cls.options["cmdblocks"]

    def test_generator(self):
        _, events = g.crane_port()
        intro, options = events.ev["#26#"]["page"][0]["cmdblock"]
        self.assertEqual(self.intro, intro)
        self.assertEqual(self.meditate, options["cmdblocks"][1])

    def test_conditional(self):
        restore, party, reply = self.meditate
        self.assertEqual(restore, dict(cmd="cmd_hpmp", charaid="P000", cmdtgt=11, hp1=True, op=1, pid="MP", val=100))
        self.assertEqual(party, g.in_party("P101"))
        self.assertEqual(reply, g.if_([g.flag("W")], [g.narrate(WITH)], [g.narrate(WITHOUT)]))
        self.assertEqual(key("", WITH), "-1442395827")
        self.assertEqual(key("", WITHOUT), "-1599719617")

    def test_other_choices(self):
        self.assertEqual([self.options["text%d" % n] for n in range(3)],
                         ["Pray. (Draw out fresh Taint)", "Meditate. (Restore MP)", "Leave."])
        self.assertEqual(self.leave, [])
        cleanse, reply = self.pray
        self.assertEqual(cleanse, g.script("W = ::Rokugan.cleanseTaint();"))
        self.assertEqual(reply["reqs"], [dict(lvar="W", op=">=", rvar=1)])
        self.assertEqual([key("", c["text"]) for c in [self.intro, *[b[0] for b in reply["cmdblocks"]]]],
                         ["1182988642", "1043527515", "2126208440"])

    def test_other_shrines(self):
        ev = g.Events(g.MapSpec("TEST", "Shrine", 10, 10, base=g.STONEW, y=3))
        g.shrine_rites(ev, 0, 4, "Test shrine.", "A breath.")
        _, options = ev.ev["#1#"]["page"][0]["cmdblock"]
        self.assertEqual(options["cmdblocks"][1], [self.meditate[0], g.narrate("A breath. (MP restored.)")])


if __name__ == "__main__":
    unittest.main()
