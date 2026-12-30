"""Verify roster-sensitive O175 guidance without changing scripts for the abbot, guests or lodging."""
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
ORIGINAL = "116ff21c45d22afe70dfeece206b3952bd333f9862028a40a602d0aab879a02d"


class StockadeNote(unittest.TestCase):
    def test_both_rosters_keep_the_gate(self):
        data = json.loads((PROJECT / "data/map.json").read_bytes())
        from shrine_welcome import original
        evt = original(data["M445"]["event"])["#2#"]
        page = evt["page"][1]["cmdblock"][0]["cmdblocks"][0]
        at, = [i for i, c in enumerate(page) if c.get("reqs") == [g.flag("G1160", 0)]]
        joined, split = page[at]["cmdblocks"]
        note = joined[0]["text"]
        self.assertEqual(joined, [g.narrate(note), g.setf("G1227", 175)])
        self.assertIn("seven waves", note)
        self.assertNotIn("parties", note)
        self.assertIn("the parties change places", split[0]["text"])
        self.assertEqual(split[1], dict(joined[1], desc="RT objective"))
        self.assertEqual(page[at - 1], g.setf("G1172"))
        self.assertEqual(page[at + 1]["text0"], "Rest and save.")
        self.assertEqual(page[at + 1]["text1"], "Not now.")

        # Run two actual objective passes in memory. No registry writes on disk.
        reg = (TOOLS / "_objectives.json").read_bytes()
        objs = json.loads(reg)
        registered = split[0]["text"].split(": ", 1)[1]
        self.assertEqual(objs[174], registered[:1].upper() + registered[1:])
        trial = {"M445": {"event": {"#2#": [deepcopy(g.F01_GATE[-2])]}}}
        def temporary(path, mode="r", **opts):
            if "w" in mode:
                self.assertIn(Path(path).name, ("_objectives.json", "RokuganObjectives.sk"))
                return io.StringIO()
            self.assertEqual(Path(path).name, "_objectives.json")
            return io.StringIO(reg.decode())
        with patch.object(g, "open", temporary, create=True), patch.object(g.os.path, "exists", return_value=True):
            for _ in range(2):
                g.objective_pass(trial)
                self.assertEqual(trial["M445"]["event"]["#2#"][0], page[at])

        page[at:at + 1] = split
        baseline = {"M445": {"event": {"#2#": evt}}}
        self.assertEqual(sha256(json.dumps(baseline, ensure_ascii=False, sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest(), ORIGINAL)

        journal = (PLUGIN / "RokuganJournal.sk").read_bytes().decode()
        hud = (PLUGIN / "RokuganHUD.sk").read_bytes().decode()
        self.assertIn('if( oi == 174 && !this.fBits()) return "' + note + '";', journal)
        self.assertIn('if( !tr && oi == 174 && !this.fBits()) tr = ["Story", this.journalMainText()];', hud)


if __name__ == "__main__":
    unittest.main()
