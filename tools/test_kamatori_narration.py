"""Kamatori narrator. --engine [cases] and --check exercise four shrine states."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, load

LOUD, SHIZUE, PLACE, SILENT, BACK, SALT = [
    "-434086488", "1493386291", "818177295", "1159481603", "1994143718", "693301216"]
ORDER = [LOUD, SHIZUE, PLACE, SILENT, BACK, SALT]
CASES = {
    "shizue": ("P103", "G585=false", "1", [LOUD, SHIZUE]),
    "first": ("P104", "G585,G586,G1227=187", "0", [PLACE]),
    "vigil": ("P104", "G585,G588,G1888", "0", [SILENT]),
    "later": ("P104", "G585,G588,G590,G1227=364", "0", [SILENT]),
    "salt": ("P104", "G585,G588,G590,G484", "1", [BACK, SALT]),
}


def line(c):
    assert c["cmd"] == "cmd_showmsg" and c["name"] == ""
    return key(c["name"], c["text"])


class ShrineStates(unittest.TestCase):
    def test_pack(self):
        check_pack(self, 90, "dc6843e209c2c7e303477c2865f38d84c765d4e9366f6ad46c4a600b7bd47dc9", ORDER)

    def test_stages(self):
        ev = load(PROJECT / "data/map.json")["M252"]["event"]
        first, still, last = [ev[n] for n in ("#12#", "#23#", "#24#")]
        for e, conditions in [(first, [("G585", False)]), (still, [("G585", True), ("G484", False)]),
                              (last, [("G585", True), ("G484", True)])]:
            self.assertEqual([(r["lvar"], r["rvar"]) for r in e["reqs0"]], conditions)
            self.assertTrue(all(r["op"] == "==" for r in e["reqs0"]))
            self.assertEqual(e["pos"][::2], [85, 24])
        for e, opening, meditation in [(first, LOUD, SHIZUE), (last, BACK, SALT)]:
            opening_cmd, choice = e["page"][0]["cmdblock"]
            self.assertEqual(line(opening_cmd), opening)
            pray, meditate, leave = choice["cmdblocks"]
            self.assertIn("cleanseTaint", pray[0]["code"])
            self.assertEqual(leave, [])
            grant, kneel, said, end = meditate
            self.assertEqual(kneel["code"], '::Rokugan.shrineGate("kneel");')
            self.assertEqual(end["code"], '::Rokugan.shrineGate("end");')
            self.assertEqual((grant["cmd"], grant["pid"], grant["val"]), ("cmd_hpmp", "MP", 100))
            self.assertEqual(line(said), meditation)
            self.assertTrue(said["text"].endswith(" (MP restored.)"))
        after, before = still["page"]
        self.assertEqual(line(after["cmdblock"][0]), SILENT)
        self.assertEqual(line(before["cmdblock"][0]), PLACE)
        self.assertEqual(before["reqs"], [dict(lvar=k, op="==", rvar=v) for k, v in
            (("G585",True), ("G484",False), ("G590",False), ("G1888",False))])


def run(case, check):
    lead, flags, choice, want = CASES[case]
    name = "kamatori_voice_" + case
    if not check:
        import playbot
        steps = ["wait 6700", "goto 84.55 21.85 6000", "wait 570", "face 85 24", "wait 335", "hold z 105",
                 "wait 865", "shot " + name + "_scene", "wait 21500"]
        _, late = playbot.launch(name, "M252", 84.35, 18, steps, lead=lead, lv="15", vars_=flags,
                                 choice=choice, extra=["hear", "clock 11"], fast=False, hidden=True, quiet=True, secs=85)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in ORDER]
        assert heard == ([] if tag == "CUT" else want), (case, tag, heard)
    if case == "first":
        assert "Since Hoju died" not in log
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
