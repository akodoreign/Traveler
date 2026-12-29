"""Haruki's prayer and search, active guest house. --engine [cases] or --check for native proof."""
import re
import sys
import unittest

from pack_voices import key
from test_envoy_voices import LAMP, outcomes
from test_frost_voices import HARUKI, check_pack
from test_nezumi_guards import PROJECT, ROOT, load, messages

PRAYER, COLD, NIGHT = "-899296873", "-180703384", "-1496997061"
TRACKS = [PRAYER, COLD, NIGHT]
CASES = ("prayer", "leave", "west", "east", "lamp")


def lines(cmds):
    return [(key(HARUKI, c["text"]), c["emo"]) for c in messages(cmds) if c["name"] == HARUKI]


class HarukiWitness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = load(PROJECT / "data/map.json")

    def test_pack(self):
        check_pack(self, 85, "d2148613e4f8e13df43d4db8fd4bd47ea10bf8c66c893008f448854eca1649e7", TRACKS)

    def test_prayer(self):
        first, sober, clue, done = self.db["M285"]["event"]["#24#"]["page"]
        invite, hint = first["cmdblock"][0]["cmdblocks"]
        expanded, short = invite[2]["cmdblocks"]
        accept, leave = short[0]["cmdblocks"]
        self.assertEqual(expanded[0]["cmdblocks"][:2], [accept, leave])
        self.assertIn("Bless", short[0]["text0"])
        self.assertEqual([c["rvar"] for c in accept], [1])
        self.assertEqual(invite[3]["reqs"], [{"lvar": "X", "op": "==", "rvar": 1}])
        self.assertEqual(lines(invite[3]), [(PRAYER, "neutral")])
        self.assertEqual(lines(first), [(PRAYER, "neutral")])
        self.assertEqual(lines([hint, leave, invite[4], sober, clue, done]), [])
        pay = self.db["M285"]["event"]["#215#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual([(c["lvar"], c["rvar"]) for c in pay if c.get("lvar") in ("G060", "G633")],
                         [("G060", 1), ("G633", True)])
        self.assertEqual([(c["itemid"], c["num"]) for c in pay if c["cmd"] == "cmd_itemop"], [("A111", 1)])

    def test_rooms(self):
        events = self.db["M628"]["event"]
        for side, opposite in (("#193#", "#3#"), ("#3#", "#193#")):
            state = dict(G1730=True, G1732=False, G1713=False, G1757=0)
            def visit(n):
                return list(outcomes(events[n]["page"][1]["cmdblock"], state))
            self.assertEqual(lines(visit(side)), [(COLD, "worried")])
            self.assertEqual(lines(visit(side) + visit(opposite)), [])
            self.assertTrue(state["G1713"])
        first, live, repeat = events["#194#"]["page"]
        self.assertEqual(lines(live), [(NIGHT, "sad")])
        self.assertEqual(lines([first, repeat]), [])


def run(case, check):
    assert case in CASES
    name = "haruki_inquiry_" + case
    prayer = case in ("prayer", "leave")
    target = {"prayer": [PRAYER], "leave": [], "lamp": LAMP + [NIGHT]}.get(case, [COLD])
    if not check:
        import playbot
        from test_envoy_house import FLAGS
        if prayer:
            place, x, z = "M285", 112, 23
            flags = "G614,G645,G616"
            steps = ["talkto 112 21", "wait 2200" if case == "leave" else "wait 8800", "shot " + name + "_scene"]
            if case == "prayer":
                steps += ["until G1956 64000", "goto 121.7 19.98 15030", "wait 2590",
                          "goto 128.7 20.9 13400", "face 129 23", "wait 730", "hold z 112",
                          "until G633 64000", "wait 4500"]
            else:
                steps += ["wait 9000"]
            steps += ["vars G633"]
        else:
            place, flags = "M628", FLAGS
            x, z = {"lamp": (14, 10), "west": (12, 21), "east": (32, 21)}[case]
            goal = "G1714" if case == "lamp" else "G1757"
            steps = [f"face {x} {12 if case == 'lamp' else 24}", "wait 510", "hold z 115",
                     "wait 11200", "shot " + name + "_scene"]
            if case == "lamp":
                steps += ["until G1714 80000", "wait 6000"]
            else:
                steps += ["wait 20100"]
            steps += ["vars " + goal]
        _, late = playbot.launch(name, place, x, z, ["wait 8100"] + steps, lead="P104", party="P102",
                                 vars_=flags, lv="51", choice="0" if case == "prayer" else "1",
                                 fast=False, quiet=True, hidden=True, extra=["hear", "clock 12.48"], secs=140)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in TRACKS + LAMP]
        assert heard == ([] if tag == "CUT" else target), (case, tag, heard)
    result = {"prayer": "G633 = true", "leave": "G633 = false", "west": "G1757 = 1",
              "east": "G1757 = 2", "lamp": "G1714 = true"}
    assert "BOT var " + result[case] in log
    if case == "leave":
        assert "The procession is at dusk" in log
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
