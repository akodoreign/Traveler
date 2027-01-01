"""Pray at a shrine with fresh Taint or with clear water. Use --engine [cases] or --check."""
from collections import Counter
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_kamatori_narration import LOUD
from test_nezumi_guards import PROJECT, ROOT, load, messages

CLOUD, CLEAR = WATER = ["1043527515", "2126208440"]
CASES = {"cloud": CLOUD, "clear": CLEAR}


class Prayer(unittest.TestCase):
    def test_audio(self):
        check_pack(self, 94, "5e361f43d95503b8efdf1506a078fa1e84f7cf7daec2f91d12d04dff388affed", WATER)

    def test_every_prayer(self):
        maps = load(PROJECT / "data/map.json")
        seen = Counter()
        for m, room in maps.items():
            for number, event in room.get("event", {}).items():
                for index, page in enumerate(event.get("page") or []):
                    keys = [key(c["name"], c["text"]) for c in messages(page)]
                    if not set(WATER).intersection(keys):
                        continue
                    seen[m] += 1
                    self.assertEqual([k for k in keys if k in WATER], WATER)
                    commands = page["cmdblock"]
                    if (m, number, index) == ("M285", "#20#", 0):
                        # Escorting the guest takes precedence over the altar.
                        escort, branch = commands
                        self.assertEqual(escort["code"], "W = ::Rokugan.duskEscort();")
                        self.assertEqual(branch["cmd"], "cmd_if")
                        self.assertEqual(branch["reqs"], [dict(lvar="W", op="==", rvar=True)])
                        _, commands = branch["cmdblocks"]
                        self.assertEqual([c["cmd"] for c in commands], ["cmd_showmsg", "cmd_choices"])
                    menu, = [c for c in commands if c["cmd"] == "cmd_choices"]
                    self.assertEqual(menu["text0"], "Pray. (Draw out fresh Taint)")
                    self.assertEqual(menu["text1"], "Meditate. (Restore MP)")
                    self.assertEqual(menu["cmdblocks"][-1], [])
                    if (m, number) == ("M147", "#8#"):
                        self.assertEqual(menu["text2"], "Light a lantern for Ide Keiyomi.")
                    cleanse, branch = menu["cmdblocks"][0]
                    self.assertEqual(cleanse["code"], "W = ::Rokugan.cleanseTaint();")
                    self.assertEqual(branch["cmd"], "cmd_if")
                    self.assertEqual(branch["reqs"], [dict(lvar="W", op=">=", rvar=1)])
                    self.assertEqual(len(branch["cmdblocks"]), 2)
                    for block, (beat, expected) in zip(branch["cmdblocks"], CASES.items()):
                        cue, = messages(block)
                        self.assertEqual((cue["name"], key("", cue["text"])), ("", expected))
                        if (m, number) == ("M297", "#7#"):
                            self.assertEqual(block[0]["code"], f'::Rokugan.tideBeat("{beat}");')
                            self.assertEqual(block[1]["time"], 2670)
        self.assertEqual(seen["M252"], 2)
        self.assertGreaterEqual(len(seen), 30)
        self.assertTrue({"M101", "M147", "M297"}.issubset(seen))


def run(case, check):
    name = "water_prayer_" + case
    if not check:
        import playbot
        steps = ["wait 6700", "goto 84.55 21.85 6000", "wait 570", "face 85 24", "wait 335"]
        if case == "cloud":
            steps += ["evalf " + str(Path(__file__).resolve().with_suffix(".sk"))]
        steps += ["hold z 105", "wait 965", "shot " + name + "_scene", "wait 23500"]
        _, late = playbot.launch(name, "M252", 84.35, 18, steps, lead="P103", lv="15", vars_="G585=false",
                                 choice="0", extra=["hear", "clock 11"], fast=False, hidden=True, quiet=True, secs=85)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    assert ("[WATER] fresh 1" in log) == (case == "cloud")
    assert re.findall(r"\[RT\] cleanse: (\d+) Taint lifted", log) == ["1" if case == "cloud" else "0"]
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in WATER + [LOUD]]
        assert heard == ([] if tag == "CUT" else [LOUD, CASES[case]]), (case, tag, heard)
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
