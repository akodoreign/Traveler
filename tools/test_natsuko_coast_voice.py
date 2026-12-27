
"""Natsuko's cave and tea-house exchanges. Optional --engine or --check [cave ask accept refuse missing]."""
import hashlib
import json
import re
import sys
import unittest

from pack_voices import key
from test_gallery import PROJECT, ROOT, commands

VOICE = PROJECT / "resource/voice_en"
MOUTH = PROJECT / "resource/native_human/expressions/trav_natsuko_speech.json"
ACTOR = "Hiruma Natsuko"
CAVE = {"-1213707434": "worried", "1892996583": "neutral", "990618863": "happy"}
ASK = {"-1344553946": "happy", "1763269018": "neutral"}
FOUND = {"-921389614": "neutral"}
ACCEPT = {"2052546692": "happy"}
REFUSE = {"1114967428": "happy"}
MISSING = {"-1807438227": "worried"}
ALL = {**CAVE, **ASK, **FOUND, **ACCEPT, **REFUSE, **MISSING}


def clips(block):
    return [(key(c["name"], c["text"]), c.get("emo")) for c in commands(block)
            if c["cmd"] == "cmd_showmsg" and c.get("name") == ACTOR]


class TestCoastVoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.tea = cls.world["M123"]["event"]["#2#"]["page"]
        cls.index = json.loads((VOICE / "index.json").read_bytes())["lines"]

    def test_actor_and_emotions(self):
        for cast in (json.loads((ROOT / "tools/_speaker_voices.json").read_bytes()),
                     json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())["map"]):
            self.assertEqual(cast[ACTOR], "natsuko")
        routes = json.loads((VOICE / "events.json").read_bytes())
        hits = [(mid, eid, i, clip, mood) for mid, m in self.world.items()
                for eid, e in m.get("event", {}).items() for i, pg in enumerate(e.get("page", []))
                for clip, mood in clips(pg) if clip in ALL]
        expected = []
        for mid, number, i, group in (("M102", "91", 0, CAVE), ("M123", "2", 1, ASK),
                                      ("M123", "2", 4, {**FOUND, **MISSING}),
                                      ("M123", "2", 5, {**ACCEPT, **REFUSE})):
            self.assertNotIn(ACTOR, routes.get(mid, {}).get(number, {}).get(str(i), {}))
            expected.extend((mid, "#" + number + "#", i, k, v) for k, v in group.items())
        self.assertCountEqual(hits, expected)

    def test_charm(self):
        pg = self.world["M102"]["event"]["#91#"]["page"][0]
        self.assertEqual(clips(pg), list(CAVE.items()))
        spoken = [c for c in commands(pg) if c["cmd"] == "cmd_showmsg" and c.get("name")]
        self.assertEqual([c["name"] for c in spoken], ["Squeak", ACTOR, ACTOR, "Squeak", ACTOR, "Squeak"])
        self.assertIn("three ri from my Wall post", spoken[2]["text"])
        self.assertEqual([c["text"] for c in spoken[3:]], ["Smell like what?", "Crab.", "Good-good smell!"])
        self.assertTrue(any(c.get("itemid") == "A104" and c["num"] == 1 for c in commands(pg)))

    def test_outcomes(self):
        self.assertEqual(clips(self.tea[1]), list(ASK.items()))
        result = self.tea[4]["cmdblock"][0]
        self.assertEqual(result["reqs"], [{"lvar": "G048", "op": "==", "rvar": True}])
        found, missing = result["cmdblocks"]
        self.assertEqual(clips(found), list(FOUND.items()))
        self.assertEqual(clips(missing), list(MISSING.items()))
        self.assertIn({"lvar": "G048", "op": "==", "rvar": True}, self.tea[5]["reqs"])
        choice = next(c for c in commands(self.tea[5]) if c["cmd"] == "cmd_choices")
        self.assertEqual([choice["text0"], choice["text1"]], ["Accept.", "Refuse."])
        yes, no = choice["cmdblocks"]
        self.assertEqual(clips(yes), list(ACCEPT.items()))
        self.assertEqual(clips(no), list(REFUSE.items()))
        self.assertTrue(any(c.get("itemid") == "W107" for c in yes))
        self.assertFalse(any(c.get("itemid") == "W107" for c in no))
        self.assertTrue(any(c.get("lvar") == "G060" and c["op"] == "+=" and c["rvar"] == 1 for c in no))

    def test_audio_and_tracks(self):
        self.assertEqual({k for k, rec in self.index.items() if rec[0] == 62}, set(ALL))
        data = (VOICE / "voice62.pak").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "9d18c8464bf910d9a254af4d37408dfc16b199fc979deea20b099f26e1b9770a")
        mouth = json.loads(MOUTH.read_bytes())
        tracks = {k: mouth[k] for k in ALL}
        encoded = json.dumps(tracks, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                         "2c370241d1fbc0810f9ca9886a4c726503ae41097fe80ac9dd4b4ae40754a44b")
        offset = 0
        for k, track in tracks.items():
            pack, pos, size = self.index[k]
            self.assertEqual((pack, pos), (62, offset))
            cue = data[pos:pos+size]
            self.assertTrue(cue.startswith(b"OggS"))
            self.assertEqual(cue[28:35], b"\x01vorbis")
            hz = int.from_bytes(cue[40:44], "little")
            self.assertEqual(hz, 24000)
            # Last Ogg granule = PCM frames. The speech player samples a symbol every 40 ms.
            end = cue.rindex(b"OggS")
            self.assertTrue(cue[end+5] & 4)
            frames = int.from_bytes(cue[end+6:end+14], "little")
            self.assertEqual(len(track), (frames * 25 + hz - 1) // hz)
            self.assertEqual((track[0], track[-1]), ("0", "0"))
            self.assertTrue(all(abs(int(x) - int(y)) <= 1 for x, y in zip(track, track[1:])))
            offset += size
        self.assertEqual(offset, len(data))


RETURN = "G049,G051,G1846,G1847"
CASES = {
    "cave": ("G048,G049,G1846", "G051", list(CAVE)),
    "ask": ("G018", "G017", list(ASK)),
    "accept": (RETURN + ",G048", "G053", [*FOUND, *ACCEPT]),
    "refuse": (RETURN + ",G048", "G053", [*FOUND, *REFUSE]),
    "missing": (RETURN + ",G050", "G1848", list(MISSING)),
}


def engine(case, check):
    flags, goal, expected = CASES[case]
    mid, x, z, talk = ("M102", 96, 25, "talkto 94 23") if case == "cave" else ("M123", 21, 20, "talkto 21 18")
    name = "natsuko_coast_" + case
    if not check:
        import playbot
        steps = ["wait 2600", talk, "wait 6700", "shot " + name + "_talk"]
        if case in ("accept", "refuse"):
            steps.extend(["until G1848 95000", "wait 2100", talk])
        steps.extend([f"until {goal} 95000", "wait 2000", "vars " + goal])
        start = "G100,G101,G011,G012,G013,G014,G015"
        if case == "cave":
            # The old mouth scene at the same entrance still fires before G024.
            from test_egg_return import FLAGS
            start = FLAGS
        _, late = playbot.launch(name, mid, x, z, steps, lead="P100", lv="32",
                                 vars_=start + "," + flags,
                                 choice="1" if case == "refuse" else "0", hidden=True,
                                 quiet=True, fast=False, secs=225, extra=["hear", "clock 10"])
        assert not late, case
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_talk.png")).is_file()
    assert not any(k in log for k in (" threw ", "AN ERROR", "BOT STUCK", "NOT reached",
                                      "NOT set", "Exception in thread", "[RT] voice:")), case
    for tag in ("SAY", "END"):
        keys = re.findall(r"HEAR " + tag + r" (-?\d+)", log)
        assert [k for k in keys if k in ALL] == expected, (case, tag, keys)
    assert not set(re.findall(r"HEAR CUT (-?\d+)", log)) & ALL.keys()
    assert "BOT var " + goal + " = true" in log
    print(case, len(expected), "complete", goal)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for route in sys.argv[2:] or CASES:
            engine(route, sys.argv[1] == "--check")
    else:
        unittest.main()
