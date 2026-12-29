"""Kamatori blessing. Run --engine [cases] for normal speed, --check for existing logs."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, load, messages

NUN = "Old nun"
QUESTION, PATH, HARUKI, TEA, ANSWER = ORDER = [
    "1494542773", "-2118547824", "-1793874408", "1719770901", "-1345550009"]
CASES = {"bless": ORDER[:4], "leave": [QUESTION], "repeat": [ANSWER]}


class OldNun(unittest.TestCase):
    def test_voice(self):
        check_pack(self, 91, "31dcf9077c65e9905c9acd61ab8538de4a8f306a3e4f210ba4eb515a5646e2f6", [QUESTION, ANSWER])
        tools = ROOT / "tools"
        cast = load(tools / "voice_recorder/cast.json")
        self.assertIn("old_nun", cast["voices"])
        for actors in (load(tools / "_speaker_voices.json"), cast["map"]):
            self.assertEqual([n for n, role in actors.items() if role == "old_nun"], [NUN])
        self.assertTrue((PROJECT / "resource/bust/npc_old_nun/neutral.png").is_file())

    def test_haruki(self):
        check_pack(self, 92, "bff38516afb16dc5cbc86b46b798c78f71cf1533d22723214e50ef6fabadd42c", [HARUKI])

    def test_bless(self):
        maps = load(PROJECT / "data/map.json")
        e = maps["M252"]["event"]["#22#"]
        self.assertEqual((e["mdlid"], e["pos"][::2]), ("EP462", [86, 20]))
        self.assertEqual(e["reqs0"], [dict(lvar="G585", op="==", rvar=True)])
        first, repeat = e["page"]
        self.assertFalse(first["reqs"])
        self.assertEqual(repeat["reqs"], [dict(lvar="G605", op="==", rvar=True)])
        question, choice = first["cmdblock"]
        thanks, = repeat["cmdblock"]
        self.assertEqual((choice["text0"], choice["text1"]), ("Bless her.", "Leave her be."))
        accept, decline = choice["cmdblocks"]
        self.assertEqual(decline, [])
        path, answer, tea, notice = messages(accept)
        self.assertEqual(answer.get("emo"), "neutral")
        self.assertEqual(notice["text"], "Got Rejuvenating Tea x2.")
        give, = [c for c in accept if c["cmd"] == "cmd_itemop"]
        self.assertEqual((give["op"], give["itemid"], give["num"]), (0, "I168", 2))
        self.assertEqual(accept[-3:-1], [give, notice])
        self.assertEqual(accept[-1], dict(cmd="cmd_compute", lvar="G605", op="=", rvar=True))
        clips = [question, path, answer, tea, thanks]
        self.assertEqual([c["name"] for c in clips], [NUN, "", "Isawa Haruki", "", NUN])
        self.assertEqual([key(c["name"], c["text"]) for c in clips], ORDER)
        self.assertEqual([c for c in messages(maps) if c["name"] == NUN], [question, thanks])
        burner = maps["M289"]["event"]["#7#"]
        self.assertEqual(burner["mdlid"], e["mdlid"])
        self.assertIn("Charcoal-burner", [c["name"] for c in messages(burner)])


def run(case, check):
    name = "kamatori_nun_" + case
    if not check:
        import playbot
        flags = "G585,G586,G1227=187" + (",G605" if case == "repeat" else "")
        steps = ["wait 6700", "goto 86 17.5 6100", "wait 540", "face 86 20", "wait 335", "hold z 105",
                 "wait 1230", "shot " + name + "_scene"]
        steps += ["until G605 80000", "wait 1700"] if case == "bless" else ["wait 12500"]
        steps += ["vars G605"]
        _, late = playbot.launch(name, "M252", 84.35, 18, steps, lead="P104", lv="15", vars_=flags,
                                 choice="1" if case == "leave" else "0", extra=["hear", "clock 11"],
                                 fast=False, hidden=True, quiet=True, secs=121)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ORDER]
        assert heard == ([] if tag == "CUT" else CASES[case]), (case, tag, heard)
    assert "BOT var G605 = " + ("false" if case == "leave" else "true") in log
    assert ("Got Rejuvenating Tea" in log) == (case == "bless")
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
