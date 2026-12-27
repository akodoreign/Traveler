"""Check Kanbe's two replies, and both versions of Natsuko's challenge.
Run --engine once in the playable checkout. Use --check to verify the saved logs.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "_tools/rpgcobo-tool/project"
VO = P / "resource/voice_en"
KANBE, NAT = "Yasuki Kanbe", "Hiruma Natsuko"
VERDICT, GUARDS, OFFER, CHALLENGE = "-1214216698", "-1714819835", "778784118", "744555754"
TAKES = {VERDICT: (KANBE, "neutral"), GUARDS: (KANBE, "surprised"),
         OFFER: (NAT, "determined"), CHALLENGE: (NAT, "determined")}
# Identical terms for both the playable bout and the quick throw.
CONTRACTS = [("M101", 40), ("M103", 28), ("M104", 15), ("M141", 20), ("M141", 21),
             ("M151", 14), ("M151", 15), ("M172", 11), ("M500", 26)]
SHORT = [("M101", 41), ("M103", 8), ("M103", 8), ("M103", 27), ("M124", 2), ("M175", 10)]


def messages(data):
    if isinstance(data, list):
        for row in data:
            yield from messages(row)
    if isinstance(data, dict):
        if data.get("cmd") == "cmd_showmsg":
            yield data
        for value in data.values():
            yield from messages(value)


def cue(message):
    return key(message["name"], message["text"])


class TestKanbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((P/"data/map.json").read_bytes())
        cls.index = json.loads((VO/"index.json").read_bytes())["lines"]
        cls.emotions = json.loads((ROOT/"tools/bust_emotions.json").read_bytes())

    def test_identity(self):
        self.assertEqual(self.maps["M124"]["event"]["#2#"]["mdlid"], "EP330")
        # The same field model is used on the road. Its shelter sentry is a separate man.
        other = self.maps["M140"]["event"]["#88#"]
        self.assertNotIn(KANBE, {c["name"] for c in messages(other)})
        self.assertIn("Shelter sentry", {c["name"] for c in messages(other)})
        self.assertTrue((P/"resource/bust/npc_yasuki_kanbe/neutral.png").is_file())
        self.assertIn('["Yasuki Kanbe"] = "npc_yasuki_kanbe"',
                      (P/"plugin/rokugan/RokuganBustData.sk").read_text("utf8"))
        cast = json.loads((ROOT/"tools/voice_recorder/cast.json").read_bytes())
        self.assertIn("yasuki_kanbe", cast["voices"])
        for table in [cast["map"], json.loads((ROOT/"tools/_speaker_voices.json").read_bytes())]:
            self.assertEqual([k for k, v in table.items() if v == "yasuki_kanbe"], [KANBE])

    def test_every_appearance(self):
        expected = Counter((mid, n, OFFER) for mid, n in CONTRACTS for _ in range(2))
        expected.update((mid, n, CHALLENGE) for mid, n in SHORT)
        expected.update({("M124", 2, VERDICT): 2, ("M124", 2, GUARDS): 1})
        got = Counter()
        for mid, area in self.maps.items():
            for event, row in area.get("event", {}).items():
                for c in messages(row):
                    if c.get("name") not in (NAT, KANBE):
                        continue
                    k = cue(c)
                    if c["name"] == KANBE:
                        self.assertIn(k, [VERDICT, GUARDS])
                    self.assertNotIn(k, {"26319032", "1699283656"})
                    if k in TAKES:
                        got[mid, int(event.strip("#")), k] += 1
                        self.assertEqual((c["name"], c["emo"]), TAKES[k])
                        self.assertEqual(c["emo"], self.emotions[c["name"]+"\t"+c["text"]])
        self.assertEqual(got, expected)

    def test_office(self):
        script, party = self.maps["M124"]["event"]["#2#"]["page"][0]["cmdblock"]
        self.assertIn("P100", script["code"])
        self.assertEqual(party["reqs"], [{"lvar":"W", "op":"==", "rvar":True}])
        [menu], automatic = party["cmdblocks"]
        self.assertEqual([menu["text"+str(i)] for i in range(3)], ["Talk", "Sumai", "Leave"])
        talk, refusal, leave = menu["cmdblocks"]
        self.assertEqual(leave, [])
        self.assertEqual(talk, automatic)
        self.assertEqual([cue(c) for c in refusal], [CHALLENGE, GUARDS])
        verdict, once = talk
        self.assertEqual(cue(verdict), VERDICT)
        self.assertEqual(once["reqs"], [{"lvar":"G032", "op":"==", "rvar":False}])
        seen, point, third = once["cmdblocks"][0]
        self.assertEqual((seen["lvar"], seen["rvar"]), ("G032", True))
        self.assertEqual((point["lvar"], point["op"], point["rvar"]), ("G019", "+=", 1))
        self.assertEqual(third["reqs"], [{"lvar":"G019", "op":"==", "rvar":3}])
        self.assertEqual(third["cmdblocks"][0][-1]["lvar"], "G1227")
        self.assertEqual(third["cmdblocks"][0][-1]["rvar"], 2)

    def test_both_recruitment_options(self):
        for mid, n in CONTRACTS:
            ev = self.maps[mid]["event"][f"#{n}#"]
            menu = ev["page"][0]["cmdblock"][-1]
            idx, = [i for i in range(len(menu["cmdblocks"])) if menu[f"text{i}"].startswith("Sumai match")]
            self.assertTrue(menu[f"text{idx+1}"].startswith("Quick throw"))
            full, quick = menu["cmdblocks"][idx:idx+2]
            self.assertEqual(full[0], quick[0])
            self.assertEqual(cue(quick[0]), OFFER)
            self.assertIn("fieldSumai", str(full))
            self.assertIn("::Rokugan.roll", quick[1]["code"])
            # The quarry stages physical movement differently for the two versions.
            self.assertEqual(list(messages(full[-1])), list(messages(quick[-1])))
            recruit, = [req["rvar"] for req in ev["reqs0"] if req["lvar"] == "G293"]
            for branch in (full, quick):
                win, lose = branch[-1]["cmdblocks"]
                self.assertTrue(any(c.get("lvar") == "G293" and c["rvar"] == recruit for c in win))
                self.assertFalse(any(c.get("lvar") == "G293" for c in lose))
                self.assertNotIn("cmd_money", str(win))

    def test_source(self):
        import gen_maps
        for mid, keys in [("M124", [VERDICT, CHALLENGE, GUARDS, VERDICT]),
                          ("M103", [OFFER, OFFER])]:
            generated = gen_maps.make(mid)[1].ev
            found = [cue(c) for c in messages(generated) if c.get("name") in (NAT, KANBE)]
            self.assertCountEqual([k for k in found if k in keys], keys)
            self.assertNotIn("26319032", found)
            self.assertNotIn("1699283656", found)

    def test_pack_and_mouth(self):
        self.assertEqual({k for k, entry in self.index.items() if entry[0] == 65}, set(TAKES))
        data = (VO/"voice65.pak").read_bytes()
        self.assertEqual(sha256(data).hexdigest(),
                         "499af7f3356f83b985ca953188de7e40ed8ff58672c5af03260a4e3ecce7a4da")
        script = P/"resource/native_human/expressions/trav_natsuko_speech.json"
        speech = json.loads(script.read_bytes())
        tracks = {k: speech[k] for k in (OFFER, CHALLENGE)}
        raw = json.dumps(tracks, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         "a043f6e0dbe3dda98df29821f204716856377a3d4750471a2f2ca9c9626a68a4")
        offset = 0
        for k in TAKES:
            _, start, n = self.index[k]
            self.assertEqual(start, offset)
            b = data[start:start+n]
            self.assertEqual(b[28:35], b"\x01vorbis")
            self.assertEqual(int.from_bytes(b[40:44], "little"), 24000)
            if k in tracks:
                end = b.rindex(b"OggS")
                samples = int.from_bytes(b[end+6:end+14], "little")
                self.assertEqual(len(tracks[k]), (samples+959)//960)
                self.assertEqual(tracks[k][0]+tracks[k][-1], "00")
            offset += n
        self.assertEqual(offset, len(data))


CASES = {
    "talk": ("M124", 21, 15, 21, 17, "0", [VERDICT]),
    "refuse": ("M124", 21, 15, 21, 17, "1", [CHALLENGE, GUARDS]),
    "other": ("M124", 21, 15, 21, 17, "0", [VERDICT]),
    "match": ("M101", 52, 19, 52, 16, "1", [OFFER]),
    "quick": ("M101", 52, 19, 52, 16, "2", [OFFER]),
}


def engine(case, check):
    name = "kanbe_voice_" + case
    mid, x, z, ex, ez, answer, expected = CASES[case]
    if not check:
        import playbot
        after = ["until G293 75000"] if case == "match" else []
        steps = ["wait 2350", f"talkto {ex} {ez}", *after, "wait 22000", "shot " + name + "_scene", "vars G032 G019 G293"]
        _, late = playbot.launch(name, mid, x, z, steps, lead="P101" if case == "other" else "P100",
                                 lv="30", choice=answer, vars_="G100,G101,G010,G011,G012,G019=2",
                                 hidden=True, quiet=True, fast=False, secs=150,
                                 extra=["hear", "clock 14", "mini win"])
        assert not late, case
    out = ROOT/"_art/preview/bot"/name
    log = (out/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out/(name+"_scene.png")).is_file()
    assert not any(s in log for s in ("AN ERROR", " threw ", "NOT set", "Exception in thread",
                                      "[RT] voice:", "missing scene actor"))
    for tag in ("SAY", "END"):
        keys = re.findall(r"HEAR " + tag + r" (-?\d+)", log)
        assert [k for k in keys if k in TAKES] == expected, (case, tag, keys)
    assert not set(re.findall(r"HEAR CUT (-?\d+)", log)) & TAKES.keys()
    if case in ("talk", "other"):
        assert "BOT var G032 = true" in log and "BOT var G019 = 3" in log
    if case == "refuse":
        assert "BOT var G019 = 2" in log
    if case == "match":
        assert "BOT var G293 = 1" in log
    print(case, "complete")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
