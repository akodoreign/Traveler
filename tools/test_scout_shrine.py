"""Keiyomi's dance, the shrine and Natsuko's visit. --engine [cases] or --check [cases]."""
from hashlib import sha256
import math
import re
import sys
import unittest

from pack_voices import key
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

SCOUT = "Hiruma Natsuko"
WALL, FLAME, CLAY = "1269902365", "-1320027056", "-1946771408"
DAWN, MUD, NERVE = "-540631083", "-118914876", "1671656150"
ACTING = {WALL: "neutral", FLAME: "sad", CLAY: "determined", DAWN: "worried", MUD: "happy", NERVE: "worried"}
CASES = {"garden": [WALL], "discovery": [FLAME, CLAY, DAWN, MUD], "lantern": [NERVE], "leave": []}


def scouts(node):
    return [c for c in messages(node) if c["name"] == SCOUT]


class TestShrineVoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")

    def test_callback_and_acting(self):
        garden = self.maps["M538"]["event"]["#10#"]["page"]
        shrine = self.maps["M147"]["event"]
        dance = garden[0]["cmdblock"]
        self.assertIn("Tunnel of Quiescent Flame", dance[1]["text"])
        self.assertIn("only honest thing", dance[2]["text"])
        self.assertEqual((dance[3]["lvar"], dance[3]["rvar"]), ("G204", True))
        hall = self.maps["M501"]["event"]["#27#"]["page"][0]["cmdblock"][0]
        self.assertIn({"lvar": "G204", "op": "==", "rvar": True}, hall["reqs"])
        self.assertEqual(hall["cmdblocks"][0][0]["lvar"], "G209")
        opts, = (c for c in shrine["#8#"]["page"][0]["cmdblock"] if c["cmd"] == "cmd_choices")
        self.assertIn("lantern", opts["text2"])
        for case, page in (("garden", garden[2]), ("discovery", shrine["#7#"]["page"][1]),
                           ("lantern", opts["cmdblocks"][2]), ("leave", opts["cmdblocks"][3])):
            seen = scouts(page)
            keys = [key(c["name"], c["text"]) for c in seen]
            self.assertEqual(keys, CASES[case])
            self.assertEqual([c["emo"] for c in seen], [ACTING[k] for k in keys])
        grief, clue, aside, invite = scouts(shrine["#7#"]["page"][1])
        self.assertTrue(grief["zoom"] and clue["zoom"])
        self.assertEqual((clue["act"], invite["act"]), ("think", "point"))
        self.assertTrue(aside["text"].startswith("(") and aside["text"].endswith(")"))

    def test_speech_and_lips(self):
        lines = load(VO / "index.json")["lines"]
        tracks = load(PROJECT / "resource/native_human/expressions/trav_natsuko_speech.json")
        data = (VO / "voice80.pak").read_bytes()
        self.assertEqual(sha256(data).hexdigest(), "24979c8b440d8792d73ec8fc9ae9a475dfe2713380690eb38af381b8bcfa5597")
        self.assertEqual({k for k, v in lines.items() if v[0] == 80}, set(ACTING))
        offset = 0
        for k in ACTING:
            pack, start, size = lines[k]
            self.assertEqual((pack, start), (80, offset))
            part = data[start:start+size]
            self.assertEqual(part[28:35], b"\x01vorbis")
            self.assertEqual((part[39], int.from_bytes(part[40:44], "little")), (1, 24000))
            final = part.rindex(b"OggS")
            frames = int.from_bytes(part[final+6:final+14], "little")
            track = tracks[k]
            self.assertEqual(len(track), math.ceil(frames * 25 / 24000))
            self.assertTrue(set(track) <= set("0123"))
            self.assertEqual(track[0] + track[-1], "00")
            self.assertTrue(all(abs(int(a)-int(b)) <= 1 for a, b in zip(track, track[1:])))
            offset += size
        self.assertEqual(offset, len(data))


def play(case, check=False):
    name = "keiyomi_scout_" + case
    if not check:
        import playbot
        flags = "G100,G101,G054,G200,G201,G204,G608,G607"
        choice = "0"
        shot = "shot " + name + "_scene"
        if case == "garden":
            start = ("M538", 57, 18)
            steps = ["wait 2000", "talkto 57 20", "wait 6200", shot, "until G231 48000", "vars G231"]
        elif case == "discovery":
            start = ("M147", 65, 10)
            flags += ",G209"
            steps = ["wait 30000", shot, "until G210 150000", "vars G229 G210"]
        else:
            start = ("M147", 63, 25)
            flags += ",G209,G210,G229,G230,G216"
            choice = "2" if case == "lantern" else "3"
            steps = ["wait 2000", "talkto 63 27", "wait 14500" if case == "lantern" else "wait 1800",
                     shot, "wait 8500", "vars G216"]
        _, late = playbot.launch(name, *start, steps, vars_=flags, choice=choice, party="P132,P123", lead="P100",
                                 lv="39", fast=False, quiet=True, hidden=True, extra=["tank", "hear", "clock 14"], secs=210)
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |NOT set|missing scene actor|\[RT\] voice:", log)
    if case == "garden":
        assert "BOT var G231 = true" in log
    elif case == "discovery":
        assert "BOT var G229 = true" in log and "BOT var G210 = true" in log
    else:
        assert "BOT var G216 = true" in log and "Someone has swept the steps" in log
    for tag in ("SAY", "END", "CUT"):
        played = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ACTING]
        assert played == ([] if tag == "CUT" else CASES[case]), (case, tag, played)
    print(case, CASES[case], flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            play(case, sys.argv[1] == "--check")
    else:
        unittest.main()
