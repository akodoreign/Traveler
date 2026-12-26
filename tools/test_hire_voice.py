"""Check name collisions, shared scout assets, approved dialogue and actual follower playback."""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from hirelings import HIRELINGS
from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
SCOUT = "Hiruma Scout"
WARNING = "Smoke on the wind. Something big's moving to the east."
TITLE = "Iuchi Water-Shugenja"
PAY = "Coin first, Ide-sama."


def lines(v):
    if isinstance(v, dict):
        if v.get("cmd") == "cmd_showmsg":
            yield v.get("name"), v["text"]
        for child in v.values():
            yield from lines(child)
    elif isinstance(v, list):
        for child in v:
            yield from lines(child)


class Voices(unittest.TestCase):
    def test_person_key(self):
        for h in HIRELINGS:
            name, n = h["name"], h["n"]
            self.assertEqual(key(name, PAY, n), key(name + " (thinking)", PAY, n))
            self.assertNotEqual(key(name, PAY, n), key(name, PAY))
        self.assertNotEqual(key(TITLE, PAY, 55), key(TITLE, PAY, 61))
        with self.assertRaises(ValueError):
            key(SCOUT, WARNING, 44)

    def test_hirelings(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        vo = PROJECT / "resource/voice_en"
        index = json.loads((vo / "index.json").read_bytes())["lines"]
        cast = json.loads((ROOT / "tools/_speaker_voices.json").read_bytes())
        specs = [(SCOUT, "M172", "#11#", "hiruma_scout", 5, None),
                 ("Agasha Fire-Shugenja", "M404", "#20#", "agasha_fire_shugenja", 2, PAY),
                 ("Tamori Rain-caller", "M379", "#20#", "tamori_rain_caller", 2, "Coin first, Shosuro-sama.")]
        entries = {tuple(index[key(SCOUT, WARNING)])}
        for speaker, area, event, role, count, hold in specs:
            self.assertEqual(cast[speaker], role)
            self.assertEqual(list(cast.values()).count(role), 1)
            texts = {t for n, t in lines(maps[area]["event"][event]) if n == speaker}
            if hold:
                texts.remove(hold)
                self.assertNotIn(key(speaker, hold), index)
            self.assertEqual(len(texts), count)
            entries.update(tuple(index[key(speaker, text)]) for text in texts)
        self.assertEqual(len(entries), 10)
        for n, start, size in entries:
            with (vo / f"voice{n:02}.pak").open("rb") as fp:
                fp.seek(start)
                data = fp.read(size)
            self.assertTrue(data.startswith(b"OggS") and len(data) == size)
        shared = {8: [], 44: []}
        for mid, m in maps.items():
            for ev in ((m or {}).get("event") or {}).values():
                if ev.get("moveaction") == "rt_follow" and ev.get("mdlid") == "EP393":
                    n, = [r["rvar"] for r in ev["reqs0"] if r["lvar"] == "G293" and r["op"] == "=="]
                    shared[n].append(mid)
                    self.assertEqual(ev["msg"], WARNING if n == 8 else "(watching the ridge, very still)")
        self.assertEqual(shared[8], shared[44])
        self.assertGreaterEqual(len(shared[8]), 523)


def engine(n):
    import playbot
    label = "scout_voice_" + str(n)
    probe = str(Path(__file__).resolve().with_suffix(".sk"))
    with patch.object(playbot, "start_pos", return_value="[30.0,3.0,9.5,0.0]"):
        _, late = playbot.launch(label, "M101", 60, 19, ["wait 2100", "evalf " + probe, "wait 1600",
            "shot " + label, "wait 6400", "pos"], vars_=f"G293={n},G294=3", lead="P100",
            lv="6", hidden=True, quiet=True, fast=False, extra=["hear"], secs=88)
    log = (ROOT / "_art/preview/bot" / label / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "Exception in thread" not in log and "[RT] voice:" not in log
    assert f"[HVOICE] scout {n} present 1" in log and log.count("[HVOICE] closed") == 1
    for number in (55, 61):
        assert log.count(f"[HVOICE] {number} {key(TITLE, PAY, number)} Ide Tamotsu") == 2
    hits = re.findall(r"\[RT\] voice (-?\d+) Hiruma Scout", log)
    assert hits == ([key(SCOUT, WARNING)] if n == 8 else []), hits
    if hits:
        assert "HEAR END " + hits[0] in log and "HEAR CUT " + hits[0] not in log
    print("Verified separate identities and scout", n, "spoken warnings", len(hits))


if __name__ == "__main__":
    if "--engine" in sys.argv:
        for n in (8, 44):
            engine(n)
    else:
        unittest.main()
