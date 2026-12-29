"""On either shore, the chart and the actor's presence are independent."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

import gen_maps as g
import tide_events as tides
from pack_voices import key

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
ORIGINAL = "1be397cce5b1a3c7a2186ae47593587cb6276920afc43518ee1e90f5476306ed"


class Bridgehead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.shore = data["M236"]["event"]
        cls.index = json.loads((PROJECT / "resource/voice_en/index.json").read_bytes())["lines"]
        cls.sides = [("#3#", "Crab", 16), ("#4#", "Crane", 69.5)]

    def test_no_chart_first_wait_and_original_shores(self):
        initial = {}
        for eid, side, x in self.sides:
            ev = deepcopy(self.shore[eid])
            initial[eid] = ev
            page, = ev["page"]
            self.assertEqual(page["trigger"], 5)
            condition, high, mark, transfer = page["cmdblock"]
            self.assertEqual(condition["code"], "W = ::Rokugan.tideLow();")
            self.assertEqual(high["reqs"], [g.flag("W", False)])
            self.assertEqual(mark, g.setf("G376"))
            self.assertEqual(transfer["dest"], {"mapid": "M212", "pos": [x, None, 10, 0]})
            news, choice = high["cmdblocks"][0]
            self.assertIn(side, news["text"])
            self.assertEqual((choice["text0"], choice["text1"]), ("Wait for low tide.", "Not now."))
            (chart, wait), (retreat, stop) = choice["cmdblocks"]
            self.assertEqual(wait["code"], "::Rokugan.tideWait( this);")
            self.assertEqual(stop["cmd"], "cmd_ret")
            self.assertEqual(retreat["pos"], [-1.5 if side == "Crab" else 1.5, 0])
            self.assertEqual(chart["reqs"], [g.flag("G363")])
            charted, uncharted = chart["cmdblocks"]
            self.assertFalse(charted)
            select, = uncharted
            self.assertEqual(select["reqs"], [g.flag("G1321")])
            (actor,), (visitor,) = select["cmdblocks"]
            for command, expected in ((actor, "-1403326965"), (visitor, "-1791951935")):
                self.assertEqual(key(command["name"], command["text"]), expected)
            self.assertIn("-1403326965", self.index)
            self.assertNotIn("-1791951935", self.index)
            self.assertIn("Rensei", actor["text"])
            self.assertNotIn("Rensei", visitor["text"])
            uncharted[0] = actor
        encoded = json.dumps({"M236": {"event": initial}}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(sha256(encoded.encode()).hexdigest(), ORIGINAL)

    def test_source_and_clock_conversion(self):
        raw = g.tide_submerged()[1].ev
        for eid, side, _ in self.sides:
            commands = self.shore[eid]["page"][0]["cmdblock"]
            self.assertEqual(raw[eid]["page"][0]["cmdblock"][:-1], commands[:-1])
            choice = tides.find(commands, "cmd_choices")
            self.assertEqual(tides.drowned(side, choice, commands[-1]), commands)
            earlier = deepcopy(commands)
            no_chart = tides.find(earlier, "cmd_choices")["cmdblocks"][0][0]["cmdblocks"][1]
            no_chart[0] = no_chart[0]["cmdblocks"][0][0]
            for _ in range(2):
                tides.update_wait(earlier)
                self.assertEqual(earlier, commands)


if __name__ == "__main__":
    unittest.main()
