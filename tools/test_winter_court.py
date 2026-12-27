"""Winter Court visits. Resolve the last matching page with native fallback semantics."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import castle_after as court


def selected(e, **flags):
    for i, p in reversed(list(enumerate(e["page"]))):
        q = p.get("reqs") or e.get("reqs" + str(i)) or []
        if all({"==": flags.get(r["lvar"], 0) == r["rvar"],
                ">=": flags.get(r["lvar"], 0) >= r["rvar"]}[r["op"]] for r in q):
            return i
    return None


class WinterCourt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((Path(court.PROJ) / "data/map.json").read_bytes())
        cls.halls = {m: data[m] for m in court.GONE}
        cls.siege = {m: data[m] for m in ("M500", "M501", "M502", "M503", "M535", "M536", "M538", "M539", "M541")}
        cls.garden = cls.halls["M538"]["event"]

    def test_rebuild(self):
        fresh = deepcopy(self.halls)
        del fresh["M538"]["event"]["#105#"]
        for m, ids in court.GONE.items():
            for k in ids:
                e = fresh[m]["event"][k]
                for p in e["page"]:
                    p["reqs"] = [r for r in p["reqs"] if r not in e["reqs0"]]
        for _ in range(2):
            court.guard_visits(fresh)
            self.assertEqual(fresh, self.halls)

    def test_generated_rooms(self):
        import gen_maps
        fresh = {mid: {"event": gen_maps.make(mid)[1].ev} for mid in court.GONE}
        court.guard_visits(fresh)
        for mid, keys in court.GONE.items():
            for key in keys:
                live = self.halls[mid]["event"][key]
                built = fresh[mid]["event"][key]
                self.assertEqual(live["reqs0"], built["reqs0"])
                self.assertEqual([p["reqs"] for p in live["page"]],
                                 [p["reqs"] for p in built["page"]])
        for key in ("#12#", "#105#"):
            self.assertEqual(self.garden[key], fresh["M538"]["event"][key])

    def test_siege_boundary(self):
        for mid, n in (("M541", 15), ("M501", 29), ("M502", 13), ("M503", 12)):
            event = self.siege[mid]["event"][f"#{n}#"]
            after = dict(G273=True, G287=True, G288=True, G289=True)
            self.assertIsNone(selected(event, **after))
            self.assertEqual(selected(event, G1644=True), 0)
            self.assertEqual(selected(event, G1644=True, **after), 1)
        door = self.siege["M541"]["event"]
        self.assertEqual(door["#9#"]["pos"][:3], door["#15#"]["pos"][:3])
        self.assertEqual(door["#9#"]["dest"]["mapid"], "M148")
        self.assertIn(dict(lvar="G1644", op="==", rvar=False), door["#9#"]["reqs0"])
        for i in range(10, 16):
            stone = self.siege["M500"]["event"][f"#{i}#"]
            self.assertIsNone(selected(stone, G248=True))
            self.assertIsNone(selected(stone, A=True))
            for page, state in enumerate(({}, dict(G248=True), dict(G248=True, A=True))):
                self.assertEqual(selected(stone, G1644=True, **state), page)

    def test_siege_visitors(self):
        for n, (mid, number) in enumerate((("M536", 9), ("M541", 14), ("M539", 15), ("M538", 14)), 1):
            guest = self.siege[mid]["event"][f"#{number}#"]
            flags = {f"G{232+n}": True}
            self.assertEqual(selected(guest, **flags), 0)
            self.assertIsNone(selected(guest, G232=n))
            self.assertEqual(selected(guest, G232=n, **flags), 1)
            self.assertIsNone(selected(guest, G232=n, G1644=True, **flags))
        for joined in (False, True):
            for n in (10, 87):
                actor = self.siege["M535"]["event"][f"#{n}#"]
                self.assertIsNone(selected(actor, G208=True, G1340=joined, G1644=True))
                self.assertEqual(selected(actor, G208=True, G1340=joined), 1 if joined == (n == 87) else None)

    def test_siege_rebuild(self):
        import gen_maps
        fresh = {mid: {"event": gen_maps.make(mid)[1].ev} for mid in self.siege}
        court.guard_siege(fresh)
        once = deepcopy(fresh)
        court.guard_siege(fresh)
        self.assertEqual(once, fresh)
        for mid, numbers in (("M541", [14, 15]), ("M500", range(9, 16)), ("M501", [29]),
                             ("M502", [13]), ("M503", [12]), ("M536", [9]), ("M538", [14]), ("M539", [15])):
            for n in numbers:
                key = f"#{n}#"
                self.assertEqual([p.get("reqs") for p in fresh[mid]["event"][key]["page"]],
                                 [p.get("reqs") for p in self.siege[mid]["event"][key]["page"]], (mid, n))

    def test_cast(self):
        for m, ids in court.GONE.items():
            for k in ids:
                e = self.halls[m]["event"][k]
                for p in e["page"]:
                    self.assertTrue(all(r in p["reqs"] for r in e["reqs0"]), (m, k))
        self.assertIsNone(selected(self.garden["#8#"], G202=True, G210=True, G216=True))
        self.assertEqual(selected(self.garden["#8#"], G202=True, G210=True), 2)
        self.assertIsNone(selected(self.halls["M541"]["event"]["#11#"], G211=2, G221=True))

    def test_kurako(self):
        sender = self.halls["M537"]["event"]["#8#"]
        receiver = self.halls["M501"]["event"]["#11#"]
        for done in (False, True):
            def visible(**gates):
                return [selected(e, G205=done, **gates) for e in (sender, receiver)]
            self.assertEqual(visible(), [None, 0] if done else [0, None])
            self.assertEqual(visible(G1644=True), [None, None])
            self.assertEqual(visible(G286=True), [None, None])

    def test_keiyomi(self):
        dancer, messenger, item = [self.garden[k] for k in ("#10#", "#12#", "#105#")]
        self.assertEqual(item["pos"][::2], dancer["pos"][::2])
        self.assertAlmostEqual(item["pos"][1] - dancer["pos"][1], .36)
        self.assertEqual(item["page"][0]["cmdblock"], dancer["page"][2]["cmdblock"][-3:-1])
        def visit(**gates):
            return [selected(e, G204=True, **gates) for e in (dancer, messenger, item)]
        self.assertEqual(visit(), [2, 0, None])
        self.assertEqual(visit(G231=True, NUM_I123=1), [1, 0, None])
        self.assertEqual(visit(G210=True), [None, 0, 0])
        self.assertEqual(visit(G210=True, G1644=True), [None, None, None])
        for gave in (True, False):
            self.assertEqual(visit(G210=True, G231=gave, NUM_I123=1), [None, 1, None])
            self.assertEqual(visit(G210=True, G231=gave, G228=True), [None, 2, None])
            self.assertEqual(visit(G210=True, G1644=True, NUM_I123=1, G231=gave), [None]*3)


if __name__ == "__main__":
    unittest.main()
