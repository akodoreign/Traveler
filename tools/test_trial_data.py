"""Checks for the generated Phoenix trial story data."""

import json
from pathlib import Path
import textwrap
import unittest


DATA = Path(__file__).resolve().parents[1] / "_tools" / "rpgcobo-tool" / "project" / "data"


class TrialDataTest(unittest.TestCase):
    def court_scene(self):
        maps = json.loads((DATA / "map.json").read_bytes())
        scenes = [
            page
            for event in maps["M653"]["event"].values()
            for page in event.get("page", [])
            if any(req.get("lvar") == "G1733" for req in page.get("reqs") or [])
        ]
        self.assertEqual(len(scenes), 1)
        return scenes[0]

    def test_court_scene_flag_is_registered_and_initially_false(self):
        variables = json.loads((DATA / "gvar.json").read_bytes())
        self.assertIn({"lvar": "G1733", "op": "==", "rvar": False}, self.court_scene()["reqs"])
        self.assertEqual(variables["G1733"]["type"], 1)
        self.assertIs(variables["G1733"]["defval"], False)

    def test_trial_failure_keeps_story_retryable(self):
        commands = self.court_scene()["cmdblock"][0]["cmdblocks"][0]
        branch = next(
            cmd for cmd in commands
            if cmd.get("cmd") == "cmd_if"
            and cmd.get("reqs") == [{"lvar": "G1231", "op": "!=", "rvar": 0}]
        )
        success, failure = branch["cmdblocks"]
        self.assertTrue(any(cmd.get("lvar") == "G698" and cmd.get("rvar") is True for cmd in success))
        self.assertFalse(any(cmd.get("lvar") == "G698" for cmd in failure))
        for flag in ("G1732",):      # (v172: G1733 stays set; the court's retry event #17 re-opens the case)
            self.assertTrue(any(cmd.get("lvar") == flag and cmd.get("rvar") is False for cmd in failure))
        self.assertTrue(any(cmd.get("dest", {}).get("mapid") == "M574" for cmd in failure))

    def test_retry_signs_and_approach(self):
        world = json.loads((DATA / "map.json").read_bytes())
        keep = world["M574"]["event"]
        guide = keep["#8#"]
        self.assertEqual(guide["pos"][:3], [66, 4, 30])
        self.assertIn("North garden", guide["page"][0]["cmdblock"][0]["text"])
        signs = [e for e in keep.values() if e["pos"][:3] == [42, 4, 48]]
        self.assertEqual(len(signs), 1)
        for event in (signs[0], world["M653"]["event"]["#17#"]):
            page = event["page"][0]
            self.assertEqual(page["trigger"], 1)
            guard = page["cmdblock"][1]
            self.assertEqual(guard["reqs"], [
                {"lvar": k, "op": "==", "rvar": v}
                for k, v in [("G1730", True), ("G1733", True), ("G1732", False)]
            ])
            self.assertEqual(guard["cmdblocks"][0][-1],
                             {"cmd": "cmd_compute", "lvar": "G1733", "op": "=", "rvar": False})

    def test_record_descriptions_fit_the_court_panel(self):
        trial = json.loads((DATA.parent / "resource" / "trial" / "phoenix_trial.json").read_bytes())
        for kind in ("evidence", "profiles"):
            for item in trial[kind]:
                with self.subTest(item=item["id"]):
                    lines = textwrap.wrap(item["desc"], width=46, break_long_words=False, break_on_hyphens=False)
                    self.assertLessEqual(len(lines), 4)

    def test_help_sections_fit_on_individual_pages(self):
        trial = json.loads((DATA.parent / "resource" / "trial" / "phoenix_trial.json").read_bytes())
        for _, text in trial["help"]:
            with self.subTest(text=text):
                lines = textwrap.wrap(text, width=60, break_long_words=False, break_on_hyphens=False)
                self.assertLessEqual(len(lines), 4)
                self.assertTrue(all(len(line) <= 60 for line in lines))

    def test_gendo_is_staged_even_when_he_is_in_the_party(self):
        maps = json.loads((DATA / "map.json").read_bytes())
        actors = [event for event in maps["M653"]["event"].values() if event.get("mdlid") == "EP202"]
        self.assertEqual(len(actors), 1)
        actor = actors[0]
        self.assertEqual(actor["spawndist"], 5)
        for reqs in [actor["reqs0"], actor["page"][0]["reqs"]]:
            self.assertIn({"lvar": "G1732", "op": "==", "rvar": True}, reqs)
            self.assertFalse(any(req.get("lvar") == "G1322" for req in reqs))


if __name__ == "__main__":
    unittest.main()
