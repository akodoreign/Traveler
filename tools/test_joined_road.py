"""At the reunion, describe the roster that actually left the eight roads."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
import gen_maps as g
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "07369e7e63ce47bac61e29643b815ad3c508ea918afa8e798a691323afcf6764"


class JoinedRoad(unittest.TestCase):
    def test_reunion_summary(self):
        data = json.loads((PROJECT / "data/map.json").read_bytes())
        from roads_together import original as recover
        import forest_march
        plain = forest_march.original(data["M444"], "M444")
        route = recover(plain["event"], "M444")["#3#"]
        intro = data["M120"]["event"]["#500#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        body = route["page"][1]["cmdblock"][0]["cmdblocks"][0]
        road, = [c for c in body if c.get("reqs") == [g.flag("G1801")]]
        path = road["cmdblocks"][1]
        at, = [i for i, c in enumerate(path) if c.get("reqs") == [g.flag("G1160", 0)]]
        check = path[at]
        self.assertEqual(g.F01_ROAD[0]["cmdblocks"][1][-2], check)
        gathered, old = check["cmdblocks"]
        self.assertEqual(gathered, [g.narrate("${::Rokugan.fSummary( true)}")])
        self.assertIn(gathered[0], intro)
        self.assertEqual(old[1], g.narrate("${::Rokugan.fSummary()}"))
        self.assertEqual(str(key("", old[0]["text"])), "-2102172972")
        self.assertNotIn(check, road["cmdblocks"][0])
        self.assertTrue(any("::Rokugan.fJoinAll();" in c.get("code", "") for c in path[:at]))
        self.assertTrue(any(c == g.setf("G1162") for c in path[:at]))
        self.assertTrue(any(c.get("lvar") == "G1227" and c["rvar"] == 174 for c in path[at + 1:]))
        path[at:at + 1] = deepcopy(old)
        original = {"M444": {"event": {"#3#": route}}}
        self.assertEqual(sha256(json.dumps(original, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest(), ORIGINAL)


if __name__ == "__main__":
    unittest.main()
