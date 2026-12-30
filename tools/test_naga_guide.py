"""A scout still tied to the post or already gone cannot answer Sayo."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"


class NagaGuide(unittest.TestCase):
    def test_scout_only_on_this_trail(self):
        rooms = json.loads((PROJECT / "data/map.json").read_bytes())
        import pearl_road
        room = pearl_road.original(rooms["M447"])["event"]
        visit = room["#3#"]
        story = visit["page"][0]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(story[3]["reqs"], [g.flag("G1153")])
        self.assertEqual(g.NAGA_MARKS[2]["reqs"], story[3]["reqs"])
        escort = [g.flag("G1178"), g.flag("G1187", False)]
        self.assertEqual(room["#5#"]["reqs0"], escort)
        spoken, = story[5]["cmdblocks"][0]
        self.assertEqual(story[5], g.if_(escort, [spoken]))
        self.assertEqual(g.NAGA_MARKS[4], g.if_(escort, [
            g.say("Stich'Kik", "Snake-folk. Old-old. Not hers. (beat) Not anybody's.")]))
        story[5] = spoken
        self.assertEqual(sha256(json.dumps(visit, sort_keys=True, separators=(",", ":"),
                                          ensure_ascii=False).encode()).hexdigest(),
                         "0ab3802d166425bacb7417c4befb0b8200abc403e79e0b00938fe932c51d845c")


if __name__ == "__main__":
    unittest.main()
