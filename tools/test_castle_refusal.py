"""The two castle conversations keep separate outcomes and a shared deadline."""
import hashlib
import json
import unittest
from copy import deepcopy
from pathlib import Path

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "82e7c473ebaf679e7d512cea2fb056d58de95b59acad0d657d0fb5cdf82211b8"
HINT = "(You can send tea to the court for 50 zeni from the mat at the end of the corridor.)"


def charm(e):
    start, branch = e["page"][0]["cmdblock"]
    select, = branch["cmdblocks"][0]
    attempt, = select["cmdblocks"][1]
    return start, branch, select, attempt


class CastleVisitors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = json.loads((PROJECT / "data/map.json").read_bytes())["M207"]["event"]

    def test_role_and_deadline(self):
        prior = {}
        for eid, who, model, done, odds in (
                ("#6#", "Akodo Seoko", "EP469", "G317", 55),
                ("#7#", "Akodo Tatanko", "EP470", "G318", 45)):
            e = prior[eid] = deepcopy(self.room[eid])
            self.assertEqual(e["mdlid"], model)
            self.assertEqual(e["reqs0"], [g.flag("G316"), g.flag("G320", False)])
            start, branch, select, attempt = charm(e)
            self.assertEqual(start, g.in_party("P101"))
            self.assertEqual(branch["reqs"], [g.flag("W"), g.flag("G329", False)])
            self.assertEqual(e["page"][1]["reqs"], [g.flag(done)])
            self.assertEqual(branch["cmdblocks"][1], e["page"][1]["cmdblock"])
            self.assertEqual(branch["cmdblocks"][1], select["cmdblocks"][0])
            self.assertEqual(attempt["reqs"], [{"lvar": "G342", "op": "<=", "rvar": 0}])
            stop, enter = attempt["cmdblocks"]
            self.assertEqual(stop[0]["name"], who)
            self.assertEqual(stop[1]["text"], HINT)
            self.assertEqual(enter[0]["name"], "Kakita Rensei")
            self.assertEqual(enter[1]["code"], "W = ::Rokugan.roll( %d);" % odds)
            win, lose = enter[2]["cmdblocks"]
            self.assertEqual(win[-1], g.setf(done))
            self.assertEqual(win.pop(-2), g.script("::rpgstage.searchpush = 0;"))
            self.assertEqual(lose[1], g.setf("G342", 1, "-="))
            self.assertEqual(win[0]["name"], who)
            branch["reqs"].pop()
            stop[1]["text"] = "(Make amends at the inn.)"
        before = {"M207": {"event": prior}}
        raw = json.dumps(before, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), ORIGINAL)
        index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        self.assertNotIn(str(key("", HINT)), index)

    def test_rebuild(self):
        for _ in range(2):
            authored = g.make("M207")[1].ev
            for n in ("#6#", "#7#"):
                e = authored[n]
                if n == "#6#":
                    # The ordinary dialogue pass expands Seoko's first reply.
                    line = charm(e)[3]["cmdblocks"][1][2]["cmdblocks"][0][0]
                    self.assertEqual(line["text"], "Certainty is worse.")
                    line["text"] = ("It says Heaven decides. My father thinks Heaven sounds like him. "
                                    "Certainty is worse than cruelty, Kakita-san.")
                self.assertEqual(e, self.room[n])


if __name__ == "__main__":
    unittest.main()
