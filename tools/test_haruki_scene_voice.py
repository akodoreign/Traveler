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
    "dawn": ("M297", 82, 14, "G630,G651,G660,G662,G664,G671,G672,G673,G683,G696", "G1924", 255, DAWN),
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

            if mid=="M519":
                self.assertEqual(page["trigger"], 5)
                hearing = page["cmdblock"][0]["cmdblocks"][0]
                self.assertFalse(any(c.get("lvar")==flag for c in hearing))
                steps = self.world["M574"]["event"]["#87#"]["page"][0]
                self.assertEqual(lines(page)+lines(steps), list(takes.items()))
                first, reply = list(takes.items())
                expected.extend([(mid,"#17#",1,*first), ("M574","#87#",0,*reply)])
                block = steps["cmdblock"]
            else:
                self.assertEqual(page["trigger"], 2)
                self.assertEqual(lines(page), list(takes.items()))
                expected.extend((mid, "#17#", 1, k, mood) for k, mood in takes.items())
                block = self.world[mid]["event"]["#136#"]["page"][1]["cmdblock"][-1]["cmdblocks"][0]
            self.assertTrue(any(c.get("lvar") == flag and c["rvar"] is True for c in block))
            self.assertEqual((block[-1]["lvar"], block[-1]["rvar"]), ("G1227", objective))
        self.assertCountEqual(actors, expected)

    def test_objection(self):
        event = self.world["M519"]["event"]
        pages = (event["#17#"]["page"][1], event["#16#"]["page"][1],
                 self.world["M574"]["event"]["#87#"]["page"][0])
        speech = [c for page in pages for c in commands(page)
                  if c.get("cmd")=="cmd_showmsg" and c.get("name")]
        self.assertEqual([c["name"] for c in speech],
                         ["Isawa Rujo", HARUKI, "Isawa Rujo", "Council Clerk", "Isawa Rujo",
                          "Doji Hayato", HARUKI, "Doji Hayato"])
        self.assertTrue(speech[1]["text"].endswith(" " + speech[6]["text"]))
        self.assertNotEqual(self.index[next(iter(COUNCIL))], self.index[next(reversed(COUNCIL))])

    def test_dawn(self):
        page = self.world["M297"]["event"]["#17#"]["page"][1]
        block = page["cmdblock"][0]["cmdblocks"][0]
        speech = [c for c in commands(block) if c.get("name")]
        self.assertEqual([c["name"] for c in speech], [
            "Isawa Mieko", HARUKI, HARUKI, "Isawa Mieko", "Isawa Mieko", HARUKI, "Isawa Mieko"])
        self.assertEqual([(c["itemid"], c["num"]) for c in commands(block) if c.get("itemid")], [("I177", 1)])
        cliff=self.world["M302"]["event"]["#78#"]["page"][0]["cmdblock"]
        self.assertEqual([(c["playerid"], c["op"]) for c in cliff if c.get("playerid")], [("P133", 0)])
        self.assertIn("camellias", speech[-1]["text"])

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
    if case=="dawn":
        x,z=80,16
        steps=["until G1859 29000","untilmap M297 35000","wait 2500","goto 82 16 9800","talkto 82 14",
               "wait 21900","shot "+name+"_speech","until G1857 155000","untilmap M297 85000",
               "wait 1010","goto 86 16 9000","talkto 86 14","wait 2760","untilmap M297 115000",
               "wait 1050","goto 87 17 9100","talkto 87 19","wait 1710","untilmap M297 60000",
               "wait 950","goto 82 17 8900","face 82 14","wait 430","hold z 118",
               "until G1924 98000","untilmap M297 68000",
               "wait 1410","vars G1924 G1227"]
    if case=="council":
        from test_isawa_petition import DESCENT
        # The opening camera takes control on contact. Test the walk in test_isawa_petition.
        mid,x,z="M519",52,48
        steps=["wait 1840","until G1799 92000","untilmap M519 35000",
               "wait 850","shot "+name+"_speech","goto 46 46 9900","face 44 46","wait 350","hold z 116",
               "wait 2300","untilmap M519 85000","wait 980",*DESCENT,
               "goto 74 31.5 9300","face 76 33.5","wait 350","hold z 116",
               "until G662 120000","untilmap M574 25000","wait 1500","vars G662 G1227"]
        steps=[s.replace("@name",name) for s in steps]
    if not check:
        import playbot
        _, late = playbot.launch(name, mid, x, z, steps, lead="P104", lv="43", vars_=flags, choice="1",
                                 party="P133" if case == "dawn" else "", hidden=True, quiet=True,
                                 fast=False, secs=430, extra=["hear"])
        assert not late, case
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_speech.png")).is_file()
    assert not any(bad in log for bad in (" threw ", "AN ERROR", "BOT STUCK", "Exception in thread",
                                          "NOT reached", "NOT set", "[RT] voice:")), case
    for kind in ("SAY", "END"):
        actual = re.findall(r"HEAR " + kind + r" (-?\d+)", log)
        assert [k for k in actual if k in ALL] == list(takes), (case, kind, actual)
        if case=="dawn":
            reading=["-1167086985","-1132220965","-2047528775","-1357926143","1664378466",
                     "551438084","1395232044"]
            reading.append("309621922")
            assert [k for k in actual if k in reading]==reading,(case,kind,actual)
        if case=="council":
            petition=["1645973645","760676967","776917930","-563606097","-1266843954",
                      "-94973676","-1690914142","1288312284"]
            assert [k for k in actual if k in petition]==petition,(case,kind,actual)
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
