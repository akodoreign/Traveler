"""Check the four hiring lines and X012 follower speech. Pass --engine for real-time playback."""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
SPEAKER = "Kuni Shugenja"
FOLLOW = "The stones are counting."


def speech(obj):
    if isinstance(obj, dict):
        if obj.get("cmd") == "cmd_showmsg" and obj.get("name") == SPEAKER:
            yield obj["text"]
        for v in obj.values():
            yield from speech(v)
    if isinstance(obj, list):
        for v in obj:
            yield from speech(v)


class KuniVoiceTest(unittest.TestCase):
    def test_recruit_and_follower_recordings(self):
        ev = json.loads((PROJECT / "data/map.json").read_bytes())["M101"]["event"]
        follower = [e for e in ev.values() if e.get("mdlid") == "EP388" and e.get("moveaction") == "rt_follow"]
        self.assertEqual(len(follower), 1)
        self.assertIn(FOLLOW, follower[0]["msg"])
        lines = set(speech(ev))
        self.assertEqual(len(lines), 4)
        lines.add(FOLLOW)
        cast = json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())
        self.assertEqual(cast[SPEAKER], "kuni_shugenja")
        self.assertEqual(list(cast.values()).count(cast[SPEAKER]), 1)
        vo = PROJECT / "resource/voice_en"
        index = json.loads((vo / "index.json").read_bytes())["lines"]
        entries = {tuple(index[key(SPEAKER, t)]) for t in lines}
        self.assertEqual(len(entries), len(lines))
        for pack, start, size in entries:
            with (vo / f"voice{pack:02}.pak").open("rb") as fp:
                fp.seek(start)
                data = fp.read(size)
            self.assertTrue(data.startswith(b"OggS") and len(data) == size)


def engine():
    import playbot
    name = "kuni_voice"
    probe = str(Path(__file__).resolve().with_suffix(".sk"))
    with patch.object(playbot, "start_pos", return_value="[30.0,3.0,9.5,0.0]"):
        steps = ["wait 2200", "evalf " + probe, "wait 1500", "shot kuni_voice_speaking",
                 "wait 4900", "pos"]
        _, late = playbot.launch(name, "M101", 60, 19, steps,
                                vars_="G293=2,G294=3", lead="P100", lv="6", hidden=True, quiet=True,
                                fast=False, extra=["hear"], secs=88)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "Exception in thread" not in log
    assert "[KUNI] hired 2 present 1" in log
    hits = re.findall(r"\[RT\] voice (-?\d+) Kuni Shugenja", log)
    assert hits == [key(SPEAKER, FOLLOW)], f"Expected one follower playback, got {len(hits)}"
    assert "HEAR END " + hits[0] in log and "HEAR CUT " + hits[0] not in log
    assert log.count("[KUNI] follower closed") == 1
    print("The Kuni follower played her own line exactly once and closed.")


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
