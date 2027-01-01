"""The archive hint and the two letters in Lady Sanae's rooms."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import apply_dialog_fixes as fixes
import checkpoint_objectives as cp
import gen_maps as g
from pack_voices import key

ORIGINAL = "8504630f99e951ee202f9be73f92ccacd6290f4da79193cdf6bc4d3b9fb86f07"
PROJ = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
HINTS = ["815121936", "232674600"]
DIRECTIONS = ["(The archives are on the third floor of the keep.)", "(The old kabuki stage is in the north garden.)"]


def eligible(terms, flags):
    return all(t["op"] == "==" and flags[t["lvar"]] == t["rvar"] for t in terms or [])


def scene(event):
    return event["page"][1]["cmdblock"][0]["cmdblocks"][0]


def voice(cmd):
    return key(cmd["name"], cmd["text"])


class Suite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ev = json.loads((PROJ / "data/map.json").read_bytes())["M507"]["event"]
        import masanori_letter
        import screen_tea
        maps = json.loads((PROJ/"data/map.json").read_bytes())
        _, hints = screen_tea.before_tea(maps)
        cls.e = {"#13#": masanori_letter.original(ev), "#15#": hints}
        cls.idx = json.loads((PROJ / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_sanae(self):
        site = self.e["#15#"]
        for admitted, copy, played, finished, present, reserve in product((False, True), repeat=6):
            flags = dict(G417=admitted, G425=copy, G426=played, G434=finished, G1321=present, G1160=2 if reserve else 0)
            page = next((p for p in reversed(site["page"]) if eligible(p["reqs"], flags)), None)
            visible = admitted and not (played or finished)
            self.assertEqual(eligible(site["reqs0"], flags), visible)
            self.assertEqual(page is not None, visible)
            if not visible:
                continue
            self.assertEqual(page["trigger"], 2)
            msg, = page["cmdblock"]
            self.assertEqual(msg["cmd"], "cmd_showmsg")
            if present:
                self.assertEqual(msg["name"], "Doji Sanae")
                self.assertEqual(voice(msg), HINTS[copy])
                self.assertIn(voice(msg), self.idx)
            else:
                self.assertEqual((msg["name"], msg["text"]), ("", DIRECTIONS[copy]))
                self.assertNotIn(voice(msg), self.idx)

    def test_challenge(self):
        cmds = scene(self.e["#13#"])
        choice, letter, reply = cmds[5], cmds[8], cmds[9]
        self.assertEqual((choice["text0"], choice["text1"]), ("Hand it over.", "Refuse."))
        for option in (0, 1):
            hand = option == 0
            branch = choice["cmdblocks"][option]
            flags = {"G429": False}
            for c in branch:
                if c["cmd"] == "cmd_compute":
                    flags[c["lvar"]] = c["rvar"]
            self.assertEqual(flags["G429"], hand)
            self.assertEqual([c["itemid"] for c in branch if c["cmd"] == "cmd_itemop"], ["I147"] if hand else [])
            note, = letter["cmdblocks"][int(not eligible(letter["reqs"], flags))]
            self.assertEqual(voice(note), ("-695687514", "-1873022767")[option])
            self.assertIn(voice(note), self.idx)
            addressed = "to his son" in note["text"]
            self.assertEqual(addressed, not hand)
            self.assertEqual(eligible(reply["reqs"], flags), addressed)
            self.assertEqual(len(reply["cmdblocks"]), 1)
        reaction, = reply["cmdblocks"][0]
        self.assertEqual((voice(reaction), reaction["emo"], reaction["zoom"]), ("1669671127", "sad", True))
        self.assertIn(voice(reaction), self.idx)
        self.assertEqual(cmds[14], cp.marker(1237))
        self.assertEqual(cmds[16], cp.marker(0))
        self.assertEqual(cp.continuation("M507", cmds[17:]), 1237)

    def test_original_pages(self):
        # Project the guarded reply, guest directions and later duel hint back
        # to the original events without weakening the canonical digest.
        import iaijutsu_advice
        events = deepcopy(self.e)
        cmds = scene(events["#13#"])
        cmds[9] = cmds[9]["cmdblocks"][0][0]
        self.assertEqual(cmds[12]["text"], iaijutsu_advice.CHALLENGE)
        original, = (cmd for cmd in g.S04_CR4 if cmd.get("cmd") == "cmd_showmsg" and voice(cmd) == "1520337134")
        cmds[12]["text"] = original["text"]
        hint = events["#15#"]
        hint["reqs0"] = None
        hint["page"] = hint["page"][:2]
        hint["page"][0]["reqs"] = None
        hint["page"][1]["reqs"] = [g.flag("G425")]
        content = json.dumps(events, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(sha256(content.encode()).hexdigest(), ORIGINAL)

    def test_generator(self):
        model = SimpleNamespace(hgt={(42, 72): 9, (41, 78): 9, (36, 70): 9, (44, 66): 9, (41, 72): 9})
        ev = g.Events(model)
        ev.n = 10
        with patch.object(g, "fill"):
            g.doji_suite(model, ev)
        self.assertEqual({**ev.ev["#15#"], "pos": self.e["#15#"]["pos"]}, self.e["#15#"])
        # The normal script pass changes the words and the close-up after generation.
        reply = scene(ev.ev["#13#"])[9]
        msg, = reply["cmdblocks"][0]
        self.assertTrue(any(any(c is msg for c in block) for block in fixes.blocks(ev.ev)))
        fx, = [row for row in fixes.FIXES if row[:3] == ("set", "M507", msg["text"])]
        msg.update(fx[3])
        self.assertEqual(reply, scene(self.e["#13#"])[9])


if __name__ == "__main__":
    unittest.main()
