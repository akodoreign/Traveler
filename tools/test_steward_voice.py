"""Test Sumai steward casting and the three castle interactions.

Use --engine loss, champion or guest to exercise the actual event and voice
reader at normal speed. The loss probe substitutes only the bout's result.
"""
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"
TITLE = "Sumai steward"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
HELLO, CHAMP, SCHOOL = "-1380964329", "-1674952853", "-1222920778"
GUEST, LOSS = "46738520", "2070659838"


class Steward(unittest.TestCase):
    def test_all_five_recordings(self):
        import mawashi_quest as mq
        steward = json.loads((PROJECT / "resource/sumai/mawashi.json").read_bytes())["steward"]
        for label in ("hello", "done", "school", "name"):
            self.assertEqual(steward[label], mq.STEWARD[label])
        self.assertEqual(steward["name"], TITLE)
        self.assertIn("Grip of Earth Dojo", steward["school"])
        self.assertIn("Stone Tower", steward["school"])
        self.assertTrue(steward["school"].endswith("If Kaiu-san bows, duck."))
        events = json.loads((PROJECT / "data/map.json").read_bytes())["M511"]["event"]
        counter = events["#99#"]
        self.assertEqual(counter["mdlid"], "EP569")
        self.assertNotIn(TITLE, json.dumps(events["#14#"]))
        guest, = counter["page"][0]["cmdblock"][1]["cmdblocks"][1]
        self.assertEqual(guest["name"], TITLE)
        script = (PROJECT / "plugin/rokugan/RokuganMawashi.sk").read_text(encoding="utf8")
        loss, = re.findall(r'mawashiData\(\)\.steward\.name,\s*"([^"]+)"', script)
        cues = [steward["hello"], steward["done"], steward["school"], guest["text"], loss]
        ids = [key(TITLE, c) for c in cues]
        self.assertEqual(ids, [HELLO, CHAMP, SCHOOL, GUEST, LOSS])
        names = json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())
        self.assertEqual([n for n, v in names.items() if v == "sumai_steward"], [TITLE])
        cast = json.loads((ROOT / "tools/voice_recorder/cast.json").read_bytes())
        self.assertEqual(cast["map"][TITLE], "sumai_steward")
        self.assertIn("sumai_steward", cast["voices"])
        emotions = json.loads((ROOT / "tools/bust_emotions.json").read_bytes())
        self.assertEqual([emotions[TITLE + "\t" + c] for c in cues],
                         ["neutral", "happy", "neutral", "neutral", "worried"])
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        self.assertNotIn("-1377530451", index)
        for k in ids:
            pack, start, size = index[k]
            with (VO / f"voice{pack:02}.pak").open("rb") as f:
                f.seek(start)
                audio = f.read(size)
            self.assertTrue(audio.startswith(b"OggS") and len(audio) == size)


def engine(case):
    import playbot
    # The practice belt and equipment notices are unvoiced. Leave room for
    # the ordinary text delay before the tournament choice and last response.
    expected, wait = {"loss": ([HELLO, SCHOOL, LOSS], 67000),
                      "champion": ([CHAMP], 27700),
                      "guest": ([GUEST], 8100)}[case]
    label = "steward_voice_" + case
    steps = ["wait 1800", CHECK, "talkto 46 36", f"wait {wait}", "pos"]
    _, late = playbot.launch(label, "M511", 46, 33, steps, vars_="G491", lv="30",
                             choice="0" if case == "loss" else "2", lead="P100" if case == "guest" else "P103",
                             extra=["hear", "steward" + ("champ" if case == "champion" else case)],
                             secs=125, fast=False, hidden=True, quiet=True)
    log = (ROOT / "_art/preview/bot" / label / "log.txt").read_text(errors="replace")
    heard = re.findall(r"\[RT\] voice (-?\d+) Sumai steward", log)
    print(case, heard, re.findall(r"HEAR END (-?\d+) \d+ (\d+)", log))
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "BOT STUCK", "HEAR CUT",
                                      "BOT threw ", "AN ERROR", "[RT] voice:", "Tuesday"))
    assert heard == expected
    for k in heard:
        assert log.count("HEAR END " + k) == 1
    assert log.count("[STEWARD-LOSS]") == int(case == "loss")
    if case == "loss":
        assert log.count("mawashi: got A211") == 1
    if case == "champion":
        assert "CHOICE 2: Not now." in log


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
