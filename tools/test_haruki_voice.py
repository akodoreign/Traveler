"""Haruki at the memorial and Reflective Pool. Use --engine or --check for normal-speed playback."""
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
from test_gallery import PROJECT, ROOT, commands

VO = PROJECT / "resource/voice_en"
NAME = "Isawa Haruki"
ROSTER = {"2068253487": "neutral"}
POOL = {
    "-212735757": "worried",
    "1419964431": "sad",
    "517346482": "worried",
    "1793194675": "worried",
    "-942886335": "worried",
    "1466498757": "determined",
}
TAKES = {**ROSTER, **POOL}


def lines(page):
    return {key(c["name"], c["text"]): c.get("emo") for c in commands(page)
            if c.get("cmd") == "cmd_showmsg" and c.get("name") == NAME}


class TestHaruki(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = json.loads((PROJECT / "data/map.json").read_bytes())
        cls.index = json.loads((VO / "index.json").read_bytes())["lines"]

    def test_all_occurrences(self):
        found = {(mid, eid, i): hits for mid, area in self.world.items()
                 for eid, e in area.get("event", {}).items() for i, p in enumerate(e.get("page", []))
                 if (hits := lines(p)) and TAKES.keys() & hits.keys()}
        self.assertEqual(found, {("M285", "#199#", 1): ROSTER,
                                 ("M288", "#7#", 1): POOL})
        for table in (json.loads((ROOT / "tools/_speaker_voices.json").read_bytes()),
                      json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())["map"]):
            self.assertEqual(table[NAME], "haruki")

    def test_evidence_once(self):
        # The Isawa road lands at #27. Only the records shelf may award E09.
        events = self.world["M285"]["event"]
        self.assertEqual(events["#27#"]["page"][0]["memo"], "landing")
        event = events["#199#"]
        self.assertEqual(event["pos"][:3], [38, 4, 29])
        _, taking, after = event["page"]
        self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in taking["reqs"]],
                         [("G1730", "==", True), ("G1732", "==", False), ("G1720", "==", False)])
        block = taking["cmdblock"]
        self.assertEqual(lines(block[1]), ROSTER)
        self.assertEqual((block[2]["name"], block[3]["lvar"], block[3]["rvar"]),
                         ("Kitsuki Gendo", "G1720", True))
        self.assertIn('trialFound( "E09")', block[4]["code"])
        self.assertIn({"lvar": "G1720", "op": "==", "rvar": True}, after["reqs"])
        self.assertFalse(lines(after))

    def test_confession(self):
        event = self.world["M288"]["event"]["#7#"]
        self.assertEqual(event["pos"][:3], [76, 4, 23])
        _, pool, after = event["page"]
        self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in pool["reqs"]],
                         [("G662", "==", True), ("G664", "==", False)])
        block = pool["cmdblock"]
        self.assertTrue(block[4]["zoom"])
        self.assertEqual(list(lines(block)), list(POOL))
        self.assertEqual(block[5]["name"], "Doji Hayato")
        self.assertEqual((block[14]["lvar"], block[14]["rvar"]), ("G664", True))
        self.assertEqual((block[16]["text0"], block[16]["text1"]), ("Rest and save.", "Not yet."))
        self.assertEqual((block[19]["lvar"], block[19]["rvar"]), ("G1227", 80))
        self.assertFalse(lines(after))

    def test_offsets(self):
        self.assertEqual({k for k, v in self.index.items() if v[0] == 56}, TAKES.keys())
        data = (VO / "voice56.pak").read_bytes()
        pos = 0
        for k in TAKES:
            _, offset, size = self.index[k]
            self.assertEqual(pos, offset)
            self.assertEqual(data[pos:pos+4], b"OggS")
            pos += size
        self.assertEqual(pos, len(data))


def engine(case, check=False):
    name = "haruki_" + case
    mid, x, z, flags, goal, timeout, expected = {
        "roster": ("M285", 38, 29, "G614,G645,G616,G1730", "G1720", 50000, ROSTER),
        "pool": ("M288", 76, 23, "G651,G630,G622,G662,G1227=78,G650=2,G652,G655", "G664", 125000, POOL),
    }[case]
    probe = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    steps = ["wait 3000", probe, f"talkto {x} {z}", "wait " + ("5500" if case == "roster" else "19000"),
             "shot " + name + "_speech", f"until {goal} {timeout}", "wait " + ("7500" if case == "roster" else "19500"), probe]
    if not check:
        import playbot
        # Approach the roster from the east, clear of the storeroom chest.
        start = (x+2, z) if case == "roster" else (x, z+2)
        _, late = playbot.launch(name, mid, *start, steps, lead="P104", lv="30", vars_=flags, choice="1",
                                 hidden=True, quiet=True, fast=False, secs=195, extra=["hear", "clock 11"])
        assert not late, case
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_speech.png")).is_file()
    assert not any(bad in log for bad in (" threw ", "AN ERROR", "BOT STUCK", "Exception in thread",
                                          "NOT reached", "NOT set", "[RT] voice:")), case
    for kind in ("SAY", "END"):
        keys = re.findall(r"HEAR " + kind + r" (-?\d+)", log)
        assert [k for k in keys if k in TAKES] == list(expected), (case, keys)
    assert not set(re.findall(r"HEAR CUT (-?\d+)", log)) & TAKES.keys()
    states = re.findall(r"\[HARUKI\] " + mid + r" (\d+) (\d+) (\d+)", log)
    assert len(states) >= 2, states
    if case == "roster":
        assert (states[0][0], states[-1][0]) == ("0", "1"), states
    else:
        assert states[0][1:] == ("0", "78") and states[-1][1:] == ("1", "80"), states
    print(case, states, len(expected), "complete")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--engine", "--check"):
        for route in sys.argv[2:] or ("roster", "pool"):
            engine(route, sys.argv[1] == "--check")
    else:
        unittest.main()
