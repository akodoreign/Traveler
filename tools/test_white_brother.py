"""Test the White Brother’s dialogue in the shrine, including both party compositions."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

TOOLS = ROOT / "tools"
NAME, OTHER = "Katsuo the White Brother", "Kakita Rensei"
KEYS = ["-1767811363", "1743248711", "289804163"]
TURNS = [*KEYS[:2], "489452104", KEYS[2], "-1231170808"]
ROLE = "katsuo_the_white_brother"


def spoken(node):
    return [key(c["name"], c["text"]) for c in messages(node) if c["name"]]


class WhiteBrother(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        import white_sash
        cls.shrine = white_sash.original(cls.world["M227"])["event"]
        cls.page = cls.shrine["#5#"]["page"][0]
        cls.condition = cls.page["cmdblock"][0]
        cls.turns = cls.condition["cmdblocks"][0]

    def test_actor(self):
        self.assertEqual([key(NAME, c["text"]) for c in messages(self.world) if c["name"] == NAME], KEYS)
        self.assertEqual(self.shrine["#3#"]["mdlid"], "EP499")
        self.assertEqual(self.shrine["#3#"]["reqs0"], [dict(lvar="G400", op="==", rvar=False)])
        foe = load(PROJECT / "data/enemy.json")["E330"]
        self.assertEqual((foe["name"], foe["mdlid"], foe["rt_charmer"]), (NAME, "EP130", True))
        for ref in ("EP499", "EP130"):
            self.assertEqual(load(PROJECT / "resource/enemy_pic.json")[ref]["name"]["en"], NAME)
        bust = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf8")
        self.assertIn('["Katsuo the White Brother"] = "npc_katsuo_the_white_brother"', bust)
        cast = load(TOOLS / "voice_recorder/cast.json")
        self.assertIn(ROLE, cast["voices"])
        for table in (cast["map"], load(TOOLS / "_speaker_voices.json")):
            self.assertEqual([k for k, v in table.items() if v == ROLE], [NAME])
        self.assertNotIn("M227", load(VO / "events.json"))

    def test_his_turns(self):
        check_pack(self, 124, "7aeb3b822b16e13fd115b09de7e1e2c13090523fb76ff60c9be515337068e863", KEYS)
        self.assertEqual(spoken(self.turns), TURNS)
        self.assertEqual(self.page["trigger"], 5)
        self.assertEqual(self.condition["reqs"], [dict(lvar="G414", op="==", rvar=False)])
        self.assertEqual([(self.turns[n]["name"], self.turns[n].get("emo")) for n in range(2, 7)],
                         [(NAME, None), (NAME, None), (OTHER, "angry"), (NAME, None), (OTHER, "determined")])
        self.assertEqual(self.turns[4]["rtfx"], self.turns[5]["rtfx"])
        self.assertTrue(self.turns[6]["zoom"])

    def test_safe_passage(self):
        choice = self.turns[8]
        self.assertEqual(choice["reqs"], [dict(lvar="G397", op="==", rvar=True)])
        for branch, group, crew in [(0, 38, ["E330", "E332", "E332"]), (1, 39, ["E330", "E331", "E332"])]:
            fight = choice["cmdblocks"][branch][0]
            self.assertEqual((fight["mapid"], fight["gid"]), ("M001", group))
            self.assertEqual([e["id"] for e in self.world["M001"]["encount"][group]["enemies"]], crew)
        self.assertEqual([(self.turns[i]["lvar"], self.turns[i]["rvar"]) for i in (9, 11)],
                         [("G400", True), ("G401", True)])
        self.assertEqual(self.turns[-1]["dest"]["mapid"], "M220")

    def test_script_sources(self):
        import apply_dialog_fixes as fixes
        import gen_maps as gm
        original = gm.squid_shrine_2()[1].ev["#5#"]
        self.assertEqual(spoken(original), [*KEYS[:2], TURNS[-1]])
        extra, = [f for f in fixes.FIXES if f[:2] == ("after", "M227")]
        self.assertTrue(self.turns[3]["text"].endswith(extra[2]))
        self.assertEqual([key(row[0], row[1]) for row in extra[3]], TURNS[2:4])


def native(check):
    name = "test_white_brother"
    shot = name + "_scene"
    if not check:
        import playbot
        probe = str(TOOLS / (name + ".sk"))
        _, late = playbot.launch(name, "M227", 60, 24,
                                 ["wait 5200", "evalf " + probe, "wait 5200", "shot " + shot,
                                  "wait 32000", "vars G397 G400 G414"],
                                 lead="P101", lv="37", vars_="G388,G394,G395,G396,G397,G399",
                                 hidden=True, quiet=True, fast=False, extra=["hear", "clock 12"], secs=95)
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |\[RT\] voice:", log)
    assert log.count("[CHARMS] M227 1/0/0") == 1
    for tag in ("SAY", "END", "CUT"):
        got = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k in TURNS]
        assert got == ([] if tag == "CUT" else TURNS), (tag, got)
    print(name, "all five lines played without cuts or advancing the fight.")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        native(sys.argv[1] == "--check")
    else:
        unittest.main()
