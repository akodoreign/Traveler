"""Play both of Mami's answers and the courtyard joke. Use --check on saved logs."""
import json
from pathlib import Path
import re
import sys
import unittest
import zlib

from test_gallery import INTERACT, PROJECT, ROOT, commands
from court_gallery import exchange

TITLE, ACTOR = "Kaiu Mami", "kaiu_mami"
BUST = "npc_" + ACTOR
WALL = [-42862878, 324890674, 893960973]
CRANE = 39376439
KEYS = WALL + [CRANE]
VOICE = PROJECT / "resource/voice_en"
TEMPLATE = "@npc/" + ACTOR


def key(name, text):
    raw = (name + "|" + text).encode()
    num = zlib.crc32(len(raw).to_bytes(2, "big") + raw)
    return num if num < 2**31 else num - 2**32


class KaiuMami(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.routes = json.loads((VOICE / "events.json").read_bytes())
        cls.index = json.loads((VOICE / "index.json").read_bytes())["lines"]
        cls.acting = json.loads((ROOT / "tools/bust_emotions.json").read_bytes())

    def test_gallery(self):
        event = self.maps["M499"]["event"]["#24#"]
        self.assertEqual(event["mdlid"], "EP571")
        self.assertNotIn("24", self.routes.get("M499", {}))
        block = event["page"][0]["cmdblock"]
        self.assertEqual(block[0]["reqs"][0]["lvar"], "G1877")
        question, choice = block[1:3]
        answer, other = (reply[0] for reply in choice["cmdblocks"])
        self.assertEqual(exchange(TITLE, question["text"], choice["text0"], answer["text"],
                                  choice["text1"], other["text"], emotions=("neutral", "happy", "surprised")),
                         block[1:3])
        self.assertEqual(block[-1]["lvar"], "G1884")
        for line, expected in zip([question, answer, other], WALL, strict=True):
            self.assertEqual(key(line["name"], line["text"]), expected)
            self.assertEqual(line["emo"], self.acting[TITLE + "\t" + line["text"]])

    def test_scoped_villager(self):
        matches = [(mid, eid, page, title) for mid, events in self.routes.items()
                   for eid, pages in events.items() for page, names in pages.items()
                   for title, actor in names.items() if actor == ACTOR]
        self.assertEqual(matches, [("M560", "9", "0", TITLE)])
        yard = self.maps["M560"]["event"]
        self.assertEqual(yard["#8#"]["mdlid"], "EP570")
        self.assertEqual(yard["#8#"]["msg"], "I paint the Wall. With birds in it.")
        mami = yard["#9#"]
        self.assertEqual((mami["mdlid"], mami["role"], mami["moveaction"]), ("EP571", "villager", "stop"))
        msg = mami["msg"]
        self.assertEqual(key(TEMPLATE, msg), CRANE)
        self.assertNotIn(str(key(TITLE, msg)), self.index)
        self.assertNotIn(str(key("", msg)), self.index)
        self.assertEqual(self.acting[TITLE + "\t" + msg], "happy")
        hook = (PROJECT / "plugin/rokugan/RokuganVoice.sk").read_text("utf-8")
        row = ACTOR + ' = { model = "EP571", name = "Kaiu Mami", emo = "happy",\n\t\ttext = ' + json.dumps(msg)
        self.assertEqual(hook.count(row), 1)

    def test_one_person(self):
        found = []
        for mid, area in self.maps.items():
            for eid, event in area.get("event", {}).items():
                if event.get("mdlid") == "EP571":
                    found.append((mid, eid))
                for line in commands(event):
                    if line.get("cmd") == "cmd_showmsg" and line.get("name") == TITLE:
                        self.assertEqual((mid, eid), ("M499", "#24#"))
        self.assertEqual(sorted(found), [("M499", "#24#"), ("M511", "#116#"), ("M560", "#9#")])
        dinner=self.maps["M511"]["event"]["#116#"]["page"]
        self.assertEqual([(r["trigger"],r["cmdblock"]) for r in dinner],[(0,[])])
        cast = json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())
        self.assertIn(ACTOR, cast["voices"])
        for table in [cast["map"], json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())]:
            self.assertEqual([n for n, a in table.items() if a == ACTOR], [TITLE])
        folder = PROJECT / "resource/bust" / BUST
        self.assertTrue((folder / "neutral.png").is_file())
        self.assertEqual(len(json.loads((folder / "faces.json").read_bytes())["base"]), 3)
        data = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf-8")
        self.assertIn('["Kaiu Mami"] = "npc_kaiu_mami",', data)
        for suite in ["memory_dark", "memory_faces"]:
            self.assertTrue((PROJECT / "resource/efx" / suite / (BUST + ".webp")).is_file())

    def test_voice_pack(self):
        bank = (VOICE / "voice48.pak").read_bytes()
        self.assertEqual({int(k) for k, v in self.index.items() if v[0] == 48}, set(KEYS))
        pos = 0
        for k in KEYS:
            pack, offset, size = self.index[str(k)]
            self.assertEqual((pack, offset), (48, pos))
            self.assertEqual(bank[pos:pos+4], b"OggS")
            pos += size
        self.assertEqual(pos, len(bank))


def engine(case, verify=False):
    name = "mami_" + case
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    answer = "1" if case == "battle" else "0"
    flags = "G489"
    if case in ("battle", "nest"):
        mid, x, z = "M511", 70, 60
        flags += ",G1875,G1876"
        if case == "battle":
            flags += ",G1877"
        steps = ["wait 2500", "warp M499 14 21", "wait 2200", "face 13 19", *INTERACT,
                 "until G1877 15000", "wait 2780", check, "shot " + name + "_speaker",
                 "until G1884 30000", "wait 650", check, "pos"]
        expected = [WALL[0], WALL[int(answer)+1]]
    elif case in ("crane", "neighbor"):
        mid = "M560"
        x, z = (60, 21) if case == "crane" else (54, 24)
        steps = ["wait 3000", f"talkto {x} {z+2}", "wait 2300", check, "shot " + name + "_speaker",
                 "wait 9260", check, "pos"]
        expected = [CRANE] if case == "crane" else []
    else:
        raise ValueError(case)
    if not verify:
        import playbot
        _, timed_out = playbot.launch(name, mid, x, z, steps, lead="P103", choice=answer,
                                      vars_=flags, hidden=True, fast=False, quiet=True,
                                      secs=88, extra=["hear"])
        assert not timed_out
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_speaker.png")).exists()
    assert not any(bad in log for bad in (" threw ", "NOT reached", "AN ERROR", "BOT STUCK",
                                           "Exception in thread", "NOT set", "[RT] voice:"))
    for kind in ("SAY", "END"):
        heard = [int(k) for k in re.findall(r"HEAR " + kind + r" (-?\d+)", log)]
        assert [k for k in heard if k in KEYS] == expected, (kind, heard, expected)
    assert not any("HEAR CUT " + str(k) in log for k in expected)
    if case == "neighbor":
        assert "I paint the Wall." in log and "[MAMI] visible " + BUST not in log
    else:
        assert "[MAMI] visible " + BUST in log
    if mid == "M511":
        assert "BOT flag G1884 set" in log and "[MAMI] M499 1 1" in log
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or ["nest", "battle", "crane", "neighbor"]:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
