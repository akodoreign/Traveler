"""Original Kaiu Wall quest chain. Add --engine for a hidden Mio and Kenta playthrough."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
PLUGIN = PROJECT / "plugin/rokugan"


class CoastRequests(unittest.TestCase):
    def test_generated_coast_preserves_legacy_and_new_event_slots(self):
        import gen_maps
        import stage_quests
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        self.assertEqual(set(gen_maps.journal_side_registry()), set(gen_maps.JOURNAL_SIDE_MARKERS))
        for mid, ids in (("M470", range(164, 169)), ("M630", range(82, 86))):
            events = gen_maps.make(mid)[1].ev
            stage_quests.retain_coast(mid, events, maps[mid])
            before = json.dumps(events)
            stage_quests.retain_coast(mid, events, maps[mid])
            self.assertEqual(before, json.dumps(events))
            for n in ids:
                eid = f"#{n}#"
                self.assertEqual(events[eid]["pos"], maps[mid]["event"][eid]["pos"])
            if mid == "M630":
                self.assertIn("G2402", str(events["#85#"]))
                self.assertEqual(events["#82#"]["dest"]["mapid"], "M182")
            else:
                self.assertEqual(events["#164#"]["dest"]["mapid"], "M180")

    def test_target_sequence_matches_installed_events(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        marker = (PLUGIN / "RokuganMarkerData.sk").read_text(encoding="utf8")
        source = (ROOT / "tools/marker_extra.sk").read_text(encoding="utf8")
        rows = (PLUGIN / "RokuganCoastRequests.sk").read_text(encoding="utf8")
        for qid, steps in {
                271: [("M470", 165, "G1772"), ("M181", 2, "G1771")],
                272: [("M630", 83, "G1775"), ("M183", 2, "G1779"), ("M183", 3, "G1774")],
                273: [("M630", 84, "G1778"), ("M183", 4, "G1777")],
                274: [("M141", 3, "G200")]}.items():
            target = []
            for mid, index, key in steps:
                event = maps[mid]["event"][f"#{index}#"]
                x, _, z, _ = event["pos"]
                target.extend([mid, x / 2, z / 2])
                self.assertIn(key, str(event))
                self.assertIn(key, rows)
            row = f"::Rokugan.MK_QUEST[{qid}] <- {json.dumps(target)};"
            self.assertIn(row, marker)
            self.assertIn(row, source)
            self.assertIn(f"id = {qid},", rows)
        self.assertIn("G2511", str(maps["M101"]["event"]["#158#"]["reqs0"]))


def engine():
    import playbot
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    steps = ["wait 1500", check]
    for mid, x, z, done in [("M630", 126, 40, "G1773"), ("M183", 58, 28, "G1779"),
                            ("M183", 55, 45, "G1774"), ("M630", 126, 40, "G1775"),
                            ("M630", 133, 32, "G1776"), ("M183", 88, 42, "G1777"),
                            ("M630", 133, 32, "G1778")]:
        # CE000 controls require a direct contact check, not the bot's NPC
        # approach with its extra half tile. Kenta faces away from the cliff.
        approach = z+2 if x == 133 else z-2
        steps += [f"warp {mid} {x} {approach}", "wait 900", f"face {x} {z}", "wait 500",
                  "tap z", f"until {done} 4200", "wait 950", check]
    steps += ["tap z", "wait 1200", check, "vars G1780 G2511 G200 G2522 G2525 G2528", "wait 700"]
    name = "coast_requests"
    _, late = playbot.launch(name, "M630", 126, 37, steps, vars_="G054,G1770,G1771,G1772,G1300",
                             lead="P100", lv="8", choice="0,0", hidden=True, quiet=True, secs=195)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    rows = re.findall(r"\[COAST\] (.*)", log)
    print(*rows, sep="\n")
    assert not late and "BOT finished" in log and "NOT set" not in log and "threw " not in log
    assert "272 M183 29.0 14.0 false Lanterns at Low Tide" in rows[1]
    assert "272 M183 27.5 22.5 false Lanterns at Low Tide" in rows[2] and "lower shelf" in rows[2]
    assert "272 M630 63.0 20.0 false Lanterns at Low Tide" in rows[3]
    assert "273 M630 66.5 16.0 false The Ferryman's Ledger" in rows[4]
    assert "273 M183 44.0 21.0 false The Ferryman's Ledger" in rows[5]
    assert "273 M630 66.5 16.0 false The Ferryman's Ledger" in rows[6]
    assert "274 M141 40.0 24.0 true Helping the People" in rows[-1]
    assert log.count("Got 550 zeni.") == 1
    assert "var G1780 = true" in log and "var G200 = false" in log


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
