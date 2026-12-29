"""EP553 in the castle town. Run --engine to exercise live choices or --check against prior logs."""
from hashlib import sha256
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

LAMP = "Lamplighter"
ROLE = "lamplighter"
ART = "npc_lamplighter"
ORDER = ["556033759", "1458831818", "-1808860251", "1529888648", "1067767518", "1904912945"]
RENSEI = "71862633"
HELLO, OIL, COIN, NO, WIN, LOSE = ORDER
CASES = {
    "hire":   ("0", [HELLO, OIL],              "19 3 1 0"),
    "short":  ("0", [HELLO, COIN],             "0 0 1 999"),
    "amends": ("1", [HELLO, NO],               "0 0 0 1000"),
    "charm":  ("1", [HELLO, RENSEI, WIN, OIL], "19 3 1 1000"),
    "lose":   ("1", [HELLO, RENSEI, LOSE],     "0 0 0 1000"),
    "leave":  ("2", [HELLO],                   "0 0 1 1000"),
}


def spoken(node):
    return [key(c["name"], c["text"]) for c in messages(node) if c["name"]]


class Lamplighter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")
        cls.event = cls.maps["M228"]["event"]["#27#"]
        cls.ask, cls.choices = cls.event["page"][0]["cmdblock"]

    def test_route(self):
        self.assertEqual(self.event["pos"], [84, 4, 21, 2])
        self.assertEqual(self.event["reqs0"], [dict(lvar="G293", op="!=", rvar=19),
                                             dict(lvar="G417", op="==", rvar=True)])
        self.assertEqual([self.choices[f"text{i}"] for i in range(3)],
                         ["Hire (1000 zeni, 3 uses).", "Charm to recruit (40%).", "Leave."])
        (pay,), (standing,), leave = self.choices["cmdblocks"]
        self.assertEqual(pay["reqs"], [dict(lvar="MONEY", op=">=", rvar=1000)])
        self.assertEqual(standing["reqs"], [dict(lvar="G416", op="<=", rvar=0)])
        hired, short = pay["cmdblocks"]
        poor, attempt = standing["cmdblocks"]
        self.assertEqual(hired[0], dict(cmd="cmd_moneyop", op=1, amount=1000))
        self.assertEqual(attempt[0]["name"], "Kakita Rensei")
        self.assertEqual(attempt[0]["emo"], "neutral")
        self.assertIn("::Rokugan.roll( 40)", attempt[1]["code"])
        won, lost = attempt[2]["cmdblocks"]
        self.assertEqual(won[1:], hired[1:])
        self.assertEqual([(c["lvar"], c["op"], c["rvar"]) for c in won if "lvar" in c],
                         [("G293", "=", 19), ("G294", "=", 3)])
        self.assertEqual((lost[1]["lvar"], lost[1]["op"], lost[1]["rvar"]), ("G416", "-=", 1))
        self.assertEqual(leave, [])
        for route, branch in [("hire", hired), ("short", short), ("amends", poor),
                              ("charm", [attempt[0], *won]), ("lose", [attempt[0], *lost]), ("leave", leave)]:
            self.assertEqual(spoken([self.ask, *branch]), CASES[route][1])

    def test_generator(self):
        import gen_maps as gm
        import hirelings
        record, = [r for r in hirelings.HIRELINGS if r["n"] == 19]
        self.assertEqual((record["name"], record["key"], record["sid"], record["charges"]),
                         (LAMP, "h_lamplighter", "S428", 3))
        self.assertEqual(record["bark"], "(trimming a wick)")
        self.assertTrue(record["won"].startswith("(laughing) Bites!"))

        class Capture:
            def talk(self, x, z, model, pages, reqs):
                self.model, self.body, self.reqs = model, pages[0][1], reqs

        stub = Capture()
        gm.hire_npc(stub, 84, 21, record)
        self.assertEqual((stub.model, stub.reqs), ("EP553", self.event["reqs0"]))
        self.assertEqual(spoken(stub.body), [HELLO, OIL, COIN, NO, RENSEI, WIN, OIL, LOSE])
        self.assertEqual(spoken(self.event["page"][0]), spoken(stub.body))
        self.assertEqual(spoken(self.event["page"][1]), [HELLO, OIL])

    def test_identity(self):
        followers = 0
        hires = []
        for mid, area in self.maps.items():
            for eid, event in area.get("event", {}).items():
                if any(c.get("name") == LAMP for c in messages(event)):
                    hires.append((mid, eid, event["mdlid"]))
                if event.get("mdlid") == "EP553" and event.get("moveaction") == "rt_follow":
                    self.assertEqual(event["reqs0"], [dict(lvar="G293", op="==", rvar=19)])
                    self.assertEqual(event["msg"], "(trimming a wick)")
                    self.assertEqual(list(messages(event)), [])
                    followers += 1
        self.assertGreater(followers, 500)
        self.assertEqual(hires, [("M228", "#27#", "EP553")])
        plugin = PROJECT / "plugin/rokugan"
        self.assertIn('["Lamplighter"] = "npc_lamplighter"', (plugin / "RokuganBustData.sk").read_text("utf8"))
        self.assertTrue((PROJECT / "resource/bust" / ART / "neutral.png").is_file())
        speech = (plugin / "RokuganVoice.sk").read_text("utf8").split("local followerLines = {", 1)[1].split("};", 1)[0]
        self.assertNotIn("[19]", speech)
        self.assertNotIn("EP553", speech)
        for m in (load(ROOT / "tools/_speaker_voices.json"), load(ROOT / "tools/voice_recorder/cast.json")["map"]):
            self.assertEqual([speaker for speaker in m if m[speaker] == ROLE], [LAMP])

    def test_pack(self):
        check_pack(self, 128, "bca4a08be7f0875a2571473a2242ab35a9476f9467bf98f44d542dad8aceac63", ORDER)
        idx = load(VO / "index.json")["lines"]
        self.assertEqual(idx[RENSEI], [5, 29574751, 31466])
        mouth = load(PROJECT / "resource/native_human/expressions/trav_rensei_speech.json")[RENSEI]
        self.assertEqual(sha256(mouth.encode()).hexdigest(),
                         "b3a2a086dc0d7f1dc64976e354cbc12cdfbfc4112bebf6782a3f74c6c72f1f07")


def native(route, check):
    name = "lamplighter_" + route
    shot = name + "_scene"
    answer, expected, state = CASES[route]
    if not check:
        import playbot
        probe = "evalf " + str(ROOT / "tools/test_lamplighter.sk")
        steps = ["wait 3500", probe, "talkto 84 21", "wait 2900", probe, "shot " + shot,
                 "wait 39000", probe, "pos"]
        _, late = playbot.launch(name, "M228", 84, 19, steps, lead="P101", choice=answer, vars_="G417,G416=1",
                                 hidden=True, fast=False, quiet=True, secs=105,
                                 extra=["hear", "wickcase " + route])
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |\[RT\] voice:", log)
    assert "[WICK] visible " + ART in log
    assert "[WICK] M228 " + ART + " " + state + " 1" in log
    if route in ("charm", "lose"):
        assert "[WICK] roll 40" in log
    for kind in ("SAY", "END", "CUT"):
        got = [k for k in re.findall(r"HEAR " + kind + r" (-?\d+)", log) if k in ORDER + [RENSEI]]
        assert got == ([] if kind == "CUT" else expected), (kind, expected, got)
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
