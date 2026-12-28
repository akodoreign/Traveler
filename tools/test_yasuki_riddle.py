"""Yosai's Yasuki clue and all three adjacent replies. Use --engine then --check."""
from hashlib import sha256
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load
from test_yosai_voice import ACCEPT, DECLINE, FULL, SPEAKER, speech

RIDDLE = "-1966906151"
CASES = {"pass": DECLINE, "join": ACCEPT, "full": FULL}
REPLIES = {
    "-540341580": "00b9d75b4baf374865e324492f1fbcfe2961501c6a11158fce1bea55a4f4780b",
    "445322935": "c4944b718a381f30ae6e4b772baa9756b6076da2cccbf62de6565a68af4c1e28",
    "2038223542": "a3d2c88ac431f8f11972a455becda02f52051b799be9dffeaf5460c31fd9d03c"
}


class YosaiYasuki(unittest.TestCase):
    def test_pack(self):
        check_pack(self, 89, "8af5f0af43b158c573c9649af5cc70e7f0671b22f87a3ba5a3294830dc944251", [RIDDLE])
        idx = load(VO / "index.json")["lines"]
        for k, digest in REPLIES.items():
            pack, offset, size = idx[k]
            with (VO / f"voice{pack:02d}.pak").open("rb") as f:
                f.seek(offset)
                self.assertEqual(sha256(f.read(size)).hexdigest(), digest)

    def test_inn(self):
        import gen_maps as gm
        m = load(PROJECT / "data/map.json")
        ev = m["M213"]["event"]["#84#"]
        self.assertEqual((ev["mdlid"], ev["pos"][::2]), ("EP309", [43, 22]))
        self.assertEqual(ev["reqs0"], [gm.flag("G607")] + [gm.flag(v, False) for v in ("G608", "G759", "G1352")])
        first, repeat = ev["page"]
        self.assertEqual(first["cmdblock"], [])
        self.assertEqual(repeat["reqs"], ev["reqs0"])
        line, members, choice = repeat["cmdblock"]
        self.assertEqual((line["name"], line["text"]), (SPEAKER, gm.YOSAI_SAYS["M213"]))
        self.assertEqual(key(SPEAKER, line["text"]), RIDDLE)
        self.assertIn("n < 4", members["code"])
        room, full = choice["cmdblocks"]
        yes, no = room[0]["cmdblocks"]
        for branch, wanted in [(yes, ACCEPT), (no, DECLINE), (full, FULL)]:
            self.assertEqual([(key(SPEAKER, c["text"]), c["emo"]) for c in speech(branch)], [(wanted, "happy")])
        self.assertEqual(sum(c.get("playerid") == "P132" for c in yes), 1)
        self.assertEqual(sum(c.get("lvar") == "G608" for c in yes), 1)
        self.assertTrue(all("playerid" not in c and "lvar" not in c for c in no + full))
        self.assertEqual(sum(key(SPEAKER, c["text"]) == RIDDLE for c in speech(m)), 1)


def run(case, check):
    wanted = [RIDDLE, CASES[case]]
    name = "yasuki_riddle_" + case
    if not check:
        import playbot
        steps = ["wait 7200", "vars G608", "talkto 43 22", "wait 3500",
                 "shot " + name + "_scene", "wait 23000", "vars G608"]
        start = ("M213", 43, 24)
        if case == "full":
            # As at Cakon, direct four-member test spawns can stay below
            # the walkable floor. Add the party before loading the inn.
            start = ("M903", 17, 11)
            steps = ["wait 1900", "warp M213 43 24", "untilmap M213 15500", *steps]
        _, late = playbot.launch(name, *start, steps, lead="P100", lv="27",
                                 party="P100,P101,P102,P104" if case == "full" else "P101",
                                 vars_="G607,G608=false,G759=false,G1352=false", choice="1" if case == "pass" else "0",
                                 extra=["hear", "clock 13"], fast=False, hidden=True, quiet=True, secs=90)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k == RIDDLE or k in REPLIES]
        assert heard == ([] if tag == "CUT" else wanted), (case, tag, heard)
    assert re.findall("BOT var G608 = (true|false)", log) == ["false", "true" if case == "join" else "false"]
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
