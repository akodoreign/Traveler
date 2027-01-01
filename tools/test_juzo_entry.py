"""The M228 water carrier can walk through another resident's Check area."""
import json
from pathlib import Path
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/plugin/rokugan"


class WaterCarrier(unittest.TestCase):
    def test_one_request_on_every_round(self):
        town = json.loads((PLUGIN / "townlife/M228.json").read_bytes())
        role = [p for p in town["folk"] if p["id"] == 2]
        self.assertEqual(len(role), 1)
        self.assertEqual((role[0]["name"], role[0]["k"], role[0]["mdl"]), ("Juzo", "water", "EP680"))
        self.assertEqual(town["folk"].index(role[0]), 1)
        for _, route in role[0]["day"]:
            self.assertTrue(role[0]["loops"][route])
        week = (PLUGIN / "RokuganTownWeek.sk").read_text(encoding="utf8")
        self.assertIn("plan.week[day % 7]", week)
        self.assertNotRegex(week, r'\bd\.(?:id|k|name)\s*(?:<-|=(?!=))')
        self.assertNotIn("town.folk", week)
        script = (PLUGIN / "RokuganTownLife.sk").read_text(encoding="utf8")
        self.assertIn("d = ev.data.town;", script)
        self.assertIn("this.townWeek.plan( p, d);", script)
        section = script[script.index("class RTTownEvent"):script.index("::Rokugan.TownEvent <-")]
        release = '::rpgstage.searchpush = 0;'
        self.assertIn(release, (line.strip() for line in section.splitlines()))
        self.assertEqual(section.count("searchpush"), 1)
        self.assertLess(section.index("function run_running()"), section.index(release))
        self.assertLess(section.index(release), section.index("a.talk = true;"))


if __name__ == "__main__":
    unittest.main()
