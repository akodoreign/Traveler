"""Guest-house evidence. Run --engine [cases] and --check for native playback."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import GENDO, HARUKI, check_pack
from test_nezumi_guards import PROJECT, ROOT, load, messages

DOORS = ["1572858155", "-973061262"]
GLASS = ["-518374979", "536265123"]
LAMP = ["-214973015", "-106199556", "-1520058827"]
MAID = ["1872896578", "-1649901983"]
TRACKS = DOORS + GLASS + LAMP + MAID
CLUES = {
    "#192#": ("G1712", DOORS),
    "#193#": ("G1713", GLASS),
    "#194#": ("G1714", LAMP),
    "#195#": ("G1725", MAID),
}
CASES = {
    "seal": ("#192#", (22, 14), (22, 16), 0),
    "west": ("#193#", (12, 21), (12, 24), 2),
    "east": ("#3#", (32, 21), (32, 24), 1),
    "lamp": ("#194#", (14, 10), (14, 12), 0),
    "maid": ("#195#", (32, 12), (34, 12), 0),
}


def spoken(cmds):
    return [(key(GENDO, c["text"]), c["emo"]) for c in messages(cmds) if c["name"] == GENDO]


def outcomes(block, stage):
    for c in block:
        if c["cmd"] == "cmd_if":
            if all(stage[r["lvar"]] == r["rvar"] for r in c["reqs"]):
                yield from outcomes(c["cmdblocks"][0], stage)
            elif len(c["cmdblocks"]) > 1:
                yield from outcomes(c["cmdblocks"][1] or [], stage)
        elif c["cmd"] == "cmd_compute":
            stage[c["lvar"]] = c["rvar"]
        elif c["cmd"] == "cmd_showmsg":
            yield c


class GuestHouseVoices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = load(PROJECT / "data/map.json")
        cls.house = cls.db["M628"]["event"]

    def test_pack(self):
        check_pack(self, 84, "b6ac197142d45d49d09eefe3b95005bce056b157ec8f5ebb4eb222060f3b553d", TRACKS)

    def test_clues(self):
        for no, (flag, ids) in {**CLUES, "#3#": CLUES["#193#"]}.items():
            event = self.house[no]
            self.assertEqual(event["mdlid"], "EP619" if no == "#195#" else "CE000")
            intro, live, taken = event["page"]
            self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in live["reqs"]],
                             [("G1730", "==", True), ("G1732", "==", False), (flag, "==", False)])
            self.assertEqual(taken["reqs"][-1]["rvar"], True)
            self.assertEqual(spoken([intro, taken]), [])
            acts = [(i, "neutral" if i in MAID or j == 0 else "determined") for j, i in enumerate(ids)]
            self.assertEqual(spoken(live), acts)
            self.assertEqual(spoken(self.db["M285"]["event"].get(no, {})), [])

    def test_both_orders(self):
        for first, second, value in (("#193#", "#3#", 1), ("#3#", "#193#", 2)):
            state = dict(G1730=True, G1732=False, G1713=False, G1757=0)
            def visit(number):
                return list(outcomes(self.house[number]["page"][1]["cmdblock"], state))
            one = visit(first)
            self.assertEqual([c["name"] for c in one if c["name"]], [HARUKI])
            self.assertEqual((state["G1757"], state["G1713"]), (value, False))
            self.assertFalse(any(c["name"] for c in visit(first)))
            self.assertEqual([k for k, emo in spoken(visit(second))], GLASS)
            self.assertEqual((state["G1757"], state["G1713"]), (0, True))
            self.assertEqual(spoken(visit(second) + visit(first)), [])


def run(case, check):
    no, start, target, progress = CASES[case]
    flag, keys = CLUES["#193#" if no == "#3#" else no]
    name = "envoy_voice_" + case
    if not check:
        import playbot
        from test_envoy_house import FLAGS
        flags = FLAGS + (f",G1757={progress}" if progress else "")
        steps = ["wait 8100", f"face {target[0]} {target[1]}", "wait 510", "hold z 115",
                 "wait 9300", "shot " + name + "_scene", f"until {flag} 89000", "wait 10400",
                 "vars " + flag + " G1757"]
        _, late = playbot.launch(name, "M628", *start, steps, lead="P104", party="P102",
                                 vars_=flags, lv="51", choice="1", quiet=True, hidden=True,
                                 fast=False, extra=["hear", "clock 12.48"], secs=150)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in TRACKS]
        assert heard == ([] if tag == "CUT" else keys), (case, tag, heard)
    assert "BOT var " + flag + " = true" in log
    if progress:
        assert "BOT var G1757 = 0" in log
    print(case, flag, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
