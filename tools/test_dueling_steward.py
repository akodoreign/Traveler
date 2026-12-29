"""One steward at the eastern curtain in Kyuden Doji."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

NAME = "Dueling ground steward"
ACTOR = "dueling_ground_steward"
OLD = "993794818"
NEW = "-219948201"
CUE = ("The gates open at dawn on duel day. Not a breath before. Get a good night's sleep. "
       "The painters never miss a yawn.")


class DuelingSteward(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.town = cls.world["M228"]["event"]
        cls.steward = cls.town["#134#"]

    def test_dawn(self):
        # Sleeping in town is insufficient. The story vigil in Rensei's room opens the route.
        vigil = self.world["M550"]["event"]["#9#"]["page"][0]["cmdblock"][0]
        closed = dict(lvar="G1647", op="==", rvar=False)
        opened = dict(closed, rvar=True)
        self.assertEqual(vigil["reqs"], [closed, dict(lvar="G437", op="==", rvar=True)])
        night = vigil["cmdblocks"][0]
        self.assertEqual(night[0], dict(cmd="cmd_compute", lvar="G1647", op="=", rvar=True))
        self.assertIn("Dawn.", [m["text"] for m in messages(night)])
        self.assertEqual(self.steward["reqs0"], [closed])
        self.assertEqual(self.steward["pos"], [153, 4, 18, 3])
        east = self.town["#131#"]
        self.assertEqual((east["dest"], east["reqs0"]), ({"mapid": "M235", "evid": 1}, [opened]))
        self.assertEqual(self.town["#4#"]["reqs0"], [opened])
        warning, clear = self.town["#5#"]["page"]
        self.assertIn("The road east", warning["cmdblock"][0]["text"])
        self.assertEqual((clear["reqs"], clear["cmdblock"]), ([opened], []))
        duel = self.world["M235"]["event"]["#8#"]["page"][1]
        self.assertEqual(duel["reqs"], [dict(lvar="G430", op="==", rvar=False), opened])

    def test_regenerate(self):
        import road_blocks as roads
        produced, guards = roads.build("M228", self.world["M228"], load(roads.GROUND)["M228"],
                                       load(roads.OUT.parent / "index.json"), self.world)
        self.assertEqual(produced, load(roads.OUT)["M228"])
        self.assertEqual([r["flag"] for r in produced], ["G1647"])
        self.assertEqual(guards, [dict(self.steward, name=None)])
        self.assertEqual([r["text"] for r in messages(self.steward)], [CUE])

    def test_one_steward(self):
        self.assertEqual(self.steward["mdlid"], "EP551")
        self.assertEqual([m["text"] for m in messages(self.world) if m.get("name") == NAME], [CUE])
        # Neither matching dress nor a shared portrait identifies this speaker.
        for eid in ("#3#", "#17#", "#69#"):
            self.assertEqual(self.town[eid]["mdlid"], "EP551")
            self.assertNotIn(NAME, [m["name"] for m in messages(self.town[eid])])
        self.assertEqual(self.town["#69#"]["reqs0"], [dict(lvar="G293", op="==", rvar=42)])
        generic = (PROJECT / "plugin/rokugan/RokuganBustGeneric.sk").read_text("utf8")
        self.assertIn('["Dueling ground steward"] = "npc_gate_guard"', generic)
        for casts in (load(ROOT / "tools/voice_recorder/cast.json")["map"], load(ROOT / "tools/_speaker_voices.json")):
            self.assertEqual([k for k, v in casts.items() if v == ACTOR], [NAME])
            for other in ("Daidoji guard", "Daidoji road guard", "Gate guard", "Crane Ashigaru"):
                self.assertNotEqual(casts[other], ACTOR)

    def test_pack(self):
        check_pack(self, 131, "08da6abff33a0d0b97790a165eff17aa92600053b82ea92ce9fdfe7a5cf89829", [NEW])
        self.assertEqual(key(NAME, CUE), NEW)
        self.assertEqual(load(VO / "index.json")["lines"][OLD], [1, 1857045, 53327])


CASES = ("early", "eve", "open")


def native(case, check):
    name = "duel_road_" + case
    enter = case == "open"
    if not check:
        import playbot
        with TemporaryDirectory() as temp:
            probe = Path(temp) / "state.sk"
            probe.write_text('printf("[CURTAIN] %S %d %d\\n", ::rpgstage.mapid, '
                             '::rpgvar["G437"] ? 1 : 0, ::rpgvar["G1647"] ? 1 : 0); flushStdOut();',
                             encoding="utf8")
            flags = "G403,G417" + (",G437" if case != "early" else "") + (",G1647,G430" if enter else "")
            # G430 here avoids initiating a duel in a voice test.
            action = ["hold right 2100", "untilmap M235 20000"] if enter else ["talkto 153 18"]
            steps = ["wait 3700", *action, "wait 1420", "shot " + name + "_scene", "wait 9500",
                     "evalf " + str(probe)]
            _, late = playbot.launch(name, "M228", 151, 18, steps, lead="P101", lv="41", vars_=flags,
                                     quiet=True, hidden=True, fast=False, extra=["hear", "clock 12"], secs=90)
            assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |\[RT\] voice:|BOT STUCK", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in (OLD, NEW)]
        assert heard == ([] if enter or tag == "CUT" else [NEW]), (case, tag, heard)
    state = "M235 1 1" if enter else "M228 1 0" if case == "eve" else "M228 0 0"
    assert "[CURTAIN] " + state in log
    print(case, state, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
