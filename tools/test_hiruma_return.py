"""Check the approach from the towers, the keep and the lord's hall itself."""
from copy import deepcopy
import unittest

import hiruma_home
import hiruma_return
from pack_voices import key
from test_nezumi_guards import PROJECT, VO, load


def commands(world, room, event):
    return world[room]["event"][f"#{event}#"]["page"][0]["cmdblock"]


class HallDoor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps = load(PROJECT / "data/map.json")
        cls.world = {mid: maps[mid] for mid in ("M184", "M185", "M462", "M463")}
        cls.original = hiruma_return.original(cls.world["M185"], "M185")
        hiruma_home.stage(cls.world)
        hiruma_return.stage(cls.world)

    def test_visits(self):
        guard, menu = commands(self.world, "M185", 3)
        warning, original_menu = commands({"M185": self.original}, "M185", 3)
        self.assertEqual(menu, original_menu)
        self.assertEqual(guard["cmd"], "cmd_if")
        self.assertEqual(guard["reqs"], [dict(lvar="G1218", op="==", rvar=False)])
        self.assertEqual(key(warning["name"], warning["text"]), "-1609826957")
        self.assertIn("-1609826957", load(VO / "index.json")["lines"])
        self.assertNotIn("3", load(VO / "events.json").get("M185", {}))
        hall = self.world["M463"]["event"]
        self.assertEqual(hall["#2#"]["reqs0"], guard["reqs"])
        for mid, event, entry in (("M184", 2, [6, None, 10.5, 0]), ("M462", 4, [33, None, 16.5, 0]),
                                  ("M463", 1, [24, None, 13.5, 0])):
            move, = commands(self.world, mid, event)
            self.assertEqual(move["dest"], dict(mapid="M185", pos=entry))
            for met, won in ((False, False), (True, False), (True, True)):
                with self.subTest(mid=mid, met=met, won=won):
                    flags = {"G1217": met, "G1218": won}
                    def active(reqs):
                        return all(r["op"] == "==" and flags[r["lvar"]] == r["rvar"] for r in reqs)
                    speech = guard["cmdblocks"][0 if active(guard["reqs"]) else 1]
                    self.assertEqual(speech, [] if won else [warning])
                    self.assertEqual(active(hall["#3#"]["page"][1]["reqs"]), not met)
                    self.assertEqual([active(p["reqs"]) for p in hall["#4#"]["page"]], [met and not won, won])

    def test_choice_and_rebuild(self):
        staged = {"M185": deepcopy(self.original)}
        for _ in range(2):
            hiruma_return.stage(staged)
            self.assertEqual(staged["M185"], self.world["M185"])
        self.assertEqual(hiruma_return.original(staged["M185"], "M185"), self.original)
        _, choice = commands(staged, "M185", 3)
        self.assertEqual((choice["text0"], choice["text1"]), ("Go in.", "Not yet."))
        (enter,), (back,) = choice["cmdblocks"]
        self.assertEqual(enter["dest"], dict(mapid="M463", pos=[20, None, 6, 0]))
        self.assertEqual((back["cmd"], back["movetype"], back["who"], back["pos"]),
                         ("cmd_move", "walk", 1, [0, -1.5]))
        other = {"M462": self.world["M462"]}
        snapshot = deepcopy(other)
        hiruma_return.stage(other)
        self.assertEqual(other, snapshot)


if __name__ == "__main__":
    unittest.main()
