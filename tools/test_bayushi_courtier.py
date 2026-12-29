"""Verify M586 #13, plus normal-speed voice checks via --engine or --check."""
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
from test_gallery import PROJECT, ROOT, commands

NAME = "Bayushi courtier"
ROLE = "bayushi_courtier"
INTRO, CLUE, CAUGHT = "480960238", "1698417346", "2021411908"
REBUKE, RETURN = "-2042432003", "1643819442"
VO = PROJECT / "resource/voice_en"


class TestCourtier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]
        cls.event = cls.world["M586"]["event"]["#13#"]

    def test_identity(self):
        self.assertEqual(self.event["mdlid"], "EP621")
        matches = [(mid, eid) for mid, area in self.world.items() for eid, event in area.get("event", {}).items()
                   if any(c.get("name") == NAME for c in commands(event))]
        self.assertEqual(matches, [("M586", "#13#")])
        routes = json.loads((VO / "events.json").read_bytes())
        self.assertNotIn("13", routes["M586"])
        self.assertEqual(routes["M586"]["11"]["1"], {"Soshi courtier": "pond_soshi"})
        cast = json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())
        self.assertIn(ROLE, cast["voices"])
        for table in [cast["map"], json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())]:
            self.assertEqual([n for n, actor in table.items() if actor == ROLE], [NAME])
        self.assertTrue((PROJECT / "resource/bust/npc_bayushi_courtier/neutral.png").is_file())
        busts = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf-8")
        self.assertIn('["Bayushi courtier"] = "npc_bayushi_courtier",', busts)

    def test_branches_and_revisit(self):
        import gen_maps as gen
        first, repeat = self.event["page"]
        self.assertEqual([(p["reqs"], p["cmdblock"]) for p in (first, repeat)], gen.MEMORIAL_PALE)
        intro, choice = first["cmdblock"]
        self.assertEqual(key("", intro["text"]), INTRO)
        self.assertEqual((choice["text0"], choice["text1"]), ("Eavesdrop (65%)", "Leave her."))
        listen, leave = choice["cmdblocks"]
        self.assertEqual(leave, [])
        tried, roll, outcome = listen
        self.assertEqual(tried, gen.setf("G836"))
        self.assertEqual(roll["code"], "W = ::Rokugan.roll( 65);")
        self.assertEqual(outcome["reqs"], [gen.flag("W")])
        success, failure = outcome["cmdblocks"]
        clue, point = success
        self.assertEqual(key(clue["name"], clue["text"]), CLUE)
        self.assertEqual(point, gen.setf("G833", 1, "+="))
        caught, rebuke, penalty, _ = failure
        self.assertEqual(key(caught["name"], caught["text"]), CAUGHT)
        self.assertEqual(penalty, gen.setf("G060", 1, "-="))
        self.assertEqual(repeat["reqs"], [gen.flag("G836")])
        follow, = repeat["cmdblock"]
        moods = json.loads((ROOT / "tools/bust_emotions.json").read_bytes())
        for c, k, emotion in [(rebuke, REBUKE, "sad"), (follow, RETURN, "worried")]:
            self.assertEqual(c["name"], NAME)
            self.assertEqual(key(c["name"], c["text"]), k)
            self.assertEqual(c["emo"], emotion)
            self.assertEqual(moods[NAME + "\t" + c["text"]], emotion)

    def test_pack(self):
        self.assertEqual({k for k, v in self.index.items() if v[0] == 53}, {REBUKE, RETURN})
        data = (VO / "voice53.pak").read_bytes()
        pos = 0
        for k in (REBUKE, RETURN):
            _, offset, size = self.index[k]
            self.assertEqual(offset, pos)
            self.assertEqual(data[offset:offset+4], b"OggS")
            pos += size
        self.assertEqual(len(data), pos)


def engine(case, verify=False):
    name = "bayushi_courtier_" + case
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    flags = "G831,G832,G834,G833=1,G1227=197,G060=46,G1244=2"
    answer = "1" if case == "leave" else "0"
    talk = "talkto 62 10"
    steps = ["wait 3000", check, talk]
    if case in ("caught", "heard"):
        steps += ["until G836 22000"]
        if case == "caught":
            steps += ["wait 6500", check, "shot " + name + "_rebuke", "wait 7400"]
        else:
            steps += ["wait 20300"]
        steps += [check, talk]
    elif case == "return":
        flags += ",G836"
    elif case != "leave":
        raise ValueError(case)
    steps += ["wait 2100", check, "shot " + name + "_speaker", "wait 8500", check]
    if not verify:
        import playbot
        _, late = playbot.launch(name, "M586", 62, 12, steps, lead="P105", vars_=flags, choice=answer,
                                 hidden=True, quiet=True, fast=False, secs=96, extra=["hear", "bayushicase " + case])
        assert not late, case
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_speaker.png")).is_file()
    assert not any(bad in log for bad in (" threw ", "AN ERROR", "BOT STUCK", "Exception in thread",
                                          "NOT reached", "NOT set", "[RT] voice:")), case
    expected = {"caught": [INTRO, CAUGHT, REBUKE, RETURN], "heard": [INTRO, CLUE, RETURN],
                "leave": [INTRO], "return": [RETURN]}[case]
    for kind in ("SAY", "END"):
        heard = re.findall(r"HEAR " + kind + r" (-?\d+)", log)
        actual = [k for k in heard if k in (INTRO, CAUGHT, REBUKE, CLUE, RETURN)]
        assert actual == expected, (case, kind, actual, expected)
    assert not any("HEAR CUT " + k in log for k in expected)
    final = {"caught": "1 1 45", "heard": "1 2 46", "return": "1 1 46", "leave": "0 1 46"}[case]
    assert re.findall(r"\[COURTIER\] M586 (\d+ \d+ \d+)", log)[-1] == final, case
    assert log.count("[COURTIER] chance 65") == int(case in ("caught", "heard"))
    if case != "leave":
        assert "[COURTIER] visible npc_bayushi_courtier" in log
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for test in sys.argv[2:] or ["caught", "heard", "leave", "return"]:
            engine(test, sys.argv[1] == "--check")
    else:
        unittest.main()
