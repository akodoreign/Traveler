"""History dinner. Native replay via --engine joruri, uncle or cousin."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
REPLIES = ["joruri", "uncle", "cousin"]


def replay(case):
    import playbot
    index = REPLIES.index(case)
    name = "history_" + case
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    talk = "talkto 52 34"
    steps = ["wait 1940", check, talk, "wait 1580", check, talk, "until G495 22700", "wait 880", check,
             talk, "wait 1540", check, "wait 580"]
    _, late = playbot._launch(name, "M511", 52, 36, steps, choice=f"1,0,{index},0,2", quiet=True,
                              vars_="G100,G101,G489,G490,G491,G493,G060=3", lead="P103", lv="55",
                              hidden=True, secs=110)
    log = (ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    rows = [tuple(map(int, s.split())) for s in re.findall(r"\[DINNER\] (.*)", log)]
    print(case, rows)
    assert not late and "BOT finished" in log and "NOT set" not in log
    assert rows[0] == rows[1] == (3, 0, 0, 0)
    assert rows[2] == rows[3] == (3 + (case == "cousin"), 1, 1, 1)


class History(unittest.TestCase):
    def test_choices(self):
        data = json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        dinner = data["M511"]["event"]["#11#"]["page"][2]
        self.assertIn(dict(lvar="G495", op="==", rvar=False), dinner["reqs"])
        opening = next(cmd for cmd in dinner["cmdblock"] if cmd["cmd"] == "cmd_choices")
        begin, later = opening["cmdblocks"]
        self.assertFalse(later)
        reply = next(cmd for cmd in begin if cmd["cmd"] == "cmd_choices")
        self.assertEqual(reply["text2"], '"The day my cousin started a war."')
        honor = dict(cmd="cmd_compute", lvar="G060", op="+=", rvar=1)
        self.assertEqual([[cmd for cmd in branch if cmd["cmd"] == "cmd_compute"]
                          for branch in reply["cmdblocks"]], [[], [], [honor]])
        self.assertEqual([(cmd["itemid"], cmd["num"]) for cmd in begin if cmd["cmd"] == "cmd_itemop"],
                         [("I156", 1)])
        self.assertIn(dict(cmd="cmd_compute", lvar="G495", op="=", rvar=True), begin)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        replay(sys.argv[2])
    else:
        unittest.main()
