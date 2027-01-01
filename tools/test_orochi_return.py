"""Exercise the two departures on original and completed saves without running the engine."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest

import orochi_return
import storm_witness
from pack_voices import key


PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
STOPS = (("M445", 21, 0), ("M445", 501, 0), ("M491", 6, 1), ("M491", 6, 2))


def active(room, number, flags):
    def allowed(reqs):
        return all(test["op"] == "==" and flags[test["lvar"]] == test["rvar"]
                   for test in reqs or [])

    event = room["event"][f"#{number}#"]
    if allowed(event.get("reqs0")):
        for page in reversed(event["page"]):
            if allowed(page["reqs"]):
                commands = page["cmdblock"]
                if commands[0]["cmd"] == "cmd_if":
                    return commands[0]["cmdblocks"][0 if allowed(commands[0]["reqs"]) else 1]
                return commands
    return None


class ReturnToTheCraneSea(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (PROJECT / "data/map.json").open(encoding="utf-8") as stream:
            world = json.load(stream)
        cls.old = {mid: orochi_return.original(storm_witness.original(world[mid], mid), mid) for mid in ("M445", "M491")}
        cls.new = deepcopy(cls.old)
        orochi_return.stage(cls.new)

    def test_history_and_speaker_order(self):
        for bits in product((False, True), repeat=5):
            flags = dict(zip(("G1801", "G1207", "G1220", "G1221", "G1222"), bits))
            modern, cleared, _, calm, _ = bits
            for mid, number, available in (("M445", 21, cleared), ("M445", 501, modern and not cleared),
                                            ("M491", 6, modern or cleared)):
                with self.subTest(flags=flags, mid=mid, number=number):
                    before = active(self.old[mid], number, flags)
                    now = active(self.new[mid], number, flags)
                    if not available or not calm:
                        self.assertEqual(now, before)
                    elif mid == "M445":
                        self.assertEqual([c["name"] for c in before[:-1]], ["", "Sailor", "Ship's master", ""])
                        self.assertEqual(len(now), 1)
                        self.assertEqual(now[0]["text0"], "Sail out on calm seas. (Two days)")
                    else:
                        self.assertIn("Something enormous", before[0]["text"])
                        self.assertEqual(len(now), 1)
                        self.assertEqual(now[0]["text0"], "Cross the calm water.")

    def test_fades_choices_and_voice_bindings(self):
        voices = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        for mid, number, ix in STOPS:
            event = f"#{number}#"
            original = self.old[mid]["event"][event]["page"][ix]["cmdblock"]
            guard, = self.new[mid]["event"][event]["page"][ix]["cmdblock"]
            self.assertEqual(guard["reqs"], [{"lvar": "G1221", "op": "==", "rvar": True}])
            (returning,), first = guard["cmdblocks"]
            self.assertEqual(first, original)
            self.assertEqual(returning, dict(first[-1], text0=returning["text0"]))
            sail, decline = returning["cmdblocks"]
            self.assertEqual([c["time"] for c in sail[:-1]], [1200, 1200, 1600, 1800])
            self.assertEqual(sail[-1]["dest"]["mapid"], "M491" if mid == "M445" else "M464")
            self.assertEqual((returning["text1"], decline), ("Not now.", []))
            self.assertEqual([key(c["name"], c["text"]) in voices for c in first[:-1]],
                             [True, True, True, False] if mid == "M445" else [True])

    def test_partial_rebuild_and_shared_pages(self):
        for mid, left, right in (("M445", (21, 0), (501, 0)), ("M491", (6, 1), (6, 2))):
            room = deepcopy(self.old[mid])
            events = room["event"]
            a, b = (events[f"#{num}#"]["page"][ix] for num, ix in (left, right))
            self.assertEqual(a["cmdblock"], b["cmdblock"])
            b["cmdblock"] = a["cmdblock"]
            for _ in range(2):
                orochi_return.stage({mid: room})
                self.assertEqual(room, self.new[mid])
            self.assertEqual(orochi_return.original(room, mid), self.old[mid])


if __name__ == "__main__":
    unittest.main()
