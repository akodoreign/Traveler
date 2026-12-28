"""python -E tools/test_hire_departure.py [--engine]"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import hire_departure as hire

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"


class HireDeparture(unittest.TestCase):
    def test_all_recruitment_branches(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        offers = list(hire.offers(maps))
        # 102 existing branches plus a cash-only copy for each of Rensei's nine contracts.
        reserve = [n for mid, eid, _, n, _ in offers
                   if 11 <= n <= 19 and len(maps[mid]["event"][eid]["page"]) == 2]
        self.assertEqual(sorted(reserve), sorted(list(range(11, 20)) * 3))
        self.assertEqual(len(offers), 102 + 9)
        self.assertEqual(len(set((mid, eid) for mid, eid, *_ in offers)), 74)
        self.assertEqual(len(set(row[0] for row in offers)), 42)
        original = {}
        for mid, eid, branch, n, charges in offers:
            self.assertEqual([c["cmd"] for c in branch], ["cmd_script", "cmd_showmsg", "cmd_script"])
            self.assertIn("hireFarewell(false)", branch[0]["code"])
            self.assertIn("hireFarewell(true)", branch[-1]["code"])
            event = maps[mid]["event"][eid]
            self.assertIn(hire.flag("G293", n, "!="), event["reqs0"])
            self.assertGreater(charges, 0)
            followers = [e["mdlid"] for e in maps[mid]["event"].values()
                         if e.get("moveaction") == "rt_follow"
                         and hire.flag("G293", n) in (e.get("reqs0") or [])]
            self.assertEqual(followers, [event["mdlid"]])
            original.setdefault(mid, deepcopy(maps[mid]))
            branch[:] = [branch[1]]
        # Rebuild just the untouched pages in each map and verify that every
        # other command, condition and follower line remains byte equivalent.
        for mid, area in original.items():
            m = {mid: maps[mid]}
            hire.apply(m)
            self.assertEqual(m[mid], area)
            hire.apply(m)
            self.assertEqual(m[mid], area)
        untouched = maps["M101"]["event"]["#43#"]
        self.assertEqual(untouched["mdlid"], "EP388")
        self.assertEqual(untouched["msg"], "(listening to the ground) ...The stones are counting.")


def engine():
    import playbot
    name = "hire_departure"
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    steps = ["wait 1100", check, "talkto 52 16", "wait 1200", check, "shot hire_departure_archer",
             "goto 60 19 8000", "wait 300", "talkto 60 16", "untilmap M101 7000", "wait 800",
             check, "shot hire_departure_kuni", "wait 500"]
    _, late = playbot.launch(name, "M101", 52, 19, steps, choice="0,0", vars_="G293=2,G294=2,G010",
                             lead="P100", hidden=True, quiet=True, secs=90)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("BOT STUCK", "NOT reached", "hire farewell skipped",
                                      " threw ", "Exception in thread"))
    rows = re.findall(r"\[HIRE\] (\d+ .*?)\r?\n", log)
    print(rows)
    assert rows == ["2 2 0 40 43", "1 3 1800 41 42", "2 3 900 40 43"]
    assert "[HIRE] no floor" in log
    assert float(re.search(r"hireling 2 farewell ([.\d]+) m", log).group(1)) > .5


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
