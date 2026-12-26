"""The Mantis painter and the dinner guest share EP622. Run --engine or --check."""
import json
from pathlib import Path
import re
import sys
import unittest

from court_gallery import exchange
from pack_voices import key
from test_gallery import INTERACT, PROJECT, ROOT, commands

NAME = "Mantis envoy"
ROLE = "mantis_envoy"
GALLERY = ["218820412", "1587346857", "322149003"]
DINNER = ["934418108", "1192050234"]
RIDER = "647672210"
KEYS = GALLERY + DINNER
INTRO, CLUE, CAUGHT = "1572330479", "428236766", "2021411908"
VO = PROJECT / "resource/voice_en"


def lines(event):
    return [cmd for cmd in commands(event) if cmd["cmd"] == "cmd_showmsg"]


class TestMantis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]
        cls.gallery = cls.world["M499"]["event"]["#22#"]
        cls.dinner = cls.world["M586"]["event"]["#12#"]

    def test_cast(self):
        cast = json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())
        self.assertIn(ROLE, cast["voices"])
        for table in (cast["map"], json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())):
            self.assertEqual(table[NAME], ROLE)
            self.assertNotEqual(table["Mantis Envoy"], ROLE)
        tags = json.loads((ROOT / "tools/bust_emotions.json").read_bytes())
        routes = json.loads((VO / "events.json").read_bytes())
        for mid, eid, expected in [("M499", "#22#", GALLERY), ("M586", "#12#", DINNER)]:
            event = self.world[mid]["event"][eid]
            self.assertEqual(event["mdlid"], "EP622")
            cues = [c for c in lines(event) if c["name"] == NAME]
            self.assertEqual([key(NAME, c["text"]) for c in cues], expected)
            for cue in cues:
                self.assertEqual(cue["emo"], tags[NAME + "\t" + cue["text"]])
            for names in routes.get(mid, {}).get(eid.strip("#"), {}).values():
                self.assertNotIn(NAME, names)
        # The snow-pass line has a different case-sensitive label, no visible EP622.
        pass_event = self.world["M284"]["event"]["#7#"]
        self.assertEqual([key(c["name"], c["text"]) for c in lines(pass_event)
                          if c["name"] == "Mantis Envoy"], [RIDER])
        self.assertNotEqual(self.index[RIDER][0], 49)

    def test_both_gallery_answers(self):
        block = self.gallery["page"][0]["cmdblock"]
        self.assertEqual(block[0]["reqs"][0]["lvar"], "G1879")
        prompt, choice = block[1:3]
        a, b = (branch[0] for branch in choice["cmdblocks"])
        self.assertEqual(block[1:3], exchange(NAME, prompt["text"], choice["text0"], a["text"],
                                              choice["text1"], b["text"], emotions=("neutral", "happy", "neutral")))
        self.assertEqual(block[3]["lvar"], "G1882")

    def test_memorial(self):
        import gen_maps
        p, repeat = self.dinner["page"]
        self.assertEqual([(page["reqs"], page["cmdblock"]) for page in (p, repeat)], gen_maps.MEMORIAL_MANTIS)
        intro, choice = p["cmdblock"]
        self.assertEqual(key("", intro["text"]), INTRO)
        attempt, leave = choice["cmdblocks"]
        self.assertEqual(leave, [])
        self.assertEqual(attempt[0]["lvar"], "G835")
        self.assertIn("roll( 80)", attempt[1]["code"])
        success, failure = attempt[2]["cmdblocks"]
        self.assertEqual([(c["name"], key(c["name"], c["text"])) for c in lines(success)], [("", CLUE)])
        self.assertEqual(success[-1], gen_maps.setf("G833", 1, "+="))
        self.assertEqual(lines(failure)[1]["emo"], "angry")
        self.assertEqual(failure[-2], gen_maps.setf("G060", 1, "-="))
        self.assertEqual(repeat["reqs"], [gen_maps.flag("G835")])
        self.assertEqual(lines(repeat)[0]["emo"], "determined")

    def test_recordings(self):
        self.assertEqual({k for k, (n, _, _) in self.index.items() if n == 49}, set(KEYS))
        data = (VO / "voice49.pak").read_bytes()
        pos = 0
        for k in KEYS:
            _, start, length = self.index[k]
            self.assertEqual(start, pos)
            self.assertEqual(data[start:start+4], b"OggS")
            pos += length
        self.assertEqual(len(data), pos)


def engine(case, verify=False):
    import playbot
    name = "mantis_" + case
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    photo = [check, "shot " + name + "_speaker"]
    answer = "1" if case in ("moon", "leave") else "0"
    gallery = case in ("prow", "moon")
    if gallery:
        flags = "G489,G1875,G1876" + (",G1879" if case == "moon" else "")
        mid, x, z, lead = "M511", 70, 60, "P103"
        steps = ["wait 2400", "warp M499 44 24", "wait 2300", "face 44 26", *INTERACT,
                 "until G1879 17000", "wait 2150", *photo, "until G1882 32000", "wait 700", check]
        expected = [GALLERY[0], GALLERY[1+int(answer)]]
    else:
        flags = "G831,G832,G834,G833=1,G1227=197,G060=46,G1244=2"
        if case == "return":
            flags += ",G835"
        mid, x, z, lead = "M586", 57, 12, "P105"
        steps = ["wait 3000", check, "talkto 57 10"]
        if case in ("caught", "heard"):
            steps += ["until G835 22000", "wait 6550"]
        else:
            steps += ["wait 2200"]
        steps += [*photo, "wait 8400", check]
        expected = {"caught": [INTRO, CAUGHT, DINNER[0]], "heard": [INTRO, CLUE],
                    "return": DINNER[1:], "leave": [INTRO]}[case]
    if not verify:
        _, late = playbot.launch(name, mid, x, z, steps, lead=lead, choice=answer,
                                 vars_=flags, hidden=True, fast=False, quiet=True, secs=90,
                                 extra=["hear", "mantiscase " + case])
        assert not late, case
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_speaker.png")).is_file()
    assert not any(bad in log for bad in (" threw ", "AN ERROR", "BOT STUCK", "Exception in thread",
                                           "NOT reached", "NOT set", "[RT] voice:")), case
    for kind in ("SAY", "END"):
        heard = re.findall(r"HEAR " + kind + r" (-?\d+)", log)
        actual = [k for k in heard if k in KEYS + [INTRO, CAUGHT, CLUE, RIDER]]
        assert actual == expected, (case, kind, actual, expected)
    assert not any("HEAR CUT " + k in log for k in expected)
    if case not in ("heard", "leave"):
        assert "[ENVOY] visible npc_mantis_envoy" in log, case
    if gallery:
        assert "[ENVOY] M499 1 1" in log and "BOT flag G1882 set" in log
    else:
        final = {"caught": "1 1 45", "heard": "1 2 46", "return": "1 1 46", "leave": "0 1 46"}[case]
        assert re.findall(r"\[ENVOY\] M586 (\d+ \d+ \d+)", log)[-1] == final, case
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for test in sys.argv[2:] or ["prow", "moon", "heard", "caught", "return", "leave"]:
            engine(test, sys.argv[1] == "--check")
    else:
        unittest.main()
