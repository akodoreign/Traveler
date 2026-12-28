"""Warnings on entering an area with enemies over ten levels stronger.

Run static checks without arguments. On a complete installation,
--engine scout duelist monk boundary exercises M172 at normal speed.
--check reads the same logs without starting a game.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "_tools/rpgcobo-tool/project"
VO = P / "resource/voice_en"
PLUGIN = P / "plugin/rokugan"
WARNINGS = {
    "P100": ("natsuko", "657901819", "920016657",
             "8c417136d4079277e7a9737d14c606992c2e892a16d31d52b32ad8f9ef952efb"),
    "P101": ("rensei", "820509684", "-362058472",
             "2336cb4012e93475a7b8241e947168f919066478bdacd15f35f59c657d68ebd8"),
}


def read(path):
    return json.loads(path.read_bytes())


def cues():
    source = (PLUGIN / "RokuganPeople.sk").read_text("utf8")
    players = read(P / "data/player.json")
    monk, travelers = source.split("local WARN_YOSAI = [", 1)[1].split("local WARN = {", 1)
    travelers = travelers.split("};", 1)[0]
    leads = dict(re.findall(r'\b(P\d+) = "([^"]+)"', travelers))
    calls = [key(players["P132"]["name"], s) for s in re.findall(r'"([^"]+)"', monk)]
    return source, players, leads, calls


class RoadWarnings(unittest.TestCase):
    def test_active_speaker_and_presentation(self):
        source, players, leads, calls = cues()
        idx = read(VO / "index.json")["lines"]
        self.assertEqual(set(leads), {f"P{i}" for i in range(100, 108)})
        active = {pid: key(players[pid]["name"], text) for pid, text in leads.items()}
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(set(calls + list(active.values()))), 11)
        for k in calls + list(active.values()):
            self.assertIn(k, idx)
        self.assertIn("Oh... huh. That would be me. Back we go.", leads["P100"])
        self.assertIn("I could draw first.", leads["P101"])
        self.assertIn('if( l[1] == WARN.P100 || l[1] == WARN.P101) msg.emo <- "determined";', source)
        self.assertIn('name = l[0], text = l[1]', source)
        self.assertIn('cmdblock = [msg]', source)
        portraits = (PLUGIN / "RokuganBustData.sk").read_text("utf8")
        for pid, (bust, k, original, _) in WARNINGS.items():
            self.assertEqual(active[pid], k)
            self.assertIn(original, idx)
            self.assertIn('["%s"] = "%s"' % (players[pid]["name"], bust), portraits)
            self.assertTrue((P / "resource/bust" / bust / "determined.png").exists())

    def test_warning_clip_and_25hz_mouth(self):
        idx = read(VO / "index.json")["lines"]
        self.assertEqual({k for k, row in idx.items() if row[0] == 67},
                         {v[1] for v in WARNINGS.values()})
        data = (VO / "voice67.pak").read_bytes()
        self.assertEqual(sha256(data).hexdigest(),
                         "0a57bb97a3d2498aef1aaa0feaf746070d57b4b336fc5d7e5fece95f14932a14")
        offset = 0
        for bust, k, old, expected in WARNINGS.values():
            _, start, size = idx[k]
            self.assertEqual(start, offset)
            clip = data[start:start+size]
            offset += size
            self.assertEqual(clip[28:35], b"\x01vorbis")
            self.assertEqual(clip[39], 1)
            self.assertEqual(int.from_bytes(clip[40:44], "little"), 24000)
            end = clip.rindex(b"OggS")
            samples = int.from_bytes(clip[end+6:end+14], "little")
            tracks = read(P / f"resource/native_human/expressions/trav_{bust}_speech.json")
            self.assertIn(old, tracks)
            self.assertEqual(sha256(tracks[k].encode()).hexdigest(), expected)
            self.assertEqual(len(tracks[k]), (samples+959)//960)
            self.assertEqual(tracks[k][0]+tracks[k][-1], "00")
            self.assertLessEqual(set(tracks[k]), set("0123"))
        self.assertEqual(offset, len(data))


CASES = {"scout": ("P100", 17, ""), "duelist": ("P101", 17, ""),
         "monk": ("P100", 17, "P132"), "boundary": ("P100", 18, "")}


def engine(case, check):
    name = "road_warning_" + case
    lead, level, party = CASES[case]
    _, players, leads, calls = cues()
    selected = calls[0] if party else key(players[lead]["name"], leads[lead])
    expected = [] if case == "boundary" else [selected]
    if not check:
        import playbot
        actions = ["wait 2200", "shot " + name + "_scene", "wait 11500"]
        _, late = playbot.launch(name, "M172", 68, 18, actions, lead=lead, party=party, lv=str(level),
                                 vars_="G100,G101,G010,G011,G012", hidden=True, quiet=True,
                                 fast=False, secs=110, extra=["hear", "tank", "clock 14"])
        assert not late, case
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not any(s in log for s in ("peopleErr", "AN ERROR", " threw ", "Exception in thread", "[RT] voice:"))
    assert log.count("too strong here:") == len(expected)
    if expected:
        assert "too strong here: M172 is level 24-28, %s is %d" % (players[lead]["name"], level) in log
    known = set(calls) | {key(players[pid]["name"], t) for pid, t in leads.items()}
    known.update(v[2] for v in WARNINGS.values())
    for tag in ("SAY", "END", "CUT"):
        played = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in known]
        assert played == ([] if tag == "CUT" else expected), (case, tag, played)
    print(case, expected, "complete")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
