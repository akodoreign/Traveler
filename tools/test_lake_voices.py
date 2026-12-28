"""Gendo at the lake. Use --engine [cases] and --check on a native bench."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import GENDO, check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

TOMI = ["-1916659262", "616683754"]
INN = ["251860761", "-773207611"]
PILGRIM = ["-717773071", "135617975"]
TRACKS = TOMI + INN + PILGRIM
ORIGINALS = {"949011235", "-1352055705", "-943933215", "-195007325"}
CASES = ("wash", "keeper", "read", "leave", "pilgrim", "aside", "aside_second")
LIVE = [("M285", "#196#", 1, TOMI, ["neutral", "determined"]),
        ("M935", "#5#", 1, INN[:1], ["neutral"]),
        ("M935", "#6#", 0, INN[1:], ["determined"]),
        ("M285", "#198#", 1, PILGRIM[:1], ["neutral"]),
        ("M285", "#202#", 0, PILGRIM[1:], ["worried"])]


def voice(rows):
    return [key(GENDO, c["text"]) for c in messages(rows) if c["name"] == GENDO]


def interact(page, flags, choice=0):
    def enabled(obj):
        return all(flags.get(r["lvar"], False) == r["rvar"] for r in obj.get("reqs") or [])

    def visit(cmds):
        for c in cmds:
            if c["cmd"] == "cmd_if":
                branches = c["cmdblocks"]
                k = 0 if enabled(c) else 1
                if len(branches) > k:
                    yield from visit(branches[k] or [])
            elif c["cmd"] == "cmd_choices":
                yield from visit(c["cmdblocks"][choice])
            elif c["cmd"] == "cmd_compute":
                flags[c["lvar"]] = c["rvar"]
            elif c["cmd"] == "cmd_showmsg":
                yield c
    return voice(list(visit(page["cmdblock"]))) if enabled(page) else []


class LakeVoices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = load(PROJECT / "data/map.json")
        cls.trial = load(PROJECT / "resource/trial/phoenix_trial.json")

    def page(self, mid, event, number):
        return self.db[mid]["event"][event]["page"][number]

    def test_pack(self):
        check_pack(self, 86, "c756215c07cfadc006b502b16afa6d83fc096355e40d98a3670a6cfb1eabc854", TRACKS)
        self.assertTrue(ORIGINALS.issubset(load(VO / "index.json")["lines"]))

    def test_author_and_playback(self):
        by_flag = {point["flag"]: point for location in self.trial["investigation"]["locations"]
                   for point in location["points"]}
        active = {r["text"]: r["emo"] for mid, ev, n, _, _ in LIVE
                  for r in messages(self.page(mid, ev, n)) if r["name"] == GENDO}
        expected = {}
        for flag in ("G1716", "G1717", "G1718"):
            for line in by_flag[flag]["lines"]:
                if line[0] == GENDO:
                    expected[re.sub(r"^\([^()]*\)\s*", "", line[1])] = line[2]
        self.assertEqual(active, expected)
        for mid, ev, n, wanted, moods in LIVE:
            page = self.page(mid, ev, n)
            self.assertEqual(voice(page), wanted)
            self.assertEqual([r["emo"] for r in messages(page) if r["name"] == GENDO], moods)
        self.assertTrue(any("in three mouths" in c["text"] for c in messages(self.db["M653"])))
        self.assertFalse(any(k in ORIGINALS for k in voice([self.db[m] for m in ("M285", "M935")])))

    def test_either_order(self):
        maid = self.page("M628", "#195#", 1)
        pilgrim = self.page("M285", "#198#", 1)
        shore = self.page("M285", "#202#", 0)
        for first in (False, True):
            state = dict(G1730=True)
            if first:
                self.assertEqual(len(interact(maid, state)), 2)
            self.assertFalse(interact(shore, state))
            self.assertEqual(interact(pilgrim, state), PILGRIM[:1])
            self.assertTrue(state["G1759"])
            self.assertFalse(interact(pilgrim, state))
            self.assertEqual(interact(shore, state), PILGRIM[1:])
            self.assertTrue(state["G1718"])
            self.assertFalse(state["G1759"])
            self.assertFalse(interact(shore, state))
            self.assertFalse(interact(pilgrim, state))
            if not first:
                self.assertEqual(len(interact(maid, state)), 2)
            self.assertTrue(state["G1725"])

    def test_accounts(self):
        counter = self.page("M935", "#5#", 1)
        book = self.page("M935", "#6#", 0)
        wash = self.page("M285", "#196#", 1)
        for first in (True, False):
            state = dict(G1730=True)
            if first:
                self.assertEqual(interact(wash, state), TOMI)
            self.assertFalse(interact(book, state))
            self.assertEqual(interact(counter, state), INN[:1])
            self.assertFalse(interact(book, state, choice=1))
            self.assertTrue(state["G1758"])
            self.assertFalse(interact(counter, state))
            self.assertEqual(interact(book, state), INN[1:])
            self.assertTrue(state["G1717"])
            self.assertFalse(state["G1758"])
            self.assertFalse(interact(book, state))
            if not first:
                self.assertEqual(interact(wash, state), TOMI)
            self.assertTrue(state["G1716"])
            self.assertFalse(interact(wash, state))
        for mid, ev, n, _, _ in LIVE:
            self.assertFalse(interact(self.page(mid, ev, n), dict(G1730=True, G1732=True)))


def run(case, check):
    name = "lake_voice_" + case
    flags, mid, x, z, X, Z, goal, keys = {
        "wash": ("", "M285", 27, 42, 27, 44, "G1716", TOMI),
        "keeper": ("", "M935", 12, 16, 14.5, 15.5, "G1758", INN[:1]),
        "read": (",G1758", "M935", 10, 16, 10, 18, "G1717", INN[1:]),
        "leave": (",G1758", "M935", 10, 16, 10, 18, "G1758", []),
        "pilgrim": ("", "M285", 98, 26, 98, 28, "G1759", PILGRIM[:1]),
        "aside": (",G1759", "M285", 91, 17, 90.8, 14.5, "G1718", PILGRIM[1:]),
        "aside_second": (",G1759,G1725", "M285", 91, 17, 90.8, 14.5, "G1718", PILGRIM[1:]),
    }[case]
    if not check:
        import playbot
        from test_envoy_house import FLAGS
        initial = FLAGS + ",G1712,G1713,G1714" + flags
        steps = ["wait 9100", f"face {X} {Z}", "wait 590", "hold z 127",
                 "wait 1250" if case == "leave" else "wait 6100", "shot " + name + "_scene",
                 f"until {goal} 94000", "wait 9400", "vars G1716 G1717 G1718 G1758 G1759"]
        _, late = playbot.launch(name, mid, x, z, steps, lead="P104", party="P102", vars_=initial,
                                 lv="51", choice="0" if case == "read" else "1", quiet=True,
                                 hidden=True, fast=False, extra=["hear", "clock 12.48"], secs=166)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in TRACKS or k in ORIGINALS]
        assert heard == ([] if tag == "CUT" else keys), (case, tag, heard)
    assert f"BOT var {goal} = true" in log
    if case.startswith("aside"):
        assert "BOT var G1759 = false" in log
    if case == "leave":
        assert "CHOICE 1: Leave the book here." in log and "BOT var G1717 = false" in log
    print(case, goal, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
