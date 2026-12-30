"""Cove Fort's posts, including late visits with Captain Kakita ashore elsewhere."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "723275fc947542d0b50329de4152f3b234abcd1b02346f4d95c952039e11ed77"


def use(event, state, take):
    messages = []
    pages = event["page"]
    queued = list(pages[int(state["G408"])]["cmdblock"])
    while queued:
        command = queued.pop(0)
        kind = command["cmd"]
        if kind == "cmd_choices":
            queued[:0] = command["cmdblocks"][int(not take)]
        elif kind == "cmd_if":
            assert command["reqs"] == [g.flag("G1321")]
            queued[:0] = command["cmdblocks"][int(not state["G1321"])]
        elif kind == "cmd_showmsg":
            messages.append(command["text"])
        elif kind == "cmd_itemop":
            assert command["itemid"] == "I272" and command["num"] == 2 and command["op"] == 0
            state["I272"] += 2
        elif kind == "cmd_script":
            assert command == g.script("::rpgstage.searchpush = 0;")
            state["pressed"] = False
        else:
            assert command == g.setf("G408") and not state["pressed"]
            state["G408"] = True
    return messages


class CoveLookout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = json.loads((PROJECT / "data/map.json").read_bytes())["M222"]
        import cove_posts
        cls.lookout = cove_posts.original(cls.map)["event"]["#5#"]
        cls.voices = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_source_and_signature(self):
        previous = deepcopy(self.lookout)
        generated = g.cove_fort()[1].ev["#5#"]
        self.assertEqual(previous["page"], generated["page"])
        self.assertEqual(previous["pos"], [97, 4, 32, 2])
        pages = previous["page"]
        self.assertEqual(pages[0]["trigger"], 1)
        self.assertEqual(pages[1]["reqs"], [g.flag("G408")])
        menu = pages[0]["cmdblock"][1]
        self.assertEqual((menu["text0"], menu["text1"]), ("Climb the posts. (Athletics)", "Leave it."))
        take, leave = menu["cmdblocks"]
        self.assertEqual(leave, [])
        branch = take[0]
        self.assertEqual(branch["reqs"], [g.flag("G1321")])
        (original,), (visitor,) = branch["cmdblocks"]
        self.assertEqual(key(original["name"], original["text"]), "535529742")
        self.assertIn("535529742", self.voices)
        self.assertEqual(visitor["text"], "You haul yourself up the posts. A pirate's stash lies on the platform.")
        self.assertEqual(key(visitor["name"], visitor["text"]), "519951683")
        self.assertNotIn("519951683", self.voices)
        take[0] = original
        self.assertEqual(take.pop(-2), g.script("::rpgstage.searchpush = 0;"))
        stamp = json.dumps(previous, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
        self.assertEqual(sha256(stamp).hexdigest(), ORIGINAL)

    def test_decline_climb_check_again(self):
        for actor, prior, switch in product(("visitor", "reserve", *range(8)), (False, True), (False, True)):
            state = dict(G408=prior, I272=7, G1160=2 if actor == "reserve" else 0, G1321=isinstance(actor, int))
            state.update(pressed=True)
            before = state.copy()
            initial = use(self.lookout, state, False)
            self.assertEqual(state, before)
            self.assertEqual(len(initial), 1)
            if switch:
                state["G1321"] = not state["G1321"]
            initial = use(self.lookout, state, True)
            self.assertTrue(state["G408"])
            self.assertEqual(state["I272"], 7 if prior else 9)
            if not prior:
                self.assertEqual(len(initial), 3)
                self.assertEqual(initial[1].startswith("Rensei goes up"), state["G1321"])
                self.assertEqual(initial[1].startswith("You haul yourself up"), not state["G1321"])
                self.assertEqual(initial[2], "Got Pirate Charm x2.")
                self.assertFalse(state["pressed"])
            state.update(pressed=True)
            loaded = json.loads(json.dumps(state))
            repeat = use(self.lookout, loaded, True)
            self.assertEqual(repeat, ["The lookout. Nothing left on the platform but gull feathers."])
            self.assertEqual(loaded, state)
            if prior:
                self.assertEqual(initial, repeat)


if __name__ == "__main__":
    unittest.main()
