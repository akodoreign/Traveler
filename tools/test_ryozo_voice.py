"""Follow Seppun Ryozo from the altar to both possible endings.

The oni takes his name, never his English voice. Use --engine and --check
on a full bench. The first three trials share the voice71 scout captures.
"""
from collections import Counter
from hashlib import sha256
import re
import sys
import unittest

import test_egg_scout_voice as scout
from pack_voices import key
from test_nezumi_guards import ROOT, PROJECT, VO, load, messages


NAME = "Seppun Ryozo"
ROLE = "seppun_ryozo"
INTRO = ["1208073975", "-1497111817", "60378300", "611829599", "1371204559",
         "1617903713", "-1703666611", "850986996"]
AUNT, YOUNG, HUNGRY = "592745241", "1269410780", "1104713173"
RESCUED = ["-809392931", "340657411", "-1722091769"]
HOME = "142424738"
FIGHT = ["1939752691", "-335433213"]
ALL = INTRO + [AUNT, YOUNG, HUNGRY] + RESCUED + [HOME] + FIGHT
ONI = {"485653502", "552619694", "-890716128"}
REACTIONS = {scout.AUNT: AUNT, scout.CHILDREN: YOUNG, scout.FOOD: HUNGRY}
CASES = ("unknown", "aunt", "last", "tea", "gone", "tunnel")


def actor_keys(event):
    return [key(NAME, m["text"]) for m in messages(event) if m["name"] == NAME]


class TestGuardVoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")
        cls.index = load(VO / "index.json")["lines"]

    def test_actor(self):
        pics = load(PROJECT / "resource/enemy_pic.json")
        for mdl in ("EP348", "EP748"):
            self.assertEqual(pics[mdl]["name"]["en"], NAME)
        self.assertEqual(load(PROJECT / "data/enemy.json")["E122"]["mdlid"], "EP748")
        self.assertEqual(self.maps["M133"]["event"]["#4#"]["mdlid"], "EP348")
        self.assertEqual(self.maps["M123"]["event"]["#81#"]["mdlid"], "EP348")
        self.assertTrue((PROJECT / "resource/bust/ryozo/neutral.png").is_file())
        aliases = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf8")
        self.assertIn('["Seppun Ryozo"] = "ryozo"', aliases)
        cast = load(ROOT / "tools/voice_recorder/cast.json")
        self.assertIn(ROLE, cast["voices"])
        for table in (cast["map"], load(ROOT / "tools/_speaker_voices.json")):
            self.assertEqual([speaker for speaker, value in table.items() if value == ROLE], [NAME])
            self.assertNotEqual(table.get('"Ryozo"'), ROLE)
            self.assertNotEqual(table.get("???"), ROLE)

    def test_lines_and_both_outcomes(self):
        moods = load(ROOT / "tools/bust_emotions.json")
        seen = Counter()
        for mid, area in self.maps.items():
            for eid, event in area.get("event", {}).items():
                for c in messages(event):
                    if c["name"] != NAME:
                        continue
                    k = key(NAME, c["text"])
                    seen[k] += 1
                    expected = ("M123", "#3#") if k == HOME else ("M133", "#9#" if k in FIGHT else "#4#")
                    self.assertEqual((mid, eid), expected)
                    self.assertEqual(c["emo"], moods[NAME + "\t" + c["text"]])
        self.assertEqual(seen, Counter(ALL + [AUNT]*2 + [YOUNG, HUNGRY]*5))
        altar = self.maps["M133"]["event"]["#4#"]["page"][0]["cmdblock"]
        for known, picks in scout.CASES.values():
            ours, rescued = scout.expected(known, picks)
            observed = list(scout.play(altar, {"G017": known}, iter(picks), NAME))
            self.assertEqual(observed, INTRO + [REACTIONS[k] for k in ours if k in REACTIONS]
                             + (RESCUED if rescued else []))
        tea = self.maps["M123"]["event"]["#3#"]["page"][1]["cmdblock"][1]
        self.assertEqual(tea["reqs"][0]["lvar"], "G048")
        self.assertEqual(actor_keys(tea["cmdblocks"][0]), [HOME])
        self.assertEqual(actor_keys(tea["cmdblocks"][1]), [])
        battle = self.maps["M133"]["event"]["#9#"]["page"][1]["cmdblock"]
        for c, k in zip((battle[0], battle[5]), FIGHT):
            self.assertEqual(c["reqs"][0]["lvar"], "G048")
            self.assertEqual(actor_keys(c["cmdblocks"][0]), [])
            self.assertEqual(actor_keys(c["cmdblocks"][1]), [k])

    def test_rebuild(self):
        import egg_altar
        import gen_maps
        for mid in ("M133", "M123"):
            events = gen_maps.make(mid)[1].ev
            # The tea house staging moves the original speech after objective_pass.
            # Compare all pre-stage actor cues with their final locations.
            if mid == "M133":
                egg_altar.altar(events)
            self.assertEqual(Counter(actor_keys(events)), Counter(actor_keys(self.maps[mid]["event"])))

    def test_audio(self):
        payload = (VO / "voice72.pak").read_bytes()
        self.assertEqual(sha256(payload).hexdigest(), "d8b15bd6a3020adc4431943c089ad62ddd001f86a76be7338fe6a4076e42e8ec")
        self.assertEqual({k for k, v in self.index.items() if v[0] == 72}, set(ALL))
        self.assertTrue(ONI.isdisjoint(ALL))
        offset = 0
        for k in ALL:
            ver, pos, n = self.index[k]
            self.assertEqual((ver, pos), (72, offset))
            clip = payload[pos:pos+n]
            self.assertEqual(clip[:4], b"OggS")
            self.assertEqual(clip[28:35], b"\x01vorbis")
            self.assertEqual((clip[39], int.from_bytes(clip[40:44], "little")), (1, 24000))
            offset += n
        self.assertEqual(offset, len(payload))


def engine(case, check):
    if case in scout.CASES:
        scout.engine(case, check)
        known, picks = scout.CASES[case]
        ours, rescued = scout.expected(known, picks)
        wanted = INTRO + [REACTIONS[k] for k in ours if k in REACTIONS] + (RESCUED if rescued else [])
        name = "egg_scout_" + case
    else:
        name = "egg_guard_" + case
        flags = "G100,G101,G011,G012,G013,G014,G015,G021,G022,G024,G040,G041,G042,G043,G044,G045,G047,G1840,G1841"
        extra = ["tank", "hear"]
        if case == "tunnel":
            wanted = FIGHT
            scene, x, z, end = "M133", 66, 32, "G1843"
            flags += ",G055=3,G1227=334"
            extra.append("eggchoose")
            start = ["wait 1650", "talkto 66 34", "wait 1700"]
        else:
            wanted = [HOME] if case == "tea" else []
            scene, x, z, end = "M123", 19, 11, "G1847"
            flags += ",G049,G051,G1842,G1843,G1227=337" + (",G017,G018,G048" if case == "tea" else ",G050")
            start = ["wait 5300"]
        if not check:
            import playbot
            steps = start + ["shot " + name + "_scene", "until " + end + " 220000", "wait 970", "vars " + end]
            _, late = playbot.launch(name, scene, x, z, steps, vars_=flags, lead="P100", lv="32",
                                     fast=False, quiet=True, hidden=True, secs=260, extra=extra)
            assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    # Spoken dialogue can include "threw". Keep scanning all diagnostic lines.
    assert not any(" threw " in line for line in log.splitlines()
                   if not line.lstrip().startswith(("[RT] MSG ", "[RT] HEAR SAY ")))
    assert not any(s in log for s in ("AN ERROR", "NOT reached", "NOT set", "[RT] voice:"))
    if case not in scout.CASES:
        assert "BOT var " + end + " = true" in log
    for tag in ("SAY", "END", "CUT"):
        seen = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ALL]
        assert seen == ([] if tag == "CUT" else wanted), (case, tag, seen)
    print(case, "ok", wanted)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
