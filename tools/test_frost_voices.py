"""The stone lantern, E05. Use --engine [cases] for normal speed or --check for existing traces."""
from hashlib import sha256
import re
import sys
import unittest

from pack_voices import key
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

GENDO, HARUKI = "Kitsuki Gendo", "Isawa Haruki"
FROST, VOID, THANKS = "-2137632495", "1095783187", "-1459269149"
ROLES = [(GENDO, FROST, "determined"), (HARUKI, VOID, "sad"), (GENDO, THANKS, "neutral")]
CASES = ("lamp", "guest", "taken", "late")


def check_pack(test, number, expected, keys):
    idx = load(VO / "index.json")["lines"]
    blob = (VO / f"voice{number:02d}.pak").read_bytes()
    test.assertEqual(sha256(blob).hexdigest(), expected)
    test.assertEqual({k for k, row in idx.items() if row[0] == number}, set(keys))
    offset = 0
    for k in keys:
        group, start, size = idx[k]
        test.assertEqual((group, start), (number, offset))
        part = blob[offset:offset+size]
        test.assertEqual(part[:4], b"OggS")
        test.assertEqual(part[28:35], b"\x01vorbis")
        test.assertEqual((part[39], int.from_bytes(part[40:44], "little")), (1, 24000))
        end = part.rindex(b"OggS")
        test.assertTrue(24000 < int.from_bytes(part[end+6:end+14], "little") < 240000)
        offset += size
    test.assertEqual(offset, len(blob))


class FrostVoice(unittest.TestCase):
    def test_investigation(self):
        script = load(PROJECT / "data/map.json")["M286"]["event"]["#77#"]
        self.assertEqual(script["pos"], [38, 4, 17, 2])
        self.assertEqual(script["mdlid"], "CE000")
        first, clue, taken = script["page"]
        self.assertEqual(clue["trigger"], 1)
        self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in clue["reqs"]],
                         [("G1730", "==", True), ("G1732", "==", False), ("G1715", "==", False)])
        self.assertEqual(taken["reqs"][-1]["rvar"], True)
        self.assertFalse(any(c["name"] for c in messages([first, taken])))
        lines = [(c["name"], key(c["name"], c["text"]), c["emo"]) for c in messages(clue) if c["name"]]
        self.assertEqual(lines, ROLES)
        self.assertEqual(sum(c.get("lvar") == "G1715" for c in clue["cmdblock"]), 1)
        self.assertEqual(sum("trialFound" in c.get("code", "") for c in clue["cmdblock"]), 1)
        actors = load(PROJECT / "data/player.json")
        self.assertEqual([actors[n]["name"] for n in ("P102", "P104")], [GENDO, HARUKI])

    def test_haruki(self):
        check_pack(self, 82, "6828ab7aeed7421beb2895070d9e0a0172c594a02b61363a2000add8f5c2dcd6", [VOID])

    def test_gendo(self):
        check_pack(self, 81, "cd7cd20cd8ede6d826ec9f07f1f71901deba2038ebf5e206194a19c91648e96f", [FROST, THANKS])


def run(case, check):
    name = "frost_voice_" + case
    if not check:
        import playbot
        full = ("G585,G604,G615,G616,G617,G618,G619,G620,G621,G1227=246,G701,G1730,G1731,"
                "G1712,G1713,G1714,G1725,G1716,G1717,G1718,G1719,G1720,G639,G622,G630")
        flags = full + {"taken": ",G1715", "late": ",G1732"}.get(case, "")
        lead, party = ("P102", "P104") if case == "guest" else ("P104", "P102")
        steps = ["wait 7400", "face 38 17", "wait 500", "hold z 114"]
        if case in ("lamp", "guest"):
            steps += ["wait 10800", "shot " + name + "_scene", "until G1715 65000", "wait 5200"]
        else:
            steps += ["wait 1600", "shot " + name + "_scene", "wait 9700"]
        steps += ["vars G1715 G1730 G1732"]
        _, late = playbot.launch(name, "M286", 38, 15, steps, vars_=flags, lead=lead, lv="51", party=party,
                                 hidden=True, quiet=True, fast=False, choice="1", extra=["clock 12.55", "hear"], secs=125)
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|BOT threw |NOT set|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        keys = [r[1] for r in ROLES]
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in keys]
        wanted = [] if tag == "CUT" or case in ("late", "taken") else keys
        assert heard == wanted, (case, tag, heard)
    assert ("BOT var G1715 = true" in log) == (case != "late")
    if case == "taken":
        assert "notes on it are already in the record" in log
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
