"""Keep the Keeper's joke in the road scene and play Rensei's replies in order."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

FIRST = ["-1646968700", "8077426", "-1013137928", "1873451512"]
ORDER = ["326800104", "456763039", "1157837080", "-1790709800", "1725346168"]
OLD = "2011784801"
RENSEI = "Kakita Rensei"
REPLY = "Everyone was, my lady. Morishu's name came off the board in one night. Nobody has said it since."


class Palanquin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.scene = cls.world["M201"]["event"]["#3#"]["page"][1]
        cls.guard, = cls.scene["cmdblock"]
        import road_companion as r
        events = cls.world["M201"]["event"]
        body = list(cls.guard["cmdblocks"][0])
        for n in ("#86#", "#87#"):
            body.extend(events[n]["page"][0]["cmdblock"])
        cls.milestones = [c.get("rvar") for c in body if c.get("lvar")==r.STAGE]
        cls.line = [c for c in body if c["cmd"] not in ("cmd_wait", "cmd_script")
                    and c.get("lvar")!=r.STAGE and c.get("text") not in (r.WALK, r.ASK)]

    def test_progress(self):
        before = [dict(lvar="G333", op="==", rvar=False), dict(lvar="G301", op="==", rvar=True)]
        self.assertEqual(self.scene["trigger"], 6)
        import road_companion as r
        self.assertEqual(self.milestones,[1,2,0])
        self.assertEqual(self.scene["reqs"], [before[0], *r.ROAD])
        self.assertEqual(self.guard["reqs"], before)
        flags = [(t["lvar"], t["rvar"]) for t in self.line if t["cmd"] == "cmd_compute"]
        self.assertEqual(flags, [("G333", True), ("G302", True), ("G232", 5), ("G1227", 16)])

    def test_response(self):
        subject, answer, retort = self.line[11:14]
        self.assertEqual([s["name"] for s in (subject, answer, retort)], ["Doji Sanae", RENSEI, "Doji Sanae"])
        self.assertIn("Kakita Morishu", subject["text"])
        self.assertEqual(answer["text"], REPLY)
        self.assertEqual(answer["act"], "rei")
        self.assertEqual(retort["text"], "You just did.")
        self.assertEqual(answer["rtfx"], retort["rtfx"])
        rows = [s for s in messages(self.line) if s["name"] == RENSEI]
        self.assertEqual([key(RENSEI, s["text"]) for s in rows], FIRST + ORDER)
        self.assertEqual([s["emo"] for s in rows[4:]], ["worried", "neutral", "surprised", "neutral", "worried"])
        self.assertTrue(rows[-1]["zoom"])
        self.assertEqual([s["text"] for s in messages(self.world) if key(s["name"], s["text"]) in ORDER],
                         [s["text"] for s in rows[4:]])

    def test_rebuild(self):
        import apply_dialog_fixes as fixes
        import gen_maps as gm
        revisions = [f for f in fixes.FIXES if f[1] == "M201"]
        older = deepcopy(self.line[11:14])
        older[1]["text"], = [f[2] for f in revisions if f[0] == "set" and f[3].get("text") == REPLY]
        self.assertEqual(key(RENSEI, older[1]["text"]), OLD)
        with TemporaryDirectory() as td, patch.object(fixes, "DATA", td), patch.object(sys, "stdout"), \
                patch.object(fixes, "FIXES", revisions), patch.object(sys, "argv", ["fix"]), patch("builtins.print"):
            path = Path(td) / "map.json"
            for source in (gm.S02_CR1[10:11], older, self.line[11:14]):
                block = {"page": [{"cmdblock": source}]}
                path.write_text(json.dumps({"M201": {"event": {"#3#": block}}}), "utf8")
                fixes.main()
                got = load(path)["M201"]["event"]["#3#"]["page"][0]["cmdblock"]
                self.assertEqual(got, self.line[11:14])

    def test_mouth_alignment(self):
        check_pack(self, 134, "43c8e4fc162ea06a7cd6cfa4991fe67bebd68884555199e9c74be33459042742", ORDER)
        index = load(VO / "index.json")["lines"]
        self.assertEqual([index[k] for k in FIRST + [OLD]],
                         [[5, 27831984, 9633], [5, 30175205, 12119], [5, 28106748, 37546],
                          [5, 30714429, 13605], [5, 30944115, 42757]])
        cues = load(PROJECT / "resource/native_human/expressions/trav_rensei_speech.json")
        blob = (VO / "voice134.pak").read_bytes()
        self.assertIn(OLD, cues)
        for k in ORDER:
            _, start, size = index[k]
            ogg = blob[start:start+size]
            at = ogg.rindex(b"OggS")
            samples = int.from_bytes(ogg[at+6:at+14], "little")
            self.assertEqual(len(cues[k]), (samples + 959) // 960)
            self.assertEqual(cues[k][0] + cues[k][-1], "00")
            self.assertTrue(all(abs(int(a)-int(b)) <= 1 for a, b in zip(cues[k], cues[k][1:])))


def native(case, check):
    name = "palanquin_" + case
    shot = name + "_scene"
    seen = case == "return"
    if not check:
        import playbot
        with TemporaryDirectory() as td:
            probe = Path(td) / "arrival.sk"
            probe.write_text('printf("[ROAD] %S %d %d\\n", ::rpgstage.mapid, ::rpgvar["G333"] ? 1 : 0, '
                             '::rpgvar["G302"] ? 1 : 0); flushStdOut();', encoding="utf8")
            steps = ["wait 4800", "shot " + shot] if seen else [
                "wait 39700", "shot " + shot, "until G1637 153000",
                "untilmap M201 41900", "hold right 2410", "untilmap M201 88000",
                "hold right 2060",
                "until G302 178000", "wait 31000"]
            flags = "G301,G333,G302" if seen else "G301"
            _, late = playbot.launch(name, "M201", 30, 19, steps + ["evalf " + str(probe)],
                                     lead="P101", lv="9", vars_=flags, hidden=True, quiet=True, fast=False,
                                     extra=["hear", "clock 12", "encinc 0"], secs=355)
            assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|BOT NOT reached|BOT jump|Exception in thread|BOT threw |\[RT\] voice:", log)
    assert "[ROAD] M201 1 1" in log
    for tag in ("SAY", "END", "CUT"):
        got = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in FIRST + ORDER + [OLD]]
        assert got == ([] if seen or tag == "CUT" else FIRST + ORDER), (tag, got)
    print(name, "PASS", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or ("road", "return"):
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
