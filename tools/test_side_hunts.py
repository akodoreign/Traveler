"""Verify the hunt and hand-in gates on the installed side quests."""
import json
from pathlib import Path
import unittest

import gen_maps as gm


class SideHunts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(gm.PROJ) / "data/map.json"
        cls.maps = json.loads(path.read_bytes())
        cls.hunts = []
        for q in gm.SIDE_QUESTS:
            key, mid = q[0], q[9]
            taken, hunted, done = gm.SQ_FLAGS[key]
            guards = [gm.flag(hunted, False), gm.flag(taken)]
            event, = [e for e in cls.maps[mid]["event"].values()
                      if any(p.get("reqs") == guards for p in e.get("page", []))]
            cls.hunts.append((q, event))

    def test_generator_matches_installed_hunts(self):
        self.assertGreaterEqual(len(self.hunts), 9)
        for q, event in self.hunts:
            with self.subTest(quest=q[0]):
                mid = q[9]
                road = gm.MapSpec(mid, "test", 200, 100)
                ev = gm.Events(road)
                gm.side_quest_events(road, ev, mid)
                self.assertIn(event["page"], [e["page"] for e in ev.ev.values()])
                self.assertEqual(event["page"][1]["trigger"], 6)
                # The engine silently treats a nonexistent group as a win.
                groups = {g["gid"] for g in self.maps[mid]["encount"] if g["enemies"]}
                self.assertTrue(set(q[10]) <= groups)

    def test_only_last_victory_opens_reward(self):
        for q, event in self.hunts:
            with self.subTest(quest=q[0]):
                taken, hunted, done = gm.SQ_FLAGS[q[0]]
                hunt = event["page"][1]
                guard, = hunt["cmdblock"]
                self.assertEqual(guard["reqs"], hunt["reqs"])
                body, = guard["cmdblocks"]
                self.assertEqual(body[0]["cmd"], "cmd_showmsg")
                rest = body[1:]
                for gid in q[10]:
                    fight, check = rest
                    self.assertEqual(fight, gm.battle(q[9], gid))
                    self.assertEqual(check["cmd"], "cmd_if")
                    self.assertEqual(check["reqs"], [gm.flag("RESULT", 1)])
                    # A loss (-1) or retreat (0) ends the sequence with no flag write.
                    rest, = check["cmdblocks"]
                complete, message = rest
                self.assertEqual(complete, gm.setf(hunted))
                self.assertIn(q[2], message["text"])
                pages = [p for e in self.maps[q[3]]["event"].values() for p in e.get("page", [])]
                self.assertIn([gm.flag(hunted), gm.flag(done, False)], [p.get("reqs") for p in pages])

    def test_ordinary_scenes_still_mark_on_entry(self):
        ev = gm.Events(gm.MapSpec("M102", "test", 16, 16))
        ev.scene(3, 3, "G000", [gm.narrate("A visitor arrives.")])
        block = ev.ev["#1#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(block[0], gm.setf("G000"))


if __name__ == "__main__":
    unittest.main()
