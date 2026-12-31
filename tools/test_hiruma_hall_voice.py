"""Kitsuki Gendo at Shiro Hiruma. Use --engine for normal-speed dialogue or --check for its log."""
from copy import deepcopy
import hashlib
from pathlib import Path
import re
import sys
import unittest

import apply_dialog_fixes as dialogue
from apply_script_edits import apply
import hiruma_home
from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

GENDO = "Kitsuki Gendo"
NAME, FILE = "1169520423", "2008428027"
OLD, TAG = "283111616", "53006a4bb279"
OPENING = ["-1253248926", "-1106663496", "1428174143", NAME, "1388576951"]
SWORD = ["353341868", FILE]
TOOLS = Path(__file__).resolve().parent


def keys(block):
    return [key(m["name"], m["text"]) for m in messages(block) if m["name"]]


class HallVoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")
        cls.room = hiruma_home.original(cls.maps["M463"], "M463")["event"]
        cls.intro = cls.room["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        cls.again = cls.room["#4#"]["page"][0]["cmdblock"]

    def test_identity(self):
        check_pack(self, 117, "6baccdd616c17e294cd7ec85ab1830b6c23d38a43de7adc8af5f3d849ca93ee5", [NAME, FILE])
        idx = load(VO / "index.json")["lines"]
        self.assertIn(OLD, idx)
        self.assertNotIn("M463", load(VO / "events.json"))
        self.assertEqual(load(PROJECT / "data/player.json")["P102"]["name"], GENDO)
        self.assertEqual(keys(self.intro[:7]), OPENING)
        labels = [m for m in messages(self.maps) if m["name"] == GENDO]
        used = [key(GENDO, m["text"]) for m in labels]
        self.assertEqual((used.count(OLD), used.count(NAME), used.count(FILE)), (0, 1, 2))
        line = self.intro[5]
        self.assertEqual((line["emo"], line["act"], line["rtfx"]), ("worried", "think", TAG))
        self.assertEqual(line["text"], "Akuma. That's who she means. He stole the Jade Champion's name and used it to make her.")
        self.assertEqual(self.again[1]["cmdblocks"][0][3]["emo"], "neutral")

    def test_journey_voices(self):
        # Check the installed words and the new performances separately. The
        # recording key includes the speaker, even for the unnamed narrator.
        paths = {"M461": [(2, 1)], "M462": [(2, 0), (2, 1)], "M463": [(3, 1), (4, 0), (4, 1)]}
        staged = {mid: deepcopy(self.maps[mid]) for mid in paths}
        hiruma_home.stage(staged)
        idx = load(VO / "index.json")["lines"]
        silent = {"811241966", "1128554388"}  # Sword pickup and area-clear notices.
        for mid, pages in paths.items():
            for event, ix in pages:
                with self.subTest(mid=mid, event=event, page=ix):
                    def lines(world):
                        return list(messages(world[mid]["event"][f"#{event}#"]["page"][ix]))
                    before = lines(self.maps)
                    self.assertEqual(lines(staged), before)
                    unrecorded = {k for m in before if (k := key(m["name"], m["text"])) not in idx}
                    self.assertEqual(unrecorded, silent if mid == "M463" and (event, ix) != (4, 1) else set())
        self.assertEqual(keys(staged["M461"]["event"]["#2#"]), ["484528523", "1771430912", "891380718"])
        self.assertEqual(keys(staged["M462"]["event"]["#2#"]), ["-2108782046"])

    def test_spoken_probe(self):
        # Mirror the read-only SK probe. The battle and its reward never play
        # during the seven-line sample, even with new calls before those lines.
        staged = {"M463": deepcopy(self.maps["M463"])}
        hiruma_home.stage(staged)
        events = staged["M463"]["event"]
        intro = events["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        retry = events["#4#"]["page"][0]["cmdblock"]
        def spoken(block):
            return keys([c for c in block if c["cmd"] == "cmd_showmsg"])
        def victory(block):
            result, = (c for c in block if c["cmd"] == "cmd_if" and c["reqs"][0]["lvar"] == "RESULT")
            return spoken(result["cmdblocks"][0])[:2]
        self.assertEqual(spoken(intro)[2:] + victory(intro) + victory(retry), OPENING[2:] + SWORD + SWORD)

    def test_entrance_and_rematch(self):
        boss = self.room["#2#"]
        self.assertEqual(boss["mdlid"], "EP196")
        self.assertEqual(boss["reqs0"], [dict(lvar="G1218", op="==", rvar=False)])
        page = self.room["#3#"]["page"][1]
        self.assertEqual(page["trigger"], 6)
        self.assertEqual(page["reqs"], [dict(lvar="G1217", op="==", rvar=False)])
        self.assertEqual(self.intro[0], dict(cmd="cmd_compute", lvar="G1217", op="=", rvar=True))
        repeat, clear = self.room["#4#"]["page"]
        self.assertEqual(repeat["reqs"], [dict(lvar="G1217", op="==", rvar=True)] + boss["reqs0"])
        self.assertEqual(clear["reqs"], [dict(lvar="G1218", op="==", rvar=True)])
        self.assertFalse(keys(clear))
        self.assertEqual(self.intro[-2:], self.again)
        fight, result = self.again
        self.assertEqual((fight["cmd"], fight["gid"], fight["losefunc"]), ("cmd_battle1", 172, 1))
        self.assertEqual(result["reqs"], [dict(lvar="RESULT", op="==", rvar=1)])
        win, lose = result["cmdblocks"]
        self.assertEqual(keys(win), SWORD + ["118144888"])
        self.assertEqual(keys(lose), ["-1967785532"])
        self.assertEqual([c["num"] for c in win if c.get("itemid") == "W157"], [1])
        self.assertEqual(win[9], dict(cmd="cmd_compute", lvar="G1218", op="=", rvar=True))
        self.assertEqual(win[10]["reqs"], [dict(lvar=g, op="==", rvar=g != "G1208")
                                          for g in ("G1800", "G1197", "G1218", "G1221", "G1803", "G1804", "G1208")])
        self.assertEqual(win[10]["cmdblocks"][0][-1]["dest"]["mapid"], "M453")
        self.assertFalse(any(c["cmd"] in ("cmd_itemop", "cmd_compute") for c in lose))

    def test_script_passes(self):
        # The post-pass inserts the quiet direction before the script edit hides it.
        rule, = [r for r in dialogue.FIXES if r[:2] == ("after", "M463")]
        commands = [dialogue.msg(*item) for item in rule[3]]
        added, = commands
        self.assertTrue(added["text"].startswith("(quietly) "))
        added["rtfx"] = hashlib.md5(dialogue._sig(["after", rule[2], commands]).encode()).hexdigest()[:12]
        table = [r for r in load(TOOLS / "_script_edits.json") if r["map"] == "M463"]
        before, = [r for r in table if r["name"] == "Oni no Okura"]
        self.assertIn(rule[2], before["old"])
        self.assertIn(rule[2], before["new"])
        self.assertEqual(before["new"], self.intro[4]["text"])
        stage = {"M463": {"event": {"#3#": {"page": [{"cmdblock": commands}]}}}}
        edits = [r for r in table if r["name"] == GENDO]
        self.assertEqual(apply(stage, edits), (1, 0, []))
        self.assertEqual(added, self.intro[5])
        snapshot = deepcopy(stage)
        self.assertEqual(apply(stage, edits), (0, 1, []))
        self.assertEqual(stage, snapshot)


def native(check):
    name = "test_hiruma_hall_voice"
    shot = name + "_scene"
    if not check:
        import playbot
        probe = str(TOOLS / (name + ".sk"))
        _, late = playbot.launch(name, "M463", 38, 11,
                                 ["wait 5200", "evalf " + probe, "wait 9400", "shot " + shot,
                                  "wait 48500", "vars G1217 G1218"],
                                 lead="P100", party="P102", lv="74", vars_="G1215,G1216,G1217",
                                 hidden=True, quiet=True, fast=False, extra=["hear", "clock 12"], secs=110)
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |\[RT\] voice:", log)
    assert log.count("[OKURA] M463 original complete") == log.count("[OKURA] M463 rematch complete 1/0") == 1
    expected = OPENING[2:] + SWORD + SWORD
    for tag in ("SAY", "END", "CUT"):
        got = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k in expected or k == OLD]
        assert got == ([] if tag == "CUT" else expected), (tag, got)
    print(name, "seven complete lines, including both victory replies.")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        native(sys.argv[1] == "--check")
    else:
        unittest.main()
