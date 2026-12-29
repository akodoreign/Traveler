"""Run with python -E tools/test_scene_staging_audit.py."""
import unittest
from copy import deepcopy

from scene_review import annotate

from audit_scene_staging import audit, cues, PATHS


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.totals = audit()

    def test_full_census_no_duplicate_addresses(self):
        rows = self.rows["lines"] + self.rows["commands"]
        self.assertEqual(len(rows), sum(self.totals["commands"].values()))
        self.assertEqual(len({(r["ref"], r["at"]) for r in rows}), len(rows))
        self.assertEqual(len(rows), sum(p["commands"] for p in self.rows["pages"]))
        self.assertEqual(len(self.rows["events"]), sum(m["events"] for m in self.rows["maps"]))
        self.assertTrue(set(PATHS.values()) | {"Finale", "Prologue / tutorial", "Common"} <= self.totals["paths"].keys())
        self.assertTrue(any(r["ref"] == "macro/X014/0" for r in self.rows["lines"]))
        self.assertTrue(any(r["ref"].startswith("M370/") and "Unicorn" in r["road"] and "Scorpion" in r["road"]
                            for r in self.rows["pages"]))

    def test_minor_speech_and_sources_survive_filtering(self):
        self.assertTrue(any(r["movement"] == "rt_follow" for r in self.rows["direct"]))
        self.assertTrue(any(r["movement"] == "stop" for r in self.rows["direct"]))
        self.assertEqual({r["ref"].split("/")[2] for r in self.rows["townfolk"]}, {"gift", "say", "late", "night"})
        sources = {r["source"] for r in self.rows["literals"]}
        self.assertTrue({"RokuganCooking.sk", "phoenix_trial.json", "sadane.json", "mawashi.json"} <= sources)
        self.assertEqual({r["file"].split("/")[0] for r in self.rows["authoring"]},
                         {"production", "scripts", "storyboards", "sidestories"})

    def test_prize_handoffs_survive_dialogue_rewrites(self):
        # The reply to each loss no longer says "take it". The presentation
        # of the blade still happens in each of the three branches.
        self.assertIn("object", cues("Prize: a miniature jade-bladed tanto."))
        self.assertIn("object", cues("A sword is awarded for spirit."))
        self.assertNotIn("object", cues("Where is the prize money?"))
        prizes = [r for r in self.rows["review"] if r["ref"] == "M511/#102#/0"]
        losses = [r for r in prizes if "still awarded" in r["cues"]]
        self.assertEqual(3, len({r["branch"] for r in losses}))
        self.assertEqual(1, sum("a miniature jade-bladed tanto" in r["cues"] for r in prizes))
        self.assertEqual(1, sum(r["ref"] == "M511/#103#/0" and "karo writes" in r["cues"]
                                for r in self.rows["review"]))

    def test_branch_isolation_and_money_condition(self):
        labels = [r for r in self.rows["choices"] if r["ref"] == "M349/#7#/0"]
        self.assertTrue(any(r["answer"] == 0 and r["commands"] for r in labels))
        self.assertTrue(any(not r["commands"] for r in self.rows["choices"]))
        cost = [r for r in self.rows["commands"] if r["ref"] == "M349/#7#/0" and r["cmd"] == "cmd_moneyop"]
        self.assertEqual(len(cost), 1)
        self.assertIn("MONEY>=20", cost[0]["branch"])
        runs = [r for r in self.rows["review"] if r["ref"] == "M349/#7#/0" and "upstairs" in r["cues"]]
        self.assertTrue(runs)
        for run in runs:
            self.assertIn("MONEY>=20", run["branch"])
            self.assertNotIn("No coin", run["cues"])
        for run in self.rows["review"]:
            self.assertEqual(run["start"].rpartition("/")[0], run["end"].rpartition("/")[0])
            self.assertFalse("Rensei and Natsuko walk out" in run["cues"] and "Goro, rolling" in run["cues"])

    def test_roadside_request_cues(self):
        for phrase in ("Cold flames drift over the road.", "They come at Haruki sideways."):
            self.assertIn("walk",cues(phrase))
        for phrase in ("The lamp is burning.", "The cold fires go out.",
                       "He holds a leaf up to the light.", "She puts it down.",
                       "Ume is dividing one spoonful of powder into eleven heaps.",
                       "She reads twice.", "She copies from memory."):
            self.assertIn("object" if "fires" not in phrase else "walk",cues(phrase))

    def test_roadside_actions(self):
        for text in ("The guards pick through the ashes.", "Throw those boxes in the river.",
                     "She lets the paper go into the stream.", "The statues lurch upright.",
                     "The lanterns go out one by one.", "A clerk is ironing wet paper.",
                     "On the grip somebody has carved a name."):
            self.assertIn("object",cues(text),text)
        for text in ("Two bands of men.", "Spearmen block the shrine road."):
            self.assertIn("meet",cues(text),text)
        leads={r["ref"] for r in self.rows["review"]}
        self.assertTrue({"M250/#11#/0","M250/#4#/1","M250/#93#/0","M250/#96#/0",
                         "M250/#86#/1","M250/#87#/1","M250/#113#/0","M251/#80#/0"} <= leads)

    def test_unspoken_elapsed_time_and_room_changes(self):
        for text in ("Another day of treatments.", "A moment later, the lantern returns.",
                     "Two nights have passed.", "Three hours pass.", "A week later."):
            self.assertTrue({"hour","change"} <= cues(text))
        self.assertNotIn("change",cues("Another night, miss?"))
        self.assertNotIn("object",cues("A copy of the account."))
        self.assertIn("walk",cues("The servant slips past."))
        for action in ("They fall in behind.", "He bolts through a door.", "She vaults the rail.",
                       "They huddle at the cave mouth.", "He trots ahead."):
            self.assertIn("walk", cues(action), action)
        for action in ("He sets the map case down.", "She holds out the fish.",
                       "A goblin puts a saddle on a hen.", "They right the cart."):
            self.assertIn("object", cues(action), action)
        self.assertNotIn("object", cues("Turn right at the cart."))
        self.assertTrue({"place","change","object"} <= cues("A temple scriptorium. Monks copy a fat old book."))
        self.assertTrue(any(r["ref"]=="M290/#217#/0" and "Another day of treatments" in r["cues"]
                            for r in self.rows["review"]))

    def test_search_requests_keep_their_quest_branch(self):
        self.assertIn("request", cues("Could you please look for the salt cart?"))
        self.assertNotIn("request", cues("I will look for her there."))
        offers = [r for r in self.rows["review"] if r["ref"] == "M103/#6#/1"]
        self.assertTrue(any(r["start"] == "0" and "Will you look for her?" in r["cues"]
                            for r in offers))

    def test_clock_and_journal(self):
        self.assertTrue(any(r["hour"] == "19.0" and "Rensei and Natsuko walk out" in r["text"]
                            for r in self.rows["lines"]))
        self.assertFalse(self.totals["unlisted_tracking_ids"])
        self.assertFalse([r for r in self.rows["journal"] if not r["writers"]])
        step, = [r for r in self.rows["journal"] if r["id"] == 272 and r["phase"] == "step"]
        self.assertEqual(step["writers"], ["M183/#2#/1"])

    def test_individual_findings_and_recheck(self):
        summary = self.totals["review"]
        self.assertEqual(sum(summary["by_finding"].values()), len(self.rows["review"]))
        self.assertEqual(sum(summary["prior_notes"].values()), len(self.rows["decisions"]))
        for road, counts in summary["by_route"].items():
            self.assertEqual(sum(counts.values()), sum(r["road"] == road for r in self.rows["review"]))
        row = deepcopy(next(r for r in self.rows["review"] if r["finding"] == "staged"))
        lines = [deepcopy(r) for r in self.rows["lines"] if r["ref"] == row["ref"]]
        commands = [r for r in self.rows["commands"] if r["ref"] == row["ref"]]
        note = [row[k] for k in ("ref", "start", "page_digest", "finding", "evidence")]
        annotate([row], lines, commands, notes=[note])
        self.assertEqual(row["finding"], "staged")
        lines[0]["text"] += " A changed line."
        history, _ = annotate([row], lines, commands, notes=[note])
        self.assertEqual((row["finding"], row["evidence"]), ("recheck", ""))
        self.assertEqual(history[0]["match"], "changed")
        history, _ = annotate([], [], [], notes=[note])
        self.assertEqual(history[0]["match"], "absent")
        with self.assertRaises(ValueError):
            annotate([], [], [], notes=[note, note])


if __name__ == "__main__":
    unittest.main()
