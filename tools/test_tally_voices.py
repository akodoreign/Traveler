"""Gendo at the commander and records shelf. --engine [cases] or --check after capture."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import GENDO, check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

QUESTION, DELIGHT, DATES = "-409130702", "1555132382", "861515259"
TRACKS = [QUESTION, DELIGHT, DATES]
EVENTS = {
    "commander": ("#24#", "EP378", (112, 21), "G1719", "E08", [(QUESTION, "neutral"), (DELIGHT, "happy")]),
    "shelf": ("#199#", "CE000", (38, 29), "G1720", "E09", [(DATES, "determined")]),
}
CASES = ("commander", "shelf", "commander_again", "shelf_again")


class InvestigationVoices(unittest.TestCase):
    def test_gendo(self):
        check_pack(self, 83, "00a2bd8aeabaa368739a69616d68afaad1a160a559b196092fe2116a1b325048", TRACKS)

    def test_clues(self):
        events = load(PROJECT / "data/map.json")["M285"]["event"]
        for number, mdl, pos, flag, clue, cues in EVENTS.values():
            event = events[number]
            self.assertEqual((event["mdlid"], tuple(event["pos"][::2])), (mdl, pos))
            first, again = event["page"][-2:]
            for page, seen in [(first, False), (again, True)]:
                self.assertEqual(page["trigger"], 1 if mdl == "CE000" else 2)
                self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in page["reqs"]],
                                 [("G1730", "==", True), ("G1732", "==", False), (flag, "==", seen)])
                actual = [(key(GENDO, r["text"]), r["emo"]) for r in messages(page) if r["name"] == GENDO]
                self.assertEqual(actual, [] if seen else cues)
                cmds = page["cmdblock"]
                self.assertEqual(sum(c.get("lvar") == flag for c in cmds), int(not seen))
                found = [c["code"] for c in cmds if "trialFound" in c.get("code", "")]
                self.assertEqual(len(found), int(not seen))
                if not seen:
                    self.assertIn('"' + clue + '"', found[0])
            self.assertIn("already in the record", next(messages(again))["text"])


def run(case, check):
    assert case in CASES
    focus, _, repeat = case.partition("_")
    number, _, (x, z), flag, clue, lines = EVENTS[focus]
    name = "tally_voice_" + case
    if not check:
        import playbot
        flags = "G614,G645,G616,G633,G1730,G1731,G1734=1" + ("," + flag if repeat else "")
        start = (x + 2, z) if focus == "shelf" else (x, z + 2)
        steps = ["wait 7200", "vars " + flag, f"talkto {x} {z}", "wait 1500" if repeat else "wait 6400",
                 "shot " + name + "_scene", f"until {flag} 65000", "wait 9200", "vars " + flag]
        _, late = playbot.launch(name, "M285", *start, steps, lead="P104", party="P102", vars_=flags,
                                 lv="51", choice="1", fast=False, quiet=True, hidden=True,
                                 extra=["hear", "clock 11"], secs=130)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in TRACKS]
        wanted = [] if tag == "CUT" or repeat else [k for k, _ in lines]
        assert heard == wanted, (case, tag, heard)
    states = re.findall("BOT var " + flag + " = (true|false)", log)
    assert states == ["true" if repeat else "false", "true"], (case, states)
    if repeat:
        assert "notes on it are already in the record" in log
    print(case, number, clue, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
