"""Run the companion test_ember_charm.sk in a level 20 M001 group 3 battle.
Use lead P104 and party P100,P101,P103. It checks both spell orders.
"""
import json
from pathlib import Path
import unittest

PROJECT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"


class EmberCharm(unittest.TestCase):
    def test_rekindle_targets_the_fallen_ally(self):
        skills = json.loads((PROJECT / "data/skill.json").read_bytes())
        charm = skills["S616"]
        for field in ("flags", "remconds", "cmdtgt"):
            self.assertEqual(charm[field], skills["S043"][field], field)
        self.assertEqual((charm["dmgform"], charm["atkform"]), (7, "dst.MAXHP*0.25"))
        for key in ("S615", "S616"):
            self.assertEqual(skills[key]["rt_usekey"], "ember")
            self.assertEqual(skills[key]["rt_uses"], 1)


if __name__ == "__main__":
    unittest.main()
