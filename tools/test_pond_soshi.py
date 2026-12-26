"""Koi pond playback and guaranteed listen. --engine runs live cases; --check re-reads logs."""
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
from test_gallery import INTERACT, PROJECT, ROOT, commands

ROLE, NAME = "pond_soshi", "Soshi courtier"
LINE = "She was listening. Good. Now it will travel."
INTRO, CLUE, FAIL = "1658060701", "-1131709833", "-1669725697"
OLD, POND = "1763869872", "1764913702"
VO = PROJECT / "resource/voice_en"


class Pond(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]
        cls.routes = json.loads((VO / "events.json").read_bytes())
        cls.area = cls.world["M586"]["event"]
        actor = cls.area["#11#"]
        cls.first, cls.after = actor["page"]

    def test_guaranteed_listen(self):
        import gen_maps as gen
        first, repeat = self.first, self.after
        self.assertEqual([(p["reqs"], p["cmdblock"]) for p in (first, repeat)], gen.MEMORIAL_SOSHI)
        intro, choice = first["cmdblock"]
        self.assertEqual(key("", intro["text"]), INTRO)
        self.assertEqual((choice["text0"], choice["text1"]), ("Eavesdrop (100%)", "Leave them."))
        take, leave = choice["cmdblocks"]
        self.assertEqual(leave, [])
        # W is assigned true before the check. The legacy failure is unreachable.
        self.assertEqual(take[:2], [gen.setf("G834"), gen.setf("W")])
        self.assertEqual(len(take), 3)
        check = take[2]
        self.assertEqual((check["cmd"], check["reqs"]), ("cmd_if", [gen.flag("W")]))
        success, failure = check["cmdblocks"]
        msg, reward = success
        self.assertEqual(key(msg["name"], msg["text"]), CLUE)
        self.assertEqual(reward, gen.setf("G833", 1, "+="))
        self.assertEqual(key(failure[1]["name"], failure[1]["text"]), FAIL)
        self.assertNotIn("roll(", str(first))
        self.assertEqual(repeat["reqs"], [gen.flag("G834")])
        line, = repeat["cmdblock"]
        self.assertEqual((line["name"], line["text"], line["emo"]), (NAME, LINE, "happy"))
        self.assertEqual(json.loads((ROOT / "tools/bust_emotions.json").read_bytes())[NAME + "\t" + LINE], "happy")

    def test_scope(self):
        matches = [(m, e, p, name) for m, events in self.routes.items() for e, pages in events.items()
                   for p, names in pages.items() for name, actor in names.items() if actor == ROLE]
        self.assertEqual(matches, [("M586", "11", "1", NAME)])
        self.assertNotIn(NAME, self.routes["M586"]["11"].get("0", {}))
        # EP620 is a reused field model. Even the two visible figures by the pond are distinct.
        for event in [self.area["#10#"], self.area["#11#"], self.world["M499"]["event"]["#25#"],
                      self.world["M584"]["event"]["#8#"]]:
            self.assertEqual(event["mdlid"], "EP620")
        self.assertNotEqual(self.area["#10#"]["pos"], self.area["#11#"]["pos"])
        gallery = self.world["M499"]["event"]["#25#"]
        self.assertEqual(len([c for c in commands(gallery) if c.get("name") == NAME]), 3)
        self.assertIn("Soshi Nobuo", str(self.world["M584"]["event"]["#8#"]))
        self.assertTrue((PROJECT / "resource/bust/npc_soshi_courtier/neutral.png").is_file())
        self.assertEqual(key(NAME, LINE, npc_id=ROLE), POND)
        self.assertEqual(key(NAME, LINE), OLD)

    def test_pack(self):
        self.assertEqual({k for k, v in self.index.items() if v[0] == 52}, {POND})
        data = (VO / "voice52.pak").read_bytes()
        self.assertTrue(data.startswith(b"OggS"))
        self.assertEqual(self.index[POND], [52, 0, len(data)])
        self.assertEqual(self.index[OLD], [1, 36846931, 26697])
        self.assertEqual(self.index[FAIL], [1, 36310737, 23011])


def engine(case, verify=False):
    name = "pond_soshi_" + case
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    photo = ["wait 1700", check, "shot " + name + "_speaker", "wait 5800", check]
    answer = "1" if case == "leave" else "0"
    if case == "gallery":
        mid, lead, x, z = "M511", "P103", 70, 60
        flags = "G489,G1875,G1876"
        steps = ["wait 2600", "warp M499 39 21", "wait 2300", "face 39 19", *INTERACT,
                 "until G1885 30000", "wait 700", check]
        expected = []
    else:
        mid, lead, x, z = "M586", "P105", 35, 17
        flags = "G831,G832,G1227=197,G060=46,G1244=2"
        steps = ["wait 2900", "talkto 35 19"]
        if case == "listen":
            steps += ["until G834 20000", "until G833 30000", "wait 1450", check, "talkto 35 19", *photo]
            expected = [INTRO, CLUE, POND]
        elif case == "leave":
            steps += ["wait 10300", check]
            expected = [INTRO]
        elif case == "return":
            flags += ",G834,G833=1"
            steps += photo
            expected = [POND]
        else:
            raise ValueError(case)
    if not verify:
        import playbot
        _, late = playbot.launch(name, mid, x, z, steps, lead=lead, vars_=flags, choice=answer,
                                 hidden=True, quiet=True, fast=False, secs=95, extra=["hear"])
        assert not late, case
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(bad in log for bad in
        (" threw ", "NOT reached", "AN ERROR", "BOT STUCK", "Exception in thread", "NOT set", "[RT] voice:"))
    for kind in ("SAY", "END"):
        hits = re.findall(r"HEAR " + kind + r" (-?\d+)", log)
        actual = [k for k in hits if k in (INTRO, CLUE, FAIL, POND, OLD)]
        assert actual == expected, (case, kind, actual, expected)
    assert not any("HEAR CUT " + k in log for k in expected)
    if case == "gallery":
        assert "BOT flag G1885 set" in log and "MSG Soshi courtier:" in log
    else:
        result = "0 0 46" if case == "leave" else "1 1 46"
        assert "[POND] M586 " + result in log, case
        if case != "leave":
            assert "[POND] visible npc_soshi_courtier" in log and (out / (name + "_speaker.png")).is_file()
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for test in sys.argv[2:] or ["listen", "leave", "return", "gallery"]:
            engine(test, sys.argv[1] == "--check")
    else:
        unittest.main()
