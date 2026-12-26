"""Check the exhibition judge's portrait without altering any speaker labels."""
from pathlib import Path
import json
import sys
import unittest

from test_gallery import INTERACT, PROJECT, ROOT, commands


class GalleryPortraits(unittest.TestCase):
    def test_speakers(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        garden = maps["M499"]["event"]
        table = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text(encoding="utf8")
        self.assertEqual(garden["#30#"]["mdlid"], "EP583")
        names = [c["name"] for c in commands(garden["#30#"]) if c["cmd"] == "cmd_showmsg"]
        self.assertEqual(names, ["Court judge"] * 10)
        self.assertIn('["Imperial Magistrate"] = "npc_imperial_magistrate"', table)
        self.assertTrue((PROJECT / "resource/bust/npc_imperial_magistrate/neutral.png").is_file())


def engine(fast):
    import playbot
    name = "gallery_bust_" + ("log" if fast else "scene")
    check = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
    # Check the same name outside the garden, then use its real event.
    # Walking the invitation route is covered by test_gallery.
    route = ["wait 2500", check, "warp M499 32 21", "wait 2000", "face 32 19", *INTERACT,
             "wait 3300", check, "shot " + name + "_judge", "wait 650", "pos"]
    _, late = playbot.launch(name, "M511", 70, 60, route, lead="P103", choice="0",
                             vars_="G489,G1875,G1876",
                             hidden=True, fast=fast, quiet=True, secs=80)
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in (" threw ", "AN ERROR", "NOT reached", "BOT STUCK", "Exception in thread"))
    assert "[EXHIBIT] M511 none" in log
    assert "[EXHIBIT] M499 npc_imperial_magistrate" in log
    if fast:
        assert "MSG Court judge: I'd like to hear" in log
        assert "BUST npc_imperial_magistrate/neutral.png" in log
    else:
        assert "[EXHIBIT] visible npc_imperial_magistrate" in log
        assert (out / (name + "_judge.png")).is_file()
    print(name, "PASS")


if __name__ == "__main__":
    if sys.argv[1:] in (["--engine"], ["--fast"]):
        engine(sys.argv[1] == "--fast")
    else:
        unittest.main()
