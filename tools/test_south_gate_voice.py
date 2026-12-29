"""South gate guard at the Ink Door. --engine [cases] or --check [cases] for native traces."""
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

CAPTAIN = "South gate captain"
NAME = "south_gate_captain"
OLD, EARLY, LATE = "-1251893390", "-2080965529", "245004263"
ROAD = "-868807981"
BLOCK = "I closed the road to Izumida. If it's news you're after, try the palace."
HOUSE = "I've closed the road to Izumida. Seppun Ushimo's at home, in the house with the shutters closed. Go gently."


def writes(obj, key):
    if isinstance(obj, dict):
        if obj.get("cmd") == "cmd_compute" and obj["lvar"] == key:
            yield obj
        for value in obj.values():
            yield from writes(value, key)
    elif isinstance(obj, list):
        for value in obj:
            yield from writes(value, key)


def enabled(reqs, flags):
    return all(r["op"] == "==" and flags.get(r["lvar"], False) == r["rvar"] for r in reqs or [])


class SouthCaptain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")
        cls.ev = cls.maps["M323"]["event"]
        cls.gate = cls.ev["#130#"]

    def test_audio(self):
        check_pack(self, 113, "0f35caab2f46d978eba3aefae3a6b3ef330d6934d8b5e6ffdecf9da6bcb790f2", [EARLY, LATE])
        index = load(VO / "index.json")["lines"]
        self.assertEqual(index[OLD], [1, 8161223, 71110])
        self.assertEqual(index[ROAD], [2, 20408625, 41480])
        self.assertEqual(key(CAPTAIN, BLOCK), EARLY)
        self.assertEqual(key(CAPTAIN, HOUSE), LATE)
        self.assertNotIn("gate captain", BLOCK.lower())

    def test_individual(self):
        self.assertEqual(self.gate["mdlid"], "EP612")
        self.assertEqual(self.gate["pos"], [8, 4, 18, 1])
        cast = load(ROOT / "tools/voice_recorder/cast.json")
        self.assertIn(NAME, cast["voices"])
        for mapping in (cast["map"], load(ROOT / "tools/_speaker_voices.json")):
            self.assertEqual([n for n, role in mapping.items() if role == NAME], [CAPTAIN])
        portraits = (PROJECT / "plugin/rokugan/RokuganBustGeneric.sk").read_text("utf8")
        self.assertIn('["South gate captain"] = "npc_gate_guard"', portraits)
        self.assertTrue((PROJECT / "resource/bust/npc_gate_guard/neutral.png").is_file())
        self.assertEqual([m["text"] for m in messages(self.maps) if m["name"] == CAPTAIN], [BLOCK, HOUSE])
        for number in ("#11#", "#12#"):
            self.assertEqual(self.ev[number]["role"], "villager")
            self.assertEqual(self.ev[number]["mdlid"], "EP612")
        palace = self.maps["M326"]["event"]["#6#"]
        self.assertEqual(palace["mdlid"], "EP612")
        self.assertEqual({m["name"] for m in messages(palace) if m["name"]}, {"Palace guard"})

    def test_clue_sources(self):
        # The short caution at the gate only follows one of two disclosures.
        ask = self.maps["M322"]["event"]["#6#"]
        self.assertEqual(list(writes(self.maps, "G750")), [dict(cmd="cmd_compute", lvar="G750", op="=", rvar=True)])
        self.assertEqual(len(list(writes(ask, "G750"))), 1)
        self.assertTrue(any(m["name"] == "Seppun Ushimo" and "My wife. Tsuhime. She's dying." in m["text"]
                            for m in messages(ask)))
        palace = self.maps["M326"]["event"]
        reveal = palace["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        tip = next(c for c in reveal if c.get("cmd") == "cmd_if" and list(writes(c, "G772")))
        self.assertEqual(tip["reqs"], [dict(lvar="G750", op="==", rvar=True)])
        advice = palace["#6#"]["page"][1]
        self.assertIn(dict(lvar="G771", op="==", rvar=True), advice["reqs"])
        self.assertIn("She's dying, they say.", advice["cmdblock"][0]["text"])
        unlock = dict(cmd="cmd_compute", lvar="G772", op="=", rvar=True)
        self.assertEqual(advice["cmdblock"][1], unlock)
        self.assertEqual(tip["cmdblocks"][0], [unlock])
        self.assertEqual(list(writes(self.maps, "G772")), [unlock, unlock])

    def test_road_and_shuttered_house(self):
        gate = self.gate
        self.assertEqual(gate["reqs0"], [dict(lvar="G775", op="==", rvar=False)])
        self.assertEqual([p["trigger"] for p in gate["page"]], [2, 2])
        self.assertEqual([p["reqs"] for p in gate["page"]], [None, [dict(lvar="G772", op="==", rvar=True)]])
        for p in gate["page"]:
            self.assertEqual([c["cmd"] for c in p["cmdblock"]], ["cmd_showmsg"])
        house, road = self.ev["#4#"], self.ev["#128#"]
        self.assertEqual((house["dest"]["mapid"], road["dest"]["mapid"]), ("M327", "M333"))
        close, clear = self.ev["#6#"]["page"]
        self.assertEqual(key("", close["cmdblock"][0]["text"]), ROAD)
        self.assertFalse(clear["cmdblock"])
        for known in (False, True):
            for open_ in (False, True):
                flags = {"G772": known, "G775": open_}
                chosen = next((p["cmdblock"][0]["text"] for p in reversed(gate["page"])
                               if enabled(gate["reqs0"], flags) and enabled(p["reqs"], flags)), None)
                self.assertEqual(chosen, None if open_ else HOUSE if known else BLOCK)
                self.assertEqual(enabled(house["reqs0"], flags), known)
                self.assertEqual(enabled(road["reqs0"], flags), open_)
                self.assertEqual(enabled(clear["reqs"], flags), open_)

    def test_regeneration(self):
        import road_blocks as roads
        world = self.maps
        generated, guards = roads.build("M323", world["M323"], load(roads.GROUND)["M323"],
                                        load(roads.OUT.parent / "index.json"), world)
        self.assertEqual(guards, [dict(self.gate, name=None)])
        self.assertEqual(generated, load(roads.OUT)["M323"])
        self.assertEqual([b["flag"] for b in generated], ["G775"])
        self.assertFalse([row for row in roads.CUT if row[0] == "M323"])


FLAGS = "G100,G101,G710,G711,G712,G722,G723,G726,G727,G747,G748=64,G749,G752,G759,G765,G769"
CASES = {
    "closed": ("", [EARLY]),
    "asked": (",G750,G772", [LATE]),
    "guard": (",G770=2,G771,G772", [LATE]),
    "open": (",G770=2,G771,G772,G775", []),
}


def native(case, check=False):
    flags, expected = CASES[case]
    name = "south_gate_" + case
    if not check:
        import playbot
        with TemporaryDirectory() as temp:
            probe = Path(temp) / "state.sk"
            probe.write_text('printf("[SOUTH] %S %d %d\\n", ::rpgstage.mapid, '
                             '::rpgvar["G772"] ? 1 : 0, ::rpgvar["G775"] ? 1 : 0); flushStdOut();',
                             encoding="utf8")
            x, z = (6, 28) if case == "open" else (10, 18)
            action = ["hold left 1400", "untilmap M333 16700"] if case == "open" else ["talkto 8 18"]
            steps = ["wait 3800", *action, "wait 1260", "shot " + name + "_scene", "wait 11100",
                     "evalf " + str(probe)]
            _, late = playbot.launch(name, "M323", x, z, steps, vars_=FLAGS + flags, lead="P102",
                                     lv="31", quiet=True, hidden=True, fast=False, extra=["hear", "clock 15"], secs=88)
            assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in [OLD, EARLY, LATE]]
        assert heard == ([] if tag == "CUT" else expected), (case, tag, heard)
    state = "M333 1 1" if case == "open" else "M323 0 0" if case == "closed" else "M323 1 0"
    assert "[SOUTH] " + state in log, (case, state)
    print(case, expected, state, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
