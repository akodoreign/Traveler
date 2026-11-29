import json
import unittest
from pathlib import Path

import arena_challenge


class ArenaChallengeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        project = Path(__file__).resolve().parents[1] / "_tools" / "rpgcobo-tool" / "project"
        cls.maps = json.loads((project / "data" / "map.json").read_text(encoding="utf-8-sig"))

    def test_installed_boss_encounters_are_covered(self):
        groups = self.maps["M001"]["encount"]
        roster = [gid for gid, _ in arena_challenge.BOSSES]
        named = {group["gid"] for group in groups
                 if "b_boss" in group["name"] or "b_midboss" in group["name"]}
        variants = {11, 32, 39, 55, 56, 57, 79, 85, 90, 91, 92}
        self.assertEqual(named - set(roster), variants)
        self.assertEqual(len(roster), len(set(roster)))
        self.assertFalse(set(roster) - {group["gid"] for group in groups})
        # Named minibosses whose encounter IDs do not contain "boss".
        for encounter in ("b_sea_umibozu", "b_bridge_bandit", "b_siko",
                          "b_alley_ambush", "b_shrine_wave_4_ryozo"):
            matching = [group["gid"] for group in groups if encounter in group["name"]]
            self.assertEqual(len(matching), 1, encounter)
            self.assertIn(matching[0], roster, encounter)

    def test_staged_event_matches_ordered_roster(self):
        page = self.maps["M444"]["event"]["#5#"]["page"][1]
        self.assertIn({"lvar": "G1207", "op": "==", "rvar": True}, page["reqs"])
        sequence = page["cmdblock"][2]["cmdblocks"][0]
        roster = arena_challenge.BOSSES
        self.assertEqual(len(sequence), 1 + 2 * len(roster) + 2)
        self.assertEqual(
            sequence[0]["code"],
            "::Rokugan.arenaBegin([%s]);" % ",".join(str(gid) for gid, _ in roster),
        )
        for level, (gid, name) in enumerate(roster, 1):
            self.assertIn("arenaActive", sequence[2 * level - 1]["code"])
            fight = sequence[2 * level]["cmdblocks"][0]
            battles = [command for command in fight if command["cmd"] == "cmd_battle1"]
            self.assertEqual(len(battles), 1)
            self.assertEqual((battles[0]["mapid"], battles[0]["gid"], battles[0]["losefunc"]),
                             ("M001", gid, 1))
            self.assertEqual(fight[0]["text"], f"Level {level} of {len(roster)}: {name}.")
            outcome = fight[-1]
            self.assertIn("arenaWon", outcome["cmdblocks"][0][0]["code"])
            self.assertIn("arenaStop", outcome["cmdblocks"][1][-1]["code"])
            self.assertEqual(outcome["cmdblocks"][0][1]["text"],
                             f"Level {level} cleared: {name}. Prize earned: {500 + 50 * level} zeni.")
            if level < len(roster):
                choices = outcome["cmdblocks"][0][-1]
                self.assertEqual(choices["text1"], "Leave with prizes.")
                self.assertIn("arenaStop", choices["cmdblocks"][1][0]["code"])
            else:
                self.assertEqual(len(outcome["cmdblocks"][0]), 2)
        self.assertIn("arenaFinish", sequence[-2]["code"])


if __name__ == "__main__":
    unittest.main()
