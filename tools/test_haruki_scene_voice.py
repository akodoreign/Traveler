"""Haruki's two-part objection and sunrise reading. Use --engine or --check, optionally council or dawn."""
import json
import re
import sys
import unittest

from pack_voices import key
from test_gallery import PROJECT, ROOT, commands

VO = PROJECT / "resource/voice_en"
HARUKI = "Isawa Haruki"
COUNCIL = {"760676967": "worried", "-1690914142": "neutral"}
DAWN = {"-1132220965": "neutral", "-2047528775": "surprised", "551438084": "worried"}
ALL = {**COUNCIL, **DAWN}
ROUTES = {
    "council": ("M519", 52, 48, "G630,G651,G650=6,G652,G653,G654,G655,G658,G660", "G662", 79, COUNCIL),
    "dawn": ("M297", 80, 17, "G630,G651,G660,G662,G664,G671,G672,G673,G683,G696", "G1924", 255, DAWN),
}


def lines(page):
    return [(key(c["name"], c["text"]), c.get("emo")) for c in commands(page)
            if c.get("cmd") == "cmd_showmsg" and c.get("name") == HARUKI]


class TestHarukiScenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]

    def test_cast_and_routes(self):
        actors = [(mid, eid, i, k, mood) for mid, area in self.world.items()
                  for eid, e in area.get("event", {}).items() for i, page in enumerate(e.get("page", []))
                  for k, mood in lines(page) if k in ALL]
        expected = []
        for mid, x, z, _, flag, objective, takes in ROUTES.values():
            event = self.world[mid]["event"]["#17#"]
            page = event["page"][1]
            self.assertEqual(event["pos"][::2], [x, z])
            self.assertEqual(page["trigger"], 6)
            self.assertEqual(lines(page), list(takes.items()))
            expected.extend((mid, "#17#", 1, k, mood) for k, mood in takes.items())
            block = page["cmdblock"][0]["cmdblocks"][0]
            self.assertTrue(any(c.get("lvar") == flag and c["rvar"] is True for c in block))
            self.assertEqual((block[-1]["lvar"], block[-1]["rvar"]), ("G1227", objective))
        self.assertCountEqual(actors, expected)

    def test_objection(self):
        page = self.world["M519"]["event"]["#17#"]["page"][1]
        block = page["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual([block[i]["name"] for i in (2, 3, 4, 8, 9, 10)],
                         ["Isawa Rujo", HARUKI, "Isawa Rujo", "Doji Hayato", HARUKI, "Doji Hayato"])
        self.assertTrue(block[3]["text"].endswith(" " + block[9]["text"]))
        self.assertNotEqual(self.index[next(iter(COUNCIL))], self.index[next(reversed(COUNCIL))])

    def test_dawn(self):
        page = self.world["M297"]["event"]["#17#"]["page"][1]
        block = page["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual([c["name"] for c in block[2:9]], [
            "Isawa Mieko", HARUKI, HARUKI, "Isawa Mieko", "Isawa Mieko", HARUKI, "Isawa Mieko"])
        self.assertEqual((block[10]["itemid"], block[10]["num"]), ("I177", 1))
        self.assertEqual((block[14]["playerid"], block[14]["op"]), ("P133", 0))
        self.assertIn("camellias", block[8]["text"])

    def test_pack(self):
        self.assertEqual({k for k, row in self.index.items() if row[0] == 58}, set(ALL))
        data = (VO / "voice58.pak").read_bytes()
        pos = 0
        for k in ALL:
            bank, offset, size = self.index[k]
            self.assertEqual((bank, offset), (58, pos))
            self.assertEqual(data[pos:pos+4], b"OggS")
            pos += size
        self.assertEqual(pos, len(data))


def engine(case, check=False):
    name = "haruki_voice_" + case
    mid, x, z, flags, flag, goal, takes = ROUTES[case]
    steps = ["wait 21900", "shot " + name + "_speech", "until " + flag + " 150000",
             "untilmap " + mid + " 95000", "wait 1500", "vars " + flag + " G1227"]
    if not check:
        import playbot
        _, late = playbot.launch(name, mid, x, z, steps, lead="P104", lv="43", vars_=flags, choice="1",
                                 party="P133" if case == "dawn" else "", hidden=True, quiet=True,
                                 fast=False, secs=280, extra=["hear"])
        assert not late, case
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_speech.png")).is_file()
    assert not any(bad in log for bad in (" threw ", "AN ERROR", "BOT STUCK", "Exception in thread",
                                          "NOT reached", "NOT set", "[RT] voice:")), case
    for kind in ("SAY", "END"):
        actual = re.findall(r"HEAR " + kind + r" (-?\d+)", log)
        assert [k for k in actual if k in ALL] == list(takes), (case, kind, actual)
    assert not set(re.findall(r"HEAR CUT (-?\d+)", log)) & ALL.keys()
    assert "BOT var " + flag + " = true" in log
    assert re.search(r"BOT var G1227 = " + str(goal) + r"\b", log)
    print(case, "PASS", len(takes), "complete", goal)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--engine", "--check"):
        for route in sys.argv[2:] or ROUTES:
            engine(route, sys.argv[1] == "--check")
    else:
        unittest.main()
