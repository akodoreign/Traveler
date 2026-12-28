"""Warnings on entering an area with enemies over ten levels stronger.

Run static checks without arguments. On a complete installation,
--engine scout duelist monk boundary exercises M172 at normal speed.
--engine circuit checks all three Yosai calls and a quiet return to M172.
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
MONK = (
    ("364740333", "1789511005", "898481cd2c97a7a86169f7054510acc228abd0d6b0cf3c125bd0f8ccb11896e3"),
    ("1120233708", "1120233708", "6fb0206a27f12a8cb23eb85f8b930b065f8b2bcab7eac59719083d6232df0307"),
    ("428775945", "-249614954", "f7558b22cc2ffdcaf4334eaec88fef1d62c69664b6af236c9950adbf20a7a9dd"),
)
CIRCUIT = (("M172", 68, 18, 24), ("M173", 16, 20, 23), ("M171", 42, 20, 24))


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


    def test_yosai_rotation(self):
        source, players, _, calls = cues()
        self.assertEqual(players["P132"]["name"], "Togashi Yosai")
        self.assertEqual(calls, [row[0] for row in MONK])
        selector = source.split("::Rokugan.tooHighLine <-", 1)[1].split("::Rokugan.tooHighTick", 1)[0]
        self.assertIn('v.dataid == "P132")) return ["Togashi Yosai", WARN_YOSAI[', selector)
        self.assertLess(selector.index("WARN_YOSAI"), selector.index("local lead"))
        self.assertIn("length( this.tooHigh.said) % length( WARN_YOSAI)", selector)
        self.assertLess(source.index("if( st.mapid in w.said) return;"), source.index("local l = this.tooHighLine();"))
        self.assertLess(source.index("local l = this.tooHighLine();"), source.index("w.said[st.mapid] <- true;"))
        self.assertIn('else if( l[1] == WARN_YOSAI[0] || l[1] == WARN_YOSAI[2]) msg.emo <- "happy";', source)
        portraits = (PLUGIN / "RokuganBustData.sk").read_text("utf8")
        self.assertIn('["Togashi Yosai"] = "yosai"', portraits)
        self.assertTrue((P / "resource/bust/yosai/neutral.png").is_file())

    def test_yosai_pack_and_original_count(self):
        idx = read(VO / "index.json")["lines"]
        self.assertEqual({k for k, row in idx.items() if row[0] == 68},
                         {k for k, old, _ in MONK if k != old})
        pack = (VO / "voice68.pak").read_bytes()
        self.assertEqual(sha256(pack).hexdigest(), "38756184e40b75b33d90901d9aa92d90789ba92ef1638f032ec785f783603047")
        offset = 0
        for k, old, expected in MONK:
            self.assertEqual(idx[old][0], 6)
            bank, start, size = idx[k]
            if k == old:
                with (VO / "voice06.pak").open("rb") as original:
                    original.seek(start)
                    clip = original.read(size)
            else:
                self.assertEqual((bank, start), (68, offset))
                clip = pack[start:start+size]
                self.assertEqual(clip[28:35], b"\x01vorbis")
                self.assertEqual(clip[39], 1)
                self.assertEqual(int.from_bytes(clip[40:44], "little"), 24000)
                self.assertTrue(clip[clip.rindex(b"OggS")+5] & 4)
                offset += size
            self.assertEqual(sha256(clip).hexdigest(), expected)
        self.assertEqual(offset, len(pack))

    def test_circuit_fixture(self):
        maps = read(P / "data/map.json")
        enemies = read(P / "data/enemy.json")
        for mid, x, z, low in CIRCUIT:
            m = maps[mid]
            self.assertFalse(any(e["pos"][::2] == [x, z] for e in m["event"].values()))
            groups = [g for g in m["encount"] if g.get("rate")]
            self.assertFalse(any(k.startswith("rt_if") for g in groups for k in g))
            levels = [enemies[e["id"]]["LV"] for g in groups for e in g["enemies"]]
            self.assertEqual((min(levels), max(levels)), (low, 28))


CASES = {"scout": ("P100", 17, ""), "duelist": ("P101", 17, ""),
         "monk": ("P100", 17, "P132"), "boundary": ("P100", 18, ""),
         "circuit": ("P100", 17, "P132")}


def engine(case, check):
    name = "road_warning_" + case
    lead, level, party = CASES[case]
    _, players, leads, calls = cues()
    selected = calls[0] if party else key(players[lead]["name"], leads[lead])
    expected = [] if case == "boundary" else [selected]
    route = CIRCUIT if case == "circuit" else CIRCUIT[:1]
    if case == "circuit":
        expected = calls
    shots = [name + "_scene" + ("" if not i else str(i+1)) for i in range(len(route))]
    if not check:
        import playbot
        actions = ["wait 2200", "shot " + shots[0], "wait 11500"]
        for (mid, x, z, _), shot in zip(route[1:], shots[1:]):
            actions += [f"warp {mid} {x} {z}", f"untilmap {mid} 14000",
                        "wait 1700", "shot " + shot, "wait 12500"]
        if case == "circuit":
            actions += ["warp M172 68 18", "untilmap M172 14000", "wait 4900"]
        _, late = playbot.launch(name, *route[0][:3], actions, lead=lead, party=party, lv=str(level),
                                 vars_="G100,G101,G010,G011,G012", hidden=True, quiet=True,
                                 fast=False, secs=200 if case == "circuit" else 110,
                                 extra=["hear", "tank", "clock 14"])
        assert not late, case
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and all((folder / (s + ".png")).is_file() for s in shots)
    assert "NOT reached" not in log
    if case == "circuit":
        reached = re.findall(r"BOT reached (M\d+) ", log)
        assert reached == [row[0] for row in route[1:] + route[:1]], reached
    assert not any(s in log for s in ("peopleErr", "AN ERROR", " threw ", "Exception in thread", "[RT] voice:"))
    assert log.count("too strong here:") == len(expected)
    if expected:
        for mid, _, _, low in route:
            assert f"too strong here: {mid} is level {low}-28, {players[lead]['name']} is {level}" in log
    known = set(calls) | {key(players[pid]["name"], t) for pid, t in leads.items()}
    known.update(v[2] for v in WARNINGS.values())
    known.update(old for _, old, _ in MONK)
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
