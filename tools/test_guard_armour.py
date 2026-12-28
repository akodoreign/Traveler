"""The detective can come back to the armour after hearing Satomi out.

Static tests by default. --engine [case ...] records normal speed playback
on a complete bench. --check [case ...] verifies those logs and shots.
"""
import hashlib
import itertools
import math
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
from test_nezumi_guards import ROOT, PROJECT, VO, load, messages

NATSU = "Hiruma Natsuko"
STAND, SHINE, RELATION, HIS, REPEAT = "-807077069", "1160901690", "-1627623943", "1104786157", "-606434987"
NEW = [SHINE, RELATION, HIS]
PRIOR = ["127342539", "-1570579309"]
AFTER = ("G1840", "G1842", "G048", "G049", "G050")
LABEL = '::Rokugan.eggClue("armour");'
CLOSE = "::Rokugan.closeEggClue();"
CASES = {
    "tea": (["G017", "G018"], [STAND, *NEW]),
    "never": ([], [STAND, SHINE]),
    "once": (["G018"], [STAND, SHINE]),
    "legacy": (["G043", "G017", "G018"], [RELATION, HIS]),
    "entry": (["G045", "G017", "G018"], [STAND, *NEW]),
    "met": (["G017", "G018", "G1840"], [STAND]),
    "after": (["G043", "G017", "G018", "G049"], [REPEAT]),
}


def walk(cmds, state):
    for step in cmds:
        if step["cmd"] == "cmd_if":
            assert all(r["op"] == "==" for r in step["reqs"])
            idx = 0 if all(state.get(r["lvar"], False) == r["rvar"] for r in step["reqs"]) else 1
            if idx < len(step["cmdblocks"]):
                yield from walk(step["cmdblocks"][idx], state)
        elif step["cmd"] == "cmd_compute":
            assert step["op"] == "="
            state[step["lvar"]] = step["rvar"]
        elif step["cmd"] == "cmd_showmsg":
            yield key(step["name"], step["text"])
        elif step["cmd"] == "cmd_script":
            yield step["code"]
        elif step["cmd"] == "cmd_wait":
            yield step["time"]
        else:
            raise AssertionError(step["cmd"])


class Armour(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.event = cls.world["M132"]["event"]["#4#"]
        cls.cmds = cls.event["page"][0]["cmdblock"]

    def test_knowledge(self):
        satomi = self.world["M123"]["event"]["#2#"]["page"]
        self.assertTrue(any("Seppun Ryozo" in c["text"] for c in messages(satomi[1])))
        self.assertEqual(satomi[1]["cmdblock"][-1]["lvar"], "G017")
        self.assertFalse(load(PROJECT / "data/gvar.json")["G1756"]["defval"])
        for flags, sequence in CASES.values():
            state = dict(G1320=True, **dict.fromkeys(flags, True))
            steps = list(walk(self.cmds, state))
            self.assertEqual([s for s in steps if s in [STAND, *NEW, REPEAT]], sequence)
            self.assertEqual(list(walk(self.cmds, state)), [REPEAT])
        state = {"G1320": True, "G018": True}
        self.assertEqual(list(walk(self.cmds, state)), [STAND, LABEL, 2000, CLOSE, SHINE])
        self.assertTrue(state["G043"])
        self.assertNotIn("G1756", state)
        state["G017"] = True
        self.assertEqual(list(walk(self.cmds, state)), [LABEL, 2000, CLOSE, RELATION, HIS])
        self.assertTrue(state["G1756"])
        self.assertEqual(list(walk(self.cmds, state)), [REPEAT])

    def test_exhaustive(self):
        flags = ("G1320", "G017", "G018", "G043", "G1756", "G045", *AFTER)
        for bits in itertools.product((False, True), repeat=len(flags)):
            state = dict(zip(flags, bits))
            seen = state["G043"]
            early = state["G1320"] and not any(state[k] for k in AFTER)
            known = early and state["G017"] and not state["G1756"]
            wanted = [STAND] if not seen else []
            if not seen or known:
                wanted.extend((LABEL, 2000, CLOSE))
            else:
                wanted.append(REPEAT)
            if early and not seen:
                wanted.append(SHINE)
            if known:
                wanted.extend((RELATION, HIS))
            expected = dict(state, G043=True, G1756=known or state["G1756"])
            self.assertEqual(list(walk(self.cmds, state)), wanted)
            self.assertEqual(state, expected)
            self.assertEqual(list(walk(self.cmds, state)), [REPEAT])
            self.assertEqual(state, expected)

    def test_source_and_label(self):
        import gen_maps
        fresh = gen_maps.make("M132")[1].ev["#4#"]
        self.assertEqual(fresh["page"], self.event["page"])
        self.assertEqual(fresh["pos"], [62, 3, 22, 2])
        self.assertEqual(self.event["pos"], fresh["pos"])
        self.assertEqual([p["trigger"] for p in self.event["page"]], [1])
        self.assertEqual(self.world["M132"]["event"]["#88#"]["mdlid"], "EP211")
        plug = (PROJECT / "plugin/rokugan/RokuganEggAltar.sk").read_text("utf8")
        self.assertIn('"Seppun guard armour"', plug)
        self.assertIn('_setstopfunc("rt_egg_clue",@() ::Rokugan.closeEggClue())', plug)
        self.assertTrue((PROJECT / "resource/efx/battleui/white.png").is_file())

    def test_audio_and_lips(self):
        index = load(VO / "index.json")["lines"]
        self.assertEqual({k for k, entry in index.items() if entry[0] == 70}, set(NEW))
        pack = (VO / "voice70.pak").read_bytes()
        self.assertEqual(hashlib.sha256(pack).hexdigest(), "f0a8f3d4a3cfc66fad44c0c3210dd862c3872edd3c214cfcf3eac93abe77fd08")
        tracks = load(PROJECT / "resource/native_human/expressions/trav_natsuko_speech.json")
        for k in PRIOR:
            self.assertIn(k, tracks)
            self.assertNotEqual(index[k][0], 70)
        emotions = load(ROOT / "tools/bust_emotions.json")
        self.assertTrue((PROJECT / "resource/bust/natsuko/surprised.png").is_file())
        spoken = [c for c in messages(self.event) if c["name"]]
        self.assertEqual([key(c["name"], c["text"]) for c in spoken], NEW)
        offset = 0
        for c, k in zip(spoken, NEW):
            self.assertEqual((c["name"], c["emo"]), (NATSU, "surprised"))
            self.assertEqual(emotions[NATSU + "\t" + c["text"]], c["emo"])
            _, pos, size = index[k]
            self.assertEqual(pos, offset)
            clip = pack[pos:pos+size]
            self.assertEqual(clip[28:35], b"\x01vorbis")
            self.assertEqual(clip[39], 1)
            rate = int.from_bytes(clip[40:44], "little")
            self.assertEqual(rate, 24000)
            last = clip.rindex(b"OggS")
            samples = int.from_bytes(clip[last+6:last+14], "little")
            track = tracks[k]
            self.assertEqual(len(track), math.ceil(samples * 25 / rate))
            self.assertEqual(track[0]+track[-1], "00")
            self.assertTrue(set(track) <= set("0123"))
            self.assertTrue(all(abs(int(x)-int(y)) <= 1 for x,y in zip(track,track[1:])))
            offset += size
        self.assertEqual(len(pack), offset)


def engine(case, check):
    flags, keys = CASES[case]
    name = "guard_armour_" + case
    shot = name + "_scene"
    if not check:
        import playbot
        start = "G100,G101,G011,G012,G014,G015,G021,G022,G024,G040,G041,G042".split(",")
        steps = ["wait 2000", "talkto 62 22", "wait 3770" if STAND in keys else "wait 200",
                 "shot " + shot, "untilmap M132 26000", "wait 900", "vars G043 G1756",
                 "talkto 62 22", "untilmap M132 12000", "wait 600"]
        _, late = playbot.launch(name, "M132", 62, 20, steps, lead="P100", lv="32", quiet=True,
                                 vars_=",".join(start+flags), fast=False, hidden=True, secs=105,
                                 extra=["tank", "hear"])
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot+".png")).is_file()
    assert not any(s in log for s in ("AN ERROR", " threw ", "NOT reached", "NOT set", "[RT] voice:"))
    assert "BOT var G043 = true" in log
    assert ("BOT var G1756 = true" in log) == (HIS in keys)
    assert log.count("[RT] EGG clue armour") == int(keys != [REPEAT])
    for tag in ("SAY", "END", "CUT"):
        played = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in [*NEW,*PRIOR,STAND,REPEAT]]
        assert played == ([] if tag == "CUT" else keys + [REPEAT]), (case, tag, played)
    print(case, "ok")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
