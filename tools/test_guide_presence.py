"""Forest companions leave at the flowers. A later camp visit must keep that objective."""
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import gen_maps as g

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent / "_tools/rpgcobo-tool/project"
PLUGIN = PROJECT / "plugin/rokugan"


def digest(event):
    encoded = json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(encoded.encode()).hexdigest()


class ForestGuide(unittest.TestCase):
    def test_guide_only_until_departure(self):
        rooms = json.loads((PROJECT / "data/map.json").read_bytes())
        import forest_fire
        fire = forest_fire.original(rooms["M451"])["event"]["#9#"]
        import pearl_road
        arrival = pearl_road.original(rooms["M452"])["event"]["#2#"]
        story = fire["page"][0]["cmdblock"][0]["cmdblocks"][0]
        glade = arrival["page"][0]["cmdblock"][0]["cmdblocks"][0]
        witness, = story[4]["cmdblocks"][0]
        self.assertEqual((witness["name"], witness["text"]), ("Stich'Kik", "...Kumo. Old-old Kumo."))
        escort = [g.flag("G1178"), g.flag("G1187", False)]
        self.assertEqual(story[4], g.if_(escort, [witness]))
        self.assertEqual(g.MAMORU[2]["reqs"], escort)
        self.assertEqual(glade[0], g.setf("G1187"))
        self.assertEqual(glade[6]["itemid"], "I443")
        farewell, = glade[8]["cmdblocks"]
        self.assertEqual(glade[8], g.if_([g.flag("G1178")], farewell))
        self.assertEqual(farewell[2]["reqs"], [g.flag("G051")])
        self.assertEqual(len(farewell), 4)
        self.assertEqual(g.GLADE[-2]["reqs"], [g.flag("G1178")])
        self.assertEqual(g.GLADE[-2]["cmdblocks"][0][2]["reqs"], farewell[2]["reqs"])
        active, = story[-1]["cmdblocks"][0]
        ordinary, unaccompanied = active["cmdblocks"]
        self.assertEqual(unaccompanied, [g.narrate("Continue to the glade."), g.setf("G1227", 178)])
        self.assertEqual(ordinary[1], dict(unaccompanied[1], desc="RT objective"))
        self.assertEqual(story[-1], g.if_([g.flag("G1187", False)], [
            g.if_([g.flag("G1178")], ordinary, unaccompanied)]))
        self.assertEqual(glade[-1], dict(g.setf("G1227", 179), desc="RT objective"))

        reg = (TOOLS / "_objectives.json").read_bytes()
        objs = json.loads(reg)
        self.assertEqual(objs[177], "The glade. Stich'Kik says it is close now. He has stopped talking.")
        self.assertEqual(objs[178], "The Empress waits beyond the flowers.")
        trial = {"M451": {"event": {"#9#": [deepcopy(g.MAMORU[-1])]}},
                 "M452": {"event": {"#2#": [deepcopy(g.GLADE[-1])]}}}

        def temporary(path, mode="r", **opts):
            if "w" in mode:
                self.assertIn(Path(path).name, ("_objectives.json", "RokuganObjectives.sk"))
                return io.StringIO()
            self.assertEqual(Path(path).name, "_objectives.json")
            return io.StringIO(reg.decode())

        with patch.object(g, "open", temporary, create=True), patch.object(g.os.path, "exists", return_value=True):
            for _ in range(2):
                g.objective_pass(trial)
                self.assertEqual(trial["M451"]["event"]["#9#"], story[-1:])
                self.assertEqual(trial["M452"]["event"]["#2#"], glade[-2:])

        # Unwrap just the three conditions. Both conversations, plaque and recordings must match.
        story[4] = witness
        story[-1:] = ordinary
        glade[8:9] = farewell
        self.assertEqual(digest(fire), "da655a1116d99eb3361e62eff05dce7cfcda7c66c2c5e33654f29d7fdd00f953")
        self.assertEqual(digest(arrival), "bf7e9a2bea0a730e60bdb36fc7d862be12e734ab286336459b174ac452bf3881")

    def test_prior_objective_is_display_only(self):
        journal = (PLUGIN / "RokuganJournal.sk").read_bytes().decode()
        hud = (PLUGIN / "RokuganHUD.sk").read_bytes().decode()
        first = journal.index('if( focus) return focus[1];', journal.index("::Rokugan.journalMainText"))
        last = journal.index('return (oi >= 0', first)
        stale = journal.index('if( oi == 177 && ::rpgvar["G1187"]) return objs[178];', first)
        guide = journal.index('if( oi == 177 && !::rpgvar["G1178"]) return "Continue to the glade.";')
        self.assertLess(first, stale)
        self.assertLess(stale, guide)
        self.assertLess(guide, last)
        self.assertNotIn('["G1227"] =', journal[first:last])
        self.assertIn('if( !tr && oi == 177 && (!::rpgvar["G1178"] || ::rpgvar["G1187"])) '
                      'tr = ["Story", this.journalMainText()];', hud)


if __name__ == "__main__":
    unittest.main()
