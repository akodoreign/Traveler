import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import squirrel_blockers as blockers
import markerchase
import squirrel_loop


class BlockerTests(unittest.TestCase):
    def test_four_attempts_are_skipped_once_with_last_location(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "log.txt"
            data = {"side": {}, "story": {}, "sources": {}}
            attempt = ("[RT] CHASE QUEST tracking 205\n"
                       "[RT] CHASE GOAL M500 2.0 3.0 (from M101)\n"
                       "[RT] CHASE ASK M500 2.0 3.0 | stuck | on M101 at 4.0 5.0 | snap 01\n"
                       "[RT] CHASE QUESTBROKEN 205\n")
            log.write_text(attempt * 3, encoding="utf-8")
            blockers.sync_side(data, "0", str(log))
            self.assertEqual(blockers.blocked_side(data, "0"), set())
            blockers.sync_side(data, "0", str(log))
            self.assertEqual(data["side"]["0"]["205"]["attempts"], 3)
            with log.open("a", encoding="utf-8") as target:
                target.write(attempt)
            blockers.sync_side(data, "0", str(log))
            self.assertEqual(blockers.blocked_side(data, "0"), {205})
            self.assertEqual(blockers.blocked_side(data, "1"), set())
            self.assertEqual(data["side"]["0"]["205"]["last_location"], "M101 4.0 5.0")
            self.assertIn("M500 2.0 3.0", data["side"]["0"]["205"]["last_goal"])

    def test_real_completion_removes_blocker_without_forging_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "log.txt"
            data = {"side": {}, "story": {}, "sources": {}}
            log.write_text("[RT] CHASE QUEST tracking 205\n" * 4, encoding="utf-8")
            blockers.sync_side(data, "0", str(log))
            self.assertIn(205, blockers.blocked_side(data, "0"))
            with log.open("a", encoding="utf-8") as target:
                target.write("[RT] CHASE QUESTDONE 205 (completion flag set)\n")
            blockers.sync_side(data, "0", str(log))
            self.assertNotIn(205, blockers.blocked_side(data, "0"))
            self.assertTrue(data["side"]["0"]["205"]["completed"])

    def test_story_skip_is_scoped_to_road_and_exact_goal(self):
        data = {"side": {}, "story": {}, "sources": {}}
        blockers.block_story(data, "4", "M319 41.0 12.5", "M319", "user report")
        lines = ["[RT] CHASE GOAL M319 41.0 12.5 (from M318)"]
        self.assertEqual(blockers.blocked_goal(data, "4", lines), "M319 41.0 12.5")
        self.assertIsNone(blockers.blocked_goal(data, "1", lines))
        self.assertIsNone(blockers.blocked_goal(
            data, "4", ["[RT] CHASE GOAL M319 41.0 12.6 (from M318)"]))

    def test_completed_and_blocked_quests_are_kept_distinct(self):
        data = {"side": {"0": {"101": {"attempts": 4, "completed": False}}},
                "story": {}, "sources": {}}
        state = {"name": "crab", "phase": "side", "cycles": 0, "last_goal": "",
                 "same": 0, "broken": [], "busy": ""}
        with patch.object(blockers, "load", return_value=data), \
                patch.object(markerchase, "path_quests", return_value=[100, 101]), \
                patch.object(squirrel_loop, "log_of", return_value=
                             "[RT] CHASE QUESTDONE 100 (completion flag set)\n"):
            squirrel_loop.judge(0, state)
        self.assertEqual(state["phase"], "conversations")
        self.assertEqual(state["pending"], [101])

    def test_side_jobs_exclude_only_blocked_quests(self):
        data = {"side": {"0": {"101": {"attempts": 4, "completed": False}}},
                "story": {}, "sources": {}}
        job = {"job": "story_0_crab", "choice": 0, "map": "M101", "pos": "[]"}
        with patch.object(blockers, "load", return_value=data), \
                patch.object(markerchase, "story_jobs", return_value=[job]), \
                patch.object(markerchase, "path_quests", return_value=[100, 101, 102]):
            self.assertEqual(markerchase.side_jobs(set())[0]["quests"], [100, 102])


if __name__ == "__main__":
    unittest.main()
