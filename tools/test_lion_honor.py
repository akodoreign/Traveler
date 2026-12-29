"""Lion choices. Run --engine all for in-game consequences and second interactions."""
import json
from functools import lru_cache
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "lie": ("M557", 8, 0, 2, -1),
    "return": ("M267", 14, 1, 0, 2),
    "take": ("M271", 4, 1, 0, -1),
    "honest": ("M557", 8, 0, 1, 0),
    "nothing": ("M557", 8, 0, 0, 0),
    "keep": ("M267", 14, 1, 1, 0),
    "leave": ("M271", 4, 1, 1, 0),
}
FLAGS = {"M557": ("G504,G1227=51", "G506"), "M267": ("G520,G521,G522,G523,G546", "G524"),
         "M271": ("G531,G533", "G541")}
PROBE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))


@lru_cache(maxsize=1)
def world():
    return json.loads((ROOT / "_tools/rpgcobo-tool/project/data/map.json").read_bytes())


def event(case):
    mid, number, *_ = CASES[case]
    return world()[mid]["event"][f"#{number}#"]


class Honor(unittest.TestCase):
    def test_announced_map_changes(self):
        """Every signed Honor notice has a matching change in its own branch."""
        notice = re.compile(r"\bHonor\s*([+-])\s*(\d+)\b", re.I)

        def verify(commands, location):
            change = None
            for i, cmd in enumerate(commands):
                if cmd["cmd"] == "cmd_compute" and cmd["lvar"] == "G060":
                    change = (cmd["op"], cmd["rvar"])
                match = notice.search(cmd.get("text") or "")
                if match:
                    self.assertEqual(change, (match[1]+"=", int(match[2])), f"{location}/{i}")
                    change = None
                for n, branch in enumerate(cmd.get("cmdblocks", [])):
                    verify(branch, f"{location}/{i}.{n}")

        for mid, area in world().items():
            for eid, actor in area.get("event", {}).items():
                for i, page in enumerate(actor.get("page", [])):
                    verify(page.get("cmdblock", []), f"{mid}/{eid}/{i}")

    def test_consequences(self):
        for case, (mid, number, page, choice, delta) in CASES.items():
            with self.subTest(case=case):
                pages = event(case)["page"]
                cmds = pages[page]["cmdblock"]
                prompt = next(c for c in cmds if c["cmd"] == "cmd_choices")
                branch = prompt["cmdblocks"][choice]
                costs = [c for c in branch if c.get("lvar") == "G060"]
                expected = [{"cmd": "cmd_compute", "lvar": "G060",
                             "op": "+=" if delta > 0 else "-=", "rvar": abs(delta)}] if delta else []
                self.assertEqual(costs, expected)
                if delta:
                    self.assertIn("(Honor %+d)" % delta, branch[branch.index(costs[0])+1]["text"])
                flag = FLAGS[mid][1]
                done = [c for c in branch + cmds if c.get("lvar") == flag]
                self.assertEqual(len(done), int(case != "leave"))
                guards = [r for p in pages for r in (p.get("reqs") or []) if r["lvar"] == flag]
                self.assertTrue(guards)
                self.assertNotIn("G060", str([p for p in pages if p != pages[page]]))


def engine(case, check):
    mid, _, _, choice, delta = CASES[case]
    name = "lion_honor_" + case
    flags, flag = FLAGS[mid]
    if not check:
        import playbot
        x, _, z, _ = event(case)["pos"]
        talk = f"talkto {x} {z}"
        wait = "wait 3200" if case == "leave" else f"until {flag} 20000"
        steps = ["wait 2200", PROBE, talk, wait, "wait 2900", PROBE, talk, "wait 3400", PROBE, "wait 500"]
        _, late = playbot.launch(name, mid, x, z+2, steps, lead="P103", lv="32", fast=True,
                                 choice=f"{choice},1", vars_="G060=3,"+flags, quiet=True, hidden=True, secs=100)
        assert not late, case
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(s in log for s in (
        "NOT set", "AN ERROR", "BOT STUCK", "runtime error", " threw ", "Exception in thread")), case
    rows = [tuple(map(int, row.split())) for row in re.findall(r"\[LION-HONOR\] "+mid+r" ([-0-9 ]+)", log)]
    print(case, rows, flush=True)
    assert len(rows) == 3 and rows[0][0] == 3
    start, after, revisit = rows
    assert after == revisit
    assert after[0] == start[0]+delta
    assert after[1]-start[1] == (1500 if case == "keep" else 0)
    assert after[2]-start[2] == int(case == "take")
    index = {"M557": 3, "M267": 4, "M271": 5}[mid]
    assert start[index] == 0 and after[index] == int(case != "leave")
    if mid == "M557":
        assert after[6:] == (choice, 52)
    repeat = {"M557": "One true thing, Lion.", "M267": "The empty toll box.", "M271": "Shogen's woodpile"}[mid]
    if case == "leave":
        assert log.count("A jar of plum wine behind the woodpile.") >= 2
    else:
        assert repeat in log, case


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--engine", "--check"):
        for route in CASES if sys.argv[2:] == ["all"] else sys.argv[2:]:
            engine(route, sys.argv[1] == "--check")
    else:
        unittest.main()
