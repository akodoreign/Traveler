"""The public archive. Use --engine for live choices and --check for previous runs."""
import re
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages

MONK = "Censor-monk"
ROLE = "censor_monk"
ORDER = ["-1974135882", "392841579", "1120591156"]
DENY, YIELD, REMIND = ORDER
CHARM, FALCON = "1981715693", "-971948890"
CASES = {
    "charm": ("0", [DENY, CHARM, YIELD]),
    "falcon": ("1", [DENY, FALCON]),
    "leave": ("2", [DENY]),
    "return": ("", [REMIND]),
}


def keys(block):
    return [key(s["name"], s["text"]) for s in messages(block)]


class ArchiveMonk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.archive = cls.world["M508"]["event"]
        cls.witness = cls.archive["#11#"]

    def test_speaker(self):
        self.assertEqual(self.witness["mdlid"], "EP547")
        self.assertEqual([key(MONK, s["text"]) for s in messages(self.world) if s.get("name") == MONK], ORDER)
        self.assertTrue((PROJECT / "resource/bust/npc_censor_monk/neutral.png").is_file())
        bust = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf8")
        self.assertIn('["Censor-monk"] = "npc_censor_monk"', bust)
        for casts in (load(ROOT / "tools/_speaker_voices.json"), load(ROOT / "tools/voice_recorder/cast.json")["map"]):
            self.assertEqual([s for s in casts if casts[s] == ROLE], [MONK])
        check_pack(self, 132, "fe22624ffaf7d2c8fe99ce9dbb2590a56b749c64aa80845b22b8067380c94c00", ORDER)

    def test_shelf(self):
        enter, repeat = self.witness["page"][:2]
        self.assertEqual((enter["trigger"], repeat["trigger"]), (2, 2))
        self.assertIsNone(enter["reqs"])
        line, menu = enter["cmdblock"]
        self.assertEqual(keys(line), [DENY])
        self.assertEqual(menu["cmd"], "cmd_choices")
        charm, falcon, leave = menu["cmdblocks"]
        self.assertEqual(keys(charm), [CHARM, YIELD])
        self.assertEqual((charm[0]["name"], charm[0]["emo"]), ("Kakita Rensei", "happy"))
        self.assertEqual(keys(falcon), [FALCON])
        self.assertEqual(leave, [])
        opened = [dict(lvar="G418", op="==", rvar=True)]
        for route in (charm, falcon):
            self.assertEqual(route[-1], dict(cmd="cmd_compute", lvar="G418", op="=", rvar=True))
        self.assertEqual(repeat["reqs"], opened)
        self.assertEqual(keys(repeat), [REMIND])
        self.assertEqual(self.archive["#12#"]["reqs0"], opened)
        self.assertEqual(self.archive["#12#"]["dest"], dict(mapid="M232", evid=1))

    def test_source(self):
        import gen_maps as gm
        (first, opening), (state, reminder) = gm.CENSOR
        self.assertEqual(first, None)
        self.assertEqual(state, self.witness["page"][1]["reqs"])
        self.assertEqual(keys(opening) + keys(reminder), keys(self.witness["page"][:2]))

    def test_returns(self):
        from itertools import product
        pages = self.witness["page"]
        for active, door, won, copy, played, trial, done, cleared, reserve in product((False, True), repeat=9):
            state = dict(G1321=active, G418=door, G420=won, G425=copy, G426=played, G429=trial,
                         G434=done, G1207=cleared, G1160=2 if reserve else 0)
            selected = next(p for p in reversed(pages) if all(t["op"] == "==" and state[t["lvar"]] == t["rvar"]
                                                               for t in p["reqs"] or []))
            self.assertEqual(selected["trigger"], 2)
            if active and (not door or not any((won, copy, played, trial, done, cleared))):
                self.assertIs(selected, pages[int(door)])
            else:
                prompt, = selected["cmdblock"]
                self.assertEqual((prompt["cmd"], prompt["name"], prompt["text"]),
                                 ("cmd_showmsg", "", "(The way down to the sealed stacks is behind the last shelf.)" if door else
                                  "(Kakita Rensei can ask about the forbidden shelves.)"))

    def test_generated_directions(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import gen_maps as gm

        class H:
            def __getitem__(self, point):
                return 9
        m = SimpleNamespace(mid="M508", hgt=H())
        ev = gm.Events(m)
        ev.n = 10
        with patch.dict(gm.DOOR_EV), patch.object(gm, "fill"):
            gm.doji_stacks(m, ev)
        self.assertEqual(ev.ev["#11#"]["page"][2:], self.witness["page"][2:])
        self.assertFalse(any(c["cmd"] == "cmd_camwork" for row in gm.CENSOR[0][1][1]["cmdblocks"] for c in row))
        for room in (ev.ev, self.archive):
            choice = room["#11#"]["page"][0]["cmdblock"][1]
            charm, falcon, leave = choice["cmdblocks"]
            self.assertFalse(leave)
            for branch in (charm, falcon):
                pan, speech, slide, hold, opened = branch[-5:]
                self.assertEqual(slide, gm.script("::Rokugan.openNinthShelf();"))
                self.assertEqual((pan["cmd"], pan["type"], pan["target"], pan["restore"]),
                                 ("cmd_camwork", 1, 13, 2))
                self.assertTrue(pan["wait"] and pan["fade"] > 0)
                self.assertEqual(speech["cmd"], "cmd_showmsg")
                self.assertEqual(hold["cmd"], "cmd_wait")
                self.assertEqual(opened, gm.setf("G418"))
                self.assertEqual(room["#13#"]["pos"][:2], room["#12#"]["pos"][:2])
                self.assertEqual(room["#13#"]["pos"][2]+1, room["#12#"]["pos"][2])


def native(case, check):
    answer, expected = CASES[case]
    name = "archive_monk_" + case
    shot = name + "_scene"
    if not check:
        import playbot
        with TemporaryDirectory() as td:
            probe = Path(td) / "state.sk"
            probe.write_text('printf("[ARCHIVE] %S %d %d\\n", ::rpgstage.mapid, '
                             '::rpgvar["G418"] ? 1 : 0, ::rpgvar["G419"] ? 1 : 0); flushStdOut();', encoding="utf8")
            shelf = Path(td) / "shelf.sk"
            shelf.write_text('local st=::rpgstage; printf("[PANEL] %.2f %d\\n", '
                             'st.rtMisfiled.ninth.pos.x, st.camwork.target); flushStdOut();', encoding="utf8")
            steps = ["wait 3500", "talkto 14 30", "wait 1200", "shot " + shot,
                     "wait 5500", "shot " + name + "_aisle", "wait 4500",
                     "shot " + name + "_shelf", "evalf " + str(shelf), "wait 12000",
                     "evalf " + str(shelf), "evalf " + str(probe)]
            flags = "G403,G417" + (",G418" if case == "return" else "")
            _, late = playbot.launch(name, "M508", 12, 30, steps, lead="P101", lv="41", vars_=flags,
                                     hidden=True, quiet=True, fast=False, choice=answer,
                                     extra=["hear", "clock 12"], secs=100)
            assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|BOT STUCK|Exception in thread|BOT threw |\[RT\] voice:", log)
    assert "[ARCHIVE] M508 %d 0" % int(case != "leave") in log
    panel = re.findall(r"\[PANEL\] (\d+\.\d+) (\d+)", log)
    assert len(panel) == 2 and panel[-1] == ("4.75" if case == "leave" else "6.68", "0"), panel
    if case == "falcon":
        assert panel[0] == ("4.75", "13"), panel
    for event in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall("HEAR " + event + r" (-?\d+)", log) if k in ORDER + [CHARM, FALCON]]
        assert heard == ([] if event == "CUT" else expected), (case, event, heard)
    print(case, expected, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
