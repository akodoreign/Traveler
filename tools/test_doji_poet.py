"""Exercise both names of EP549 with real answers to her painting question."""
import json
from pathlib import Path
import re
import sys
import unittest
import zlib

from test_gallery import INTERACT, PROJECT, ROOT, commands

ART = "npc_doji_poet"
HIRE = [-2003515418, -1472710185, 1287657990, 1054438651, -183231927, -854349728]
GARDEN = [2015059590, 1195930513, 1880922482]
RENSEI = -213548804


class Poet(unittest.TestCase):
    def test_challenge(self):
        voice = PROJECT / "resource/voice_en"
        lines = json.loads((voice / "index.json").read_bytes())["lines"]
        bank, offset, size = lines[str(RENSEI)]
        self.assertEqual(bank, 47)
        clip = (voice / f"voice{bank:02d}.pak").read_bytes()[offset:offset + size]
        self.assertEqual(len(clip), size)
        self.assertEqual(clip[:4], b"OggS")
        # Rensei's expressions use one aperture every 40 ms of the new take.
        pos = clip.rindex(b"OggS")
        frames = int.from_bytes(clip[pos+6:pos+14], "little")
        cues = PROJECT / "resource/native_human/expressions/trav_rensei_speech.json"
        mouth = json.loads(cues.read_bytes())[str(RENSEI)]
        self.assertEqual(len(mouth), (frames + 959) // 960)
        self.assertEqual((mouth[0], mouth[-1]), ("0", "0"))
        self.assertEqual(set(mouth), set("0123"))

    def test_one_actor(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        seen = {}
        for mid, area in maps.items():
            for eid, event in area.get("event", {}).items():
                for c in commands(event):
                    if c["cmd"] == "cmd_showmsg" and c.get("name") in ("Doji Poet", "Doji poet"):
                        self.assertEqual(event["mdlid"], "EP549")
                        seen.setdefault((mid, eid, c["name"]), set()).add(c["text"])
        self.assertEqual({k: len(v) for k, v in seen.items()},
                         {("M228", "#26#", "Doji Poet"): 6, ("M499", "#21#", "Doji poet"): 3})
        faces = PROJECT / "resource/bust" / ART
        self.assertTrue((faces / "neutral.png").is_file())
        self.assertAlmostEqual(json.loads((faces / "faces.json").read_bytes())["base"][2], .444)
        for path in ["memory_dark", "memory_faces"]:
            self.assertTrue((PROJECT / "resource/efx" / path / (ART+".webp")).is_file())

    def test_one_voice(self):
        resources = PROJECT / "resource/voice_en"
        lines = json.loads((resources / "index.json").read_bytes())["lines"]
        payload = (resources / "voice46.pak").read_bytes()
        offsets = {int(k): row for k, row in lines.items() if row[0] == 46}
        self.assertEqual(set(offsets), set(HIRE + GARDEN))
        pos = 0
        for k in HIRE + GARDEN:
            _, offset, length = offsets[k]
            self.assertEqual(pos, offset)
            self.assertEqual(payload[pos:pos+4], b"OggS")
            pos += length
        self.assertEqual(pos, len(payload))
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cast = json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())["map"]
        speakers = json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())
        emotes = json.loads((ROOT / "tools/bust_emotions.json").read_bytes())
        for mid, event, name, expected in [("M228", "#26#", "Doji Poet", HIRE),
                                           ("M499", "#21#", "Doji poet", GARDEN)]:
            self.assertEqual(cast[name], "doji_poet")
            self.assertEqual(speakers[name], "doji_poet")
            keys = []
            for c in commands(maps[mid]["event"][event]):
                if c.get("name") != name or c["cmd"] != "cmd_showmsg":
                    continue
                self.assertEqual(c["emo"], emotes[name + "\t" + c["text"]])
                data = (name + "|" + c["text"]).encode("utf8")
                key = zlib.crc32(len(data).to_bytes(2, "big") + data)
                keys.append(key if key < 2**31 else key - 2**32)
            self.assertEqual(set(keys), set(expected))
            if mid == "M228":
                self.assertEqual(keys.count(HIRE[1]), 2)


def engine(case, verify=False):
    name = "poet_" + case
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    tea = case not in ("hare", "petals")
    if tea:
        mid, x, z, lead, flags = "M228", 107, 19, "P101", "G417"
        if case != "repute":
            flags += ",G416=1"
        route = ["wait 3200", check, "talkto 107 21"]
        answer = "0" if case in ("fee","hire") else "1"
        wanted = {"hire":[1], "fee":[2], "repute":[3], "wit":[4,1], "stiff":[5]}[case]
        expected = [HIRE[0]] + [HIRE[i] for i in wanted]
        if case in ("wit", "stiff"):
            expected.insert(1, RENSEI)
    else:
        mid, x, z, lead = "M511", 70, 60, "P103"
        flags = "G489,G1875,G1876,G1878,G293=18,G294=2"
        route = ["wait 2500", check, "warp M499 30 24", "wait 2200", check,
                 "face 30 26", *INTERACT]
        answer = "0" if case == "hare" else "1"
        expected = [GARDEN[0], GARDEN[int(answer)+1]]
    route.extend(["wait 2450", check, "shot " + name + "_scene"])
    if not tea:
        route.append("until G1881 27000")
    route.extend(["wait 28900" if tea else "wait 540", check, "pos"])
    if not verify:
        import playbot
        _, late = playbot.launch(name, mid, x, z, route, lead=lead, choice=answer,
                                 vars_=flags, hidden=True, fast=False, quiet=True, secs=90,
                                 extra=["hear", "poetcase " + case])
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log
    assert not any(s in log for s in (" threw ", "AN ERROR", "NOT reached", "BOT STUCK", "Exception in thread"))
    assert "[POET] visible " + ART in log
    assert "[POET] " + mid + " " + ART + " none" in log
    for kind in ("SAY", "END"):
        played = [int(x) for x in re.findall(r"HEAR " + kind + r" (-?\d+)", log)]
        assert [x for x in played if x in HIRE + GARDEN + [RENSEI]] == expected, (kind, played, expected)
    assert not any("HEAR CUT " + str(k) in log for k in expected)
    if RENSEI in expected:
        elapsed = re.search(rf"HEAR END {RENSEI} \d+ (\d+)", log)
        assert elapsed and 5700 <= int(elapsed[1]) < 6500, "Expected the full 5.87 s challenge"
    if not tea:
        assert "[POET] M499 " + ART + " " + ART + " 18 2 1" in log
        assert "BOT flag G1881 set" in log
    else:
        state = "18 2 1" if case in ("wit", "hire") else "0 0 1"
        assert ("[POET] M228 " + ART + " none " + state) in log
    assert (out / (name + "_scene.png")).is_file()
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or ["hare", "petals", "hire", "fee", "repute", "wit", "stiff"]:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
