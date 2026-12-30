"""The eight gather at Hoshi. --engine gather, before or return."""
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
KEYS = ["2061920982", "-224854584", "690327340", "-2058378289", "-449502752", "1006061458"]
OBSOLETE = "-615436781"
YOSAI = "Togashi Yosai"


class JourneyGather(unittest.TestCase):
    def test_author_and_game(self):
        import gen_maps as gm
        live = json.loads((PROJECT / "data/map.json").read_bytes())["M120"]["event"]["#500#"]
        event = gm.make("M120")[1].ev["#500#"]
        from roads_together import original
        live = original({"#500#": live}, "M120")["#500#"]
        event = original({"#500#": event}, "M120")["#500#"]
        self.assertEqual(event["page"], live["page"])
        page = live["page"][1]
        self.assertEqual(page["reqs"], [gm.flag("G1801", False), gm.flag("G1800")])
        commands = page["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(commands[1]["code"], "::Rokugan.fJoinAll();")
        cues = commands[2:-1]
        self.assertEqual([c["name"] for c in cues], [YOSAI, YOSAI, "Hiruma Natsuko", YOSAI, YOSAI, YOSAI])
        self.assertEqual([key(c["name"], c["text"]) for c in cues], KEYS)
        self.assertEqual([c.get("emo") for c in cues if c["name"] == YOSAI],
                         ["happy", "worried", "determined", "neutral", "neutral"])
        routes = " ".join(c["text"] for c in cues)
        for place in ("Shrine of Osano-Wo", "Plains of Thunder", "Shiro Hiruma", "Orochi", "Crane coast",
                      "Hiro", "eta village", "High House of Light"):
            self.assertIn(place, routes)
        self.assertEqual(commands[-1]["text"], "${::Rokugan.fSummary( true)}")
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        for k in KEYS + [OBSOLETE]:
            pack, start, size = index[k]
            with (VO / f"voice{pack:02}.pak").open("rb") as f:
                f.seek(start)
                clip = f.read(size)
            self.assertTrue(len(clip) == size and clip.startswith(b"OggS"))


def engine(case):
    import playbot
    label = "hoshi_gather_" + case
    join = case == "gather"
    flags = {"gather": "G1800", "before": "G061=3", "return": "G1800,G1801"}[case]
    # The gathering starts automatically, before testplay has control.
    wait = "wait 51000" if join else "wait 2500"
    _, late = playbot.launch(label, "M120", 21, 12, [wait, CHECK, "pos"], vars_=flags, lead="P100",
                             lv="51", extra=["hear"], hidden=True, quiet=True, fast=False, secs=120)
    log = (ROOT / "_art/preview/bot" / label / "log.txt").read_text(errors="replace")
    heard = re.findall(r"\[RT\] voice (-?\d+) (?:Togashi Yosai|Hiruma Natsuko)", log)
    states = re.findall(r"\[HOSHI-GATHER\] ([\d ]+)", log)
    print(case, states, heard)
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "BOT STUCK", "HEAR CUT", "[RT] voice:",
                                     "Party B: .", "two parties of four", "HEAR SAY " + OBSOLETE))
    assert heard == (KEYS if join else [])
    for k in heard:
        assert log.count("HEAR END " + k) == 1
    assert ("All eight travelers have joined forces." in log) == join
    if join:
        assert states == ["1 1 8 0 8"]
        assert "Hiruma Natsuko, Kakita Rensei" in log and "Ide Tamotsu, Sayo." in log
    else:
        assert len(states) == 1 and states[0].split()[0] == str(int(case == "return"))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
