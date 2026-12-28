"""Check the altar encounter. Run --engine to play, --check to revisit the logs."""
from collections import Counter
from hashlib import sha256
import itertools
import math
import re
import sys
import unittest

from pack_voices import key
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

SCOUT = "Hiruma Natsuko"
QUESTIONS = ["-1497127141", "1592637912", "778810983"]
AUNT, CHILDREN, FOOD = "-277264014", "129392937", "-440059987"
PROMISE = ["908347443", "589788370", "-1426485539"]
ALL = QUESTIONS + [AUNT, CHILDREN, FOOD] + PROMISE
OLDER = ["-190109119", "-2078886882", "-1202108574"]
MOODS = dict(zip(ALL, ("determined", "neutral", "worried", "neutral", "angry",
                       "angry", "determined", "determined", "neutral")))
CASES = {
    "unknown": (False, [0, 1, 0]),
    "aunt": (True, [0, 1]),
    "children": (True, [1, 0]),
    "last": (True, [2, 0, 1]),
    "repeat": (True, [0, 0, 0]),
}


def expected(known, picks):
    options = [AUNT, CHILDREN, FOOD] if known else [CHILDREN, FOOD]
    chosen = []
    for pick in picks:
        chosen.append(options[pick])
        if AUNT in chosen and CHILDREN in chosen:
            return QUESTIONS + chosen + PROMISE, True
    return QUESTIONS + chosen, False


def play(steps, state, picks, speaker=SCOUT):
    for c in steps:
        op = c["cmd"]
        if op == "cmd_compute":
            field = c["lvar"]
            assert c["op"] in ("=", "+=")
            state[field] = (state.get(field, 0) if c["op"] == "+=" else 0) + c["rvar"]
        elif op == "cmd_if":
            assert all(r["op"] == "==" for r in c["reqs"])
            index = int(not all(state.get(r["lvar"], False) == r["rvar"] for r in c["reqs"]))
            if index < len(c["cmdblocks"]):
                yield from play(c["cmdblocks"][index], state, picks, speaker)
        elif op == "cmd_choices":
            assert len(c["cmdblocks"]) == (3 if state["G017"] else 2)
            yield from play(c["cmdblocks"][next(picks)], state, picks, speaker)
        elif op == "cmd_script":
            if c["code"] == "G048 = G046 && G047;":
                state["G048"] = bool(state.get("G046") and state.get("G047"))
            else:
                assert c["code"].startswith("::Rokugan.")
        elif op == "cmd_showmsg" and c["name"] == speaker:
            yield key(speaker, c["text"])
        else:
            assert op in ("cmd_wait", "cmd_showmsg")


def spoken(ev):
    return [s["text"] for s in messages(ev) if s["name"] == SCOUT]


class EggScout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = load(PROJECT / "data/map.json")["M133"]["event"]["#4#"]["page"][0]["cmdblock"]

    def test_all_attempts(self):
        for known in (False, True):
            for picks in itertools.product(range(3 if known else 2), repeat=3):
                with self.subTest(known=known, picks=picks):
                    state = {"G017": known}
                    trace, rescued = expected(known, picks)
                    self.assertEqual(list(play(self.scene, state, iter(picks))), trace)
                    self.assertEqual(state["G048"], rescued)
                    self.assertEqual(state["G055"], sum(trace.count(x) for x in (AUNT, CHILDREN, FOOD)))
                    self.assertTrue(state["G1840"])
                    if not known:
                        self.assertNotIn(AUNT, trace)
                        self.assertFalse(rescued)

    def test_rebuild_and_acting(self):
        import egg_altar
        import gen_maps
        fresh = gen_maps.make("M133")[1].ev
        egg_altar.altar(fresh)
        self.assertEqual(spoken(fresh["#4#"]), spoken(self.scene))
        moods = load(ROOT / "tools/bust_emotions.json")
        seen = Counter()
        for s in messages(self.scene):
            if s["name"] == SCOUT:
                k = key(SCOUT, s["text"])
                seen[k] += 1
                self.assertEqual(s["emo"], MOODS[k])
                self.assertEqual(moods[SCOUT + "\t" + s["text"]], MOODS[k])
        self.assertEqual(seen, Counter(QUESTIONS + [AUNT]*3 + [CHILDREN, FOOD]*6 + PROMISE))

    def test_voice_and_timing(self):
        index = load(VO / "index.json")["lines"]
        tracks = load(PROJECT / "resource/native_human/expressions/trav_natsuko_speech.json")
        data = (VO / "voice71.pak").read_bytes()
        self.assertEqual(sha256(data).hexdigest(), "52bacc530d823f7c5114070b85a863d2f52f6826b983c800093eaa7c0eb05dac")
        self.assertEqual({k for k, v in index.items() if v[0] == 71}, set(ALL) - {FOOD})
        for k in OLDER + [FOOD]:
            self.assertNotEqual(index[k][0], 71)
            self.assertIn(k, tracks)
        self.assertEqual(index[FOOD], [5, 21911766, 24217])
        self.assertEqual(sha256(tracks[FOOD].encode()).hexdigest(), "f4f79452a3e2031ee1bd0daa3daca8678fc8139e36119e6bf5464e5760feb581")
        pos = 0
        for k in ALL:
            if k == FOOD:
                continue
            version, at, length = index[k]
            self.assertEqual((version, at), (71, pos))
            clip = data[at:at+length]
            self.assertEqual(clip[28:35], b"\x01vorbis")
            self.assertEqual((clip[39], int.from_bytes(clip[40:44], "little")), (1, 24000))
            last = clip.rindex(b"OggS")
            samples = int.from_bytes(clip[last+6:last+14], "little")
            track = tracks[k]
            self.assertEqual(len(track), math.ceil(samples * 25 / 24000))
            self.assertEqual(track[0] + track[-1], "00")
            self.assertTrue(set(track) <= set("0123"))
            self.assertTrue(all(abs(int(a) - int(b)) <= 1 for a, b in zip(track, track[1:])))
            pos += length
        self.assertEqual(len(data), pos)


def engine(case, check):
    name = "egg_scout_" + case
    known, picks = CASES[case]
    expected_keys, rescued = expected(known, picks)
    shot = name + "_scene"
    if not check:
        import playbot
        steps = ["wait 1650", "goto 58 28 8500", "talkto 58 30", "wait 27400",
                 "shot " + shot, "until G1840 195000", "wait 900", "vars G017 G048 G055 G1840"]
        flags = "G100,G101,G011,G012,G014,G015,G021,G022,G024,G040,G041,G042,G044,G1227=7"
        if known:
            flags += ",G017,G018,G043,G1756"
        _, late = playbot.launch(name, "M133", 58, 18, steps, lead="P100", lv="32", quiet=True,
                                 vars_=flags, choice=",".join(map(str, picks)), fast=False, hidden=True,
                                 secs=270, extra=["tank", "hear"])
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    # Spoken dialogue can include "threw". Keep scanning all diagnostic lines.
    assert not any(" threw " in line for line in log.splitlines()
                   if not line.lstrip().startswith(("[RT] MSG ", "[RT] HEAR SAY ")))
    assert not any(s in log for s in ("AN ERROR", "NOT reached", "NOT set", "[RT] voice:"))
    assert "BOT var G1840 = true" in log
    assert ("BOT var G048 = true" in log) == rescued
    assert "BOT var G055 = " + str(len(picks)) in log
    for tag in ("SAY", "END", "CUT"):
        played = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ALL or k in OLDER]
        assert played == ([] if tag == "CUT" else expected_keys), (case, tag, played)
    print(case, "ok", expected_keys)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
