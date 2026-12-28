"""Ashimoshi in the west tower. --engine previews the original victory block, --check reads its log."""
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, load, messages

GHOST = "Ashimoshi"
KEYS = ["984564985", "1958559333", "285164733"]
VICTORY = "1915704512"
ORDER = [VICTORY, *KEYS]


class AshimoshiVoice(unittest.TestCase):
    def test_recordings(self):
        check_pack(self, 103, "2cd539f2515b1388ca9a7620c9075e1acff03216ae696e72de4374eae0918542", KEYS)

    def test_cast(self):
        cast = load(ROOT / "tools/voice_recorder/cast.json")
        self.assertIn("ashimoshi", cast["voices"])
        for mapping in (cast["map"], load(ROOT / "tools/_speaker_voices.json")):
            self.assertEqual([n for n, v in mapping.items() if v == "ashimoshi"], [GHOST])
            self.assertNotEqual(mapping["Shiba Ashimita"], mapping[GHOST])
        self.assertTrue((PROJECT / "resource/bust/npc_ashimoshi/neutral.png").is_file())
        portraits = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf-8")
        self.assertIn('["Ashimoshi"] = "npc_ashimoshi"', portraits)

    def test_victory_after_storm(self):
        maps = load(PROJECT / "data/map.json")
        top = maps["M280"]["event"]
        self.assertEqual(top["#3#"]["mdlid"], "EP438")
        self.assertEqual(top["#3#"]["reqs0"], [dict(lvar="G601", op="==", rvar=False)])
        gate = top["#4#"]["page"][0]["cmdblock"][0]
        self.assertEqual([(r["lvar"], r["op"], r["rvar"]) for r in gate["reqs"]],
                         [("G601", "==", False), ("G585", "==", True)])
        c = gate["cmdblocks"][0]
        self.assertEqual(c[0], dict(cmd="cmd_compute", lvar="G601", op="=", rvar=True))
        self.assertEqual([m["name"] for m in c[2:5]], ["Shiba Ashimita", "Shiba Ashimita", "Isawa Haruki"])
        self.assertEqual((c[6]["cmd"], c[6]["gid"]), ("cmd_battle1", 78))
        self.assertEqual([m["name"] for m in c[7:11]], ["", GHOST, GHOST, GHOST])
        self.assertEqual([key(m["name"], m["text"]) for m in c[7:11]], ORDER)
        self.assertEqual([m for m in messages(maps) if m.get("name") == GHOST], c[8:11])
        self.assertEqual((c[12]["lvar"], c[12]["rvar"], c[13]["cmd"]), ("G1227", 38, "cmd_choices"))


def preview(check):
    name = "ashimoshi_voice"
    shot = name + "_scene"
    if not check:
        import playbot
        probe = str(Path(__file__).resolve().with_suffix(".sk"))
        with patch.object(playbot, "start_pos", return_value="[7.5,1.5,5.0,0.0]"):
            _, late = playbot.launch(name, "M280", 15, 10,
                                     ["wait 4500", "evalf " + probe, "wait 10900", "shot " + shot,
                                      "wait 18500", "vars G601"], lead="P104", party="P131", lv="12",
                                     vars_="G585,G601", hidden=True, quiet=True, fast=False,
                                     extra=["hear", "clock 16"], secs=78)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|\[RT\] voice:", log)
    assert log.count("[ASHIMOSHI] complete M280 1") == 1
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k in ORDER]
        assert heard == ([] if tag == "CUT" else ORDER), (tag, heard)
    assert re.findall(r"\[RT\] voice (-?\d+) Ashimoshi", log) == KEYS
    print("Victory narration and all three replies completed.")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        preview(sys.argv[1] == "--check")
    else:
        unittest.main()
