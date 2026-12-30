"""At the web only a present guide may answer. The warning and fight always remain."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"


class SilkGuide(unittest.TestCase):
    def test_reply_only_with_the_scout(self):
        rooms = json.loads((PROJECT / "data/map.json").read_bytes())
        import pearl_road
        room = pearl_road.original(rooms["M449"])["event"]
        visit = room["#6#"]
        story = visit["page"][0]["cmdblock"][0]["cmdblocks"][0]
        escort = [g.flag("G1178"), g.flag("G1187", False)]
        self.assertEqual(room["#8#"]["reqs0"], escort)
        spoken, = story[2]["cmdblocks"][0]
        self.assertEqual(story[2], g.if_(escort, [spoken]))
        self.assertEqual(g.SHIN_A[1], g.if_(escort, [
            g.say("Stich'Kik", "(behind Natsuko's leg) Her pets. Her pets-pets.")]))
        self.assertEqual(story[3]["text"], "(Kumo brood: weak to Fire. The oni spawn: weak to Jade.)")
        self.assertEqual(story[4]["gid"], 164)
        story[2] = spoken
        self.assertEqual(sha256(json.dumps(visit, sort_keys=True, separators=(",", ":"),
                                          ensure_ascii=False).encode()).hexdigest(),
                         "fa0d80ccef52375cc664776cace95a41dbbe805cd9618a62f3722996b9bc6d50")


if __name__ == "__main__":
    unittest.main()
