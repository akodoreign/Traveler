"""One Council Clerk at the inquest, on duty in the keep, and before the trial."""
import re
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_inquest_voices import CLERK, EXCHANGE, run as trial
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

HALL = "-563606097"
DESK = "-2000497551"
CLIPS = [EXCHANGE[0], EXCHANGE[2], HALL, DESK]
CASES = ("desk", "draft", "repeat", "closed", "hall", "dismissed", "masanobu")


class CouncilClerk(unittest.TestCase):
    def test_audio(self):
        check_pack(self, 88, "89afe696d1bd684d02592611a42c385da37fbd3a8d9a6d0d42f2d000838f27fe", CLIPS)
        tools = ROOT / "tools"
        role = load(tools / "_speaker_voices.json")[CLERK]
        cast = load(tools / "voice_recorder/cast.json")
        self.assertEqual(role, "council_clerk")
        self.assertEqual([n for n, v in cast["map"].items() if v == role], [CLERK])
        self.assertIn(role, cast["voices"])
        self.assertTrue((PROJECT / "resource/bust/npc_council_clerk/neutral.png").is_file())

    def test_regenerate(self):
        import gen_maps
        _, generated = gen_maps.make("M288")
        live = load(PROJECT / "data/map.json")["M288"]["event"]
        clerk = live["#12#"]
        for ev in (live, generated.ev):
            self.assertEqual([n for n, e in ev.items() if e.get("mdlid") == "EP490"], ["#12#"])
            self.assertEqual([ev[n]["mdlid"] for n in ("#19#", "#20#")], ["EP394", "EP575"])
            self.assertIsNone(ev["#12#"]["reqs0"])
            self.assertEqual(ev["#12#"]["role"], "custom")
        self.assertEqual(generated.ev["#12#"]["page"], clerk["page"])
        intro = clerk["page"][0]
        self.assertEqual((intro["trigger"], intro.get("reqs")), (2, None))
        line, = intro["cmdblock"]
        self.assertEqual(line["cmd"], "cmd_showmsg")
        self.assertEqual((line["name"], line["emo"]), (CLERK, "neutral"))
        self.assertEqual(line["text"], clerk["msg"].removeprefix("(A Council clerk.) "))
        self.assertEqual(key(CLERK, line["text"]), DESK)

    def test_scope(self):
        world = load(PROJECT / "data/map.json")
        hall = world["M519"]["event"]
        self.assertEqual(hall["#16#"]["mdlid"], "EP490")
        self.assertEqual(hall["#5#"]["mdlid"], "EP490")
        self.assertTrue(hall["#5#"]["msg"].startswith("Asako Masanobu:"))
        # The scene originally ran from the carpet. The staged edition moves the reply to the clerk.
        post = "#16#" if len(hall["#16#"]["page"]) > 1 else "#17#"
        actual = []
        for mid, area in world.items():
            for event, e in area.get("event", {}).items():
                if CLERK not in str(e.get("page", [])):
                    continue
                for n, page in enumerate(e.get("page", [])):
                    for c in messages(page):
                        if c.get("name") == CLERK:
                            actual.append((mid, event, n, key(CLERK, c["text"])))
        self.assertCountEqual(actual, [("M519", post, 1, HALL), ("M288", "#12#", 0, DESK),
                                       ("M288", "#12#", 1, CLIPS[0]), ("M288", "#12#", 1, CLIPS[1])])


def run(case, check):
    assert case in CASES
    if case in ("draft", "repeat"):
        return trial(case, check)
    visit = case in ("desk", "closed")
    flag = "G1721" if visit else "G1799"
    expected = [DESK] if visit else [HALL] if case == "hall" else []
    name = "clerk_voice_" + case
    if not check:
        import playbot
        flags = "G630,G651,G650=6,G652,G653,G654,G655,G658,G660,G1227=240"
        if case == "closed":
            flags += ",G1730,G1731,G1732,G1721"
        if case in ("hall", "dismissed"):
            flags += ",G1799=" + ("1" if case == "hall" else "2")
        mid, start, target = ("M288", (106, 23), "106 21") if visit else ("M519", (46, 46), "44 46")
        if case == "masanobu":
            start, target = (27, 18), "27 16"
        steps = ["wait 7200", "vars " + flag, "talkto " + target, "wait 2400" if case == "hall" else "wait 1250",
                 "shot " + name + "_scene", "wait 20000", "vars " + flag]
        _, late = playbot.launch(name, mid, *start, steps, lead="P104", party="P102", vars_=flags, lv="51",
                                 choice="1", fast=False, quiet=True, hidden=True, extra=["hear", "clock 12.48"], secs=90)
        assert not late
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |NOT set|NOT reached|missing scene actor|\[RT\] voice:", log)
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in CLIPS]
        assert heard == ([] if tag == "CUT" else expected), (case, tag, heard)
    reads = {"desk": ["false"] * 2, "closed": ["true"] * 2, "hall": ["1", "2"],
             "dismissed": ["2"] * 2, "masanobu": ["0"] * 2}
    found = re.findall("BOT var " + flag + " = " + r"(true|false|\d+)", log)
    assert found == reads[case], (case, found)
    if case == "masanobu":
        assert "Reception below" in log
    if case == "dismissed":
        assert "Descend to the keep entrance" in log
    print(case, "ok", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            run(case, sys.argv[1] == "--check")
    else:
        unittest.main()
