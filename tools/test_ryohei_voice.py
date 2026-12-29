"""Check Ryohei's offer, both outcomes and his single speaking role. --engine or --check for native proof."""
from copy import deepcopy
import re
import sys
import unittest

from apply_script_edits import apply
from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

TOOLS = ROOT / "tools"
NAME = "Ryohei the Eldest"
ROLE = "ryohei_the_eldest"
WORDS = [
    "Captain Kakita. I'm Ryohei. I've come to talk terms.",
    "My crews will die for the White Brother. I'd rather they didn't.",
    "Give us safe passage. My crews will lay down their arms, and I'll leave the shrine's back door open.",
    "You're a strange Crane. I'll tell my children about you.",
    "...I thought you'd say that. You have that face.",
]
ACTIVE = ["804964156", "1487929504", "-2094084758", "1721676085", "-126116021"]
RETAINED = {'-745684437': [1, 7096873, 29221], '1387765723': [1, 2686923, 40595], '533203615': [5, 27315704, 25075], '-508440965': [5, 28337967, 24900]}
YES, NO = "533203615", "-508440965"


def spoken(node):
    return [key(c["name"], c["text"]) for c in messages(node) if c["name"]]


class WhiteFlag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.island = cls.world["M225"]["event"]
        cls.meeting = cls.island["#4#"]
        cls.offer = cls.meeting["page"][0]["cmdblock"][0]["cmdblocks"][0]

    def test_one_tactician(self):
        self.assertEqual([c["text"] for c in messages(self.world) if c["name"] == NAME], WORDS)
        actors = {(mid, eid) for mid, m in self.world.items() for eid, e in m.get("event", {}).items()
                  if e.get("mdlid") == "EP540"}
        self.assertEqual(actors, {("M225", "#3#"), ("M227", "#4#")})
        foe = load(PROJECT / "data/enemy.json")["E331"]
        self.assertEqual((foe["name"], foe["mdlid"]), (NAME, "EP512"))
        art = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf8")
        self.assertIn('["Ryohei the Eldest"] = "npc_ryohei_the_eldest"', art)
        self.assertTrue((PROJECT / "resource/bust/npc_ryohei_the_eldest/neutral.png").is_file())
        cast = load(TOOLS / "voice_recorder/cast.json")
        self.assertIn(ROLE, cast["voices"])
        for table in (cast["map"], load(TOOLS / "_speaker_voices.json")):
            self.assertEqual([k for k, v in table.items() if v == ROLE], [NAME])
        self.assertNotIn("M225", load(VO / "events.json"))

    def test_offer(self):
        self.assertEqual(self.meeting["page"][0]["trigger"], 5)
        self.assertEqual(self.meeting["page"][0]["cmdblock"][0]["reqs"],
                         [dict(lvar=k, op="==", rvar=False) for k in
                          ("G396", "G397", "G400", "G401", "G415", "G402")])
        self.assertIn("Ryohei the Eldest", self.offer[1]["text"])
        self.assertEqual(spoken(self.offer[:5]), ACTIVE[:3])
        choice = self.offer[5]
        self.assertEqual((choice["text0"], choice["text1"]), ("Grant safe passage.", "Refuse him."))
        yes, no = choice["cmdblocks"]
        self.assertEqual(spoken(yes), [YES, ACTIVE[3]])
        self.assertEqual(spoken(no), [NO, ACTIVE[4]])
        self.assertEqual((yes[0]["act"], yes[0]["emo"], no[0]["emo"]), ("nod", "determined", "angry"))
        self.assertEqual(self.offer[7]["text"], "Objective: Reach the White Squid shrine.")
        self.assertEqual((self.offer[8]["lvar"], self.offer[8]["rvar"]), ("G1227", 33))

    def test_recordings(self):
        self.assertEqual([key(NAME, line) for line in WORDS], ACTIVE)
        check_pack(self, 122, "2542faf2dd9e104e3a9e7eb521966d1a8d927fb297fee61ee25ee0e8121451e6", ACTIVE)
        index = load(VO / "index.json")["lines"]
        for code, location in RETAINED.items():
            self.assertEqual(index[code], location)
        self.assertFalse(set(spoken(self.meeting)).intersection(("-745684437", "1387765723")))

    def test_regeneration(self):
        # Run just this event through the same final text pass as the generated chapter.
        import gen_maps as gm
        stage = {"M225": {"event": gm.heavenly_sheen_isle()[1].ev}}
        table = [e for e in load(TOOLS / "_script_edits.json") if e["map"] == "M225"]
        self.assertEqual(apply(stage, table), (5, 0, []))
        page = stage["M225"]["event"]["#4#"]
        self.assertEqual(spoken(page), spoken(self.meeting))
        again = deepcopy(stage)
        self.assertEqual(apply(stage, table), (0, 5, []))
        self.assertEqual(stage, again)


def native(check):
    name = "test_ryohei_voice"
    shot = name + "_scene"
    if not check:
        import playbot
        probe = str(TOOLS / (name + ".sk"))
        _, late = playbot.launch(name, "M225", 54, 18,
                                 ["wait 5200", "evalf " + probe, "wait 6400", "shot " + shot,
                                  "wait 48000", "vars G396 G397 G398"],
                                 lead="P101", lv="37", vars_="G388,G394,G395",
                                 hidden=True, quiet=True, fast=False, extra=["hear", "clock 12"], secs=110)
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |\[RT\] voice:", log)
    assert log.count("[TRUCE] M225 0/0/0") == 1
    expected = ACTIVE[:3] + [YES, ACTIVE[3], NO, ACTIVE[4]]
    for tag in ("SAY", "END", "CUT"):
        got = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k in expected or k in RETAINED]
        assert got == ([] if tag == "CUT" else expected), (tag, got)
    print(name, "seven complete turns with both of Rensei's original replies.")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        native(sys.argv[1] == "--check")
    else:
        unittest.main()
