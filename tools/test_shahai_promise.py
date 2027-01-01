"""Check both stair decisions and the forced departure against the valley callback."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import shahai_promise as promise
from pack_voices import key


PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"


def scene(room, event):
    return room["event"][f"#{event}#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


class Promise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.old = promise.original(maps["M411"])
        cls.new = {"M411": deepcopy(cls.old), "M413": maps["M413"]}
        promise.stage(cls.new)
        cls.index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_single_choice_label(self):
        expected = deepcopy(self.old)
        menu = scene(expected, 9)[6]["cmdblocks"][0][0]
        self.assertEqual(menu["text1"], "Keep her close.")
        menu["text1"] = "Keep her close. Promise a rice cake."
        replay = deepcopy(self.new)
        promise.stage(replay)
        self.assertEqual(replay, self.new)
        self.assertEqual(replay["M411"], expected)
        self.assertEqual(promise.original(expected), self.old)

    def test_three_histories(self):
        stair = scene(self.new["M411"], 9)
        home = scene(self.new["M413"], 2)
        for met, keep in ((False, False), (True, False), (True, True)):
            with self.subTest(met=met, keep=keep):
                menu = stair[6]["cmdblocks"][int(not met)][0]
                self.assertEqual(len(menu["cmdblocks"]), 2 if met else 1)
                choice = menu["cmdblocks"][int(keep)]
                self.assertEqual("rice cake" in menu[f"text{int(keep)}"], keep)
                self.assertEqual(any(c.get("lvar") == "G1028" and c.get("rvar") for c in choice), keep)
                if not keep:
                    self.assertEqual([key(c["name"], c["text"]) for c in choice[:3]],
                                     ["326325568", "-734652343", "1179378331"])
                # Scene cues between branches must not move the award to the
                # wrong playthrough. Check the actual branch flags in order.
                flags = {"G1000": met, "G1028": keep}
                branches = [c for c in home if c["cmd"] == "cmd_if"
                            and any(q["lvar"] in flags for q in c["reqs"])]
                self.assertEqual([c["reqs"] for c in branches], [
                    [{"lvar": "G1000", "op": "==", "rvar": True}],
                    [{"lvar": "G1028", "op": "==", "rvar": True}],
                    [{"lvar": "G1028", "op": "==", "rvar": False}],
                ])
                follow = []
                for branch in branches:
                    check, = branch["reqs"]
                    arms = branch["cmdblocks"]
                    if flags[check["lvar"]] == check["rvar"]:
                        follow.extend(arms[0])
                    elif len(arms) > 1:
                        follow.extend(arms[1])
                self.assertFalse(any(c.get("itemid") == "I416" for c in stair + home))
                grants = [c for c in choice + follow if c.get("itemid") == "I416"]
                self.assertEqual([(c["cmd"], c["op"], c["num"]) for c in grants],
                                 [("cmd_itemop", 0, 1)])
                for block, award in ((choice, keep), (follow, not keep)):
                    self.assertEqual([c["num"] for c in block if c.get("itemid")=="I416"], [1] if award else [])
                for block in (choice, follow):
                    actions = [c["code"] for c in block
                               if c.get("code", "").startswith("::Rokugan.ironFork(")]
                    if grants[0] in block:
                        self.assertEqual(actions, [
                            f'::Rokugan.ironFork("{cue}");' for cue in ("show", "take", "end")
                        ])
                        # The original inventory command must follow the release.
                        grant_at = block.index(grants[0])
                        self.assertGreater(grant_at, 0)
                        self.assertEqual(block[grant_at - 1].get("code"), actions[-1])
                    else:
                        self.assertFalse(actions)
                callback = [key(c["name"], c["text"]) for c in follow if "rice" in c.get("text","").lower()]
                self.assertEqual(callback, ["384043597", "-1336611443"] if met else [])
                self.assertTrue(all(h in self.index for h in callback))
                self.assertEqual(any("her own" in c.get("text", "") for c in follow), keep)


if __name__ == "__main__":
    unittest.main()
