"""Trial E10. Gendo asks for the uncorrected inquest, then thanks the clerk."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import GENDO, check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

CLERK = "Council Clerk"
TRACKS = ["-921242367", "907874076"]
EXCHANGE = ["1749613119", TRACKS[0], "832612214", TRACKS[1]]
CASES = ("draft", "repeat")


class InquestVoices(unittest.TestCase):
    def test_gendo(self):
        check_pack(self, 87, "a4ceb8eea6cea83eb6071b344a4417fbef0fa95882689299afb94100d83e0e33", TRACKS)

    def test_clues(self):
        event = load(PROJECT / "data/map.json")["M288"]["event"]["#12#"]
        self.assertEqual((event["mdlid"], event["pos"][::2]), ("EP490", [106, 21]))
        _, first, again = event["page"]
        for page, seen in [(first, False), (again, True)]:
            self.assertEqual(page["trigger"], 2)
            self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in page["reqs"]],
                             [("G1730", "==", True), ("G1732", "==", False), ("G1721", "==", seen)])
            spoken = [r for r in messages(page) if r["name"]]
            self.assertEqual([key(r["name"], r["text"]) for r in spoken], [] if seen else EXCHANGE)
            self.assertEqual([r["name"] for r in spoken], [] if seen else [CLERK, GENDO] * 2)
            self.assertEqual([r["emo"] for r in spoken], [] if seen else ["worried", "neutral", "worried", "determined"])
            cmds = page["cmdblock"]
            changes = [(c["op"], c["rvar"]) for c in cmds if c.get("lvar") == "G1721"]
            self.assertEqual(changes, [] if seen else [("=", True)])
            found = [c["code"] for c in cmds if "trialFound" in c.get("code", "")]
            self.assertEqual(len(found), int(not seen))
            if not seen:
                self.assertIn('"E10"', found[0])
        self.assertIn("already in the record", next(messages(again))["text"])


def run(case, check):
    assert case in CASES
    repeat = case == "repeat"
    name = "inquest_voice_" + case
    if not check:
        import playbot
        flags = "G614,G645,G616,G633,G1730,G1731,G1734=1,G622,G630,G651,G650=6,G652,G655,G1227=246"
        if repeat:
            flags += ",G1721"
        steps = ["wait 7200", "vars G1721", "talkto 106 21", "wait 1500" if repeat else "wait 6200",
                 "shot " + name + "_scene", "until G1721 80000", "wait 9200", "vars G1721"]
        _, late = playbot.launch(name, "M288", 106, 23, steps, lead="P104", party="P102", vars_=flags,
                                 lv="51", choice="1", fast=False, quiet=True, hidden=True,
                                 extra=["hear", "clock 12.48"], secs=135)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in EXCHANGE]
        wanted = [] if tag == "CUT" or repeat else EXCHANGE
        assert heard == wanted, (case, tag, heard)
    states = re.findall("BOT var G1721 = (true|false)", log)
    assert states == ["true" if repeat else "false", "true"], (case, states)
    if repeat:
        assert "notes on it are already in the record" in log
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
