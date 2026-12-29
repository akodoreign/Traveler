"""Kakita Rensei can enter the stacks without the monk ever warning him."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from test_archive_monk import CASES as MONK, CHARM, REMIND, keys
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load

PAPER = "380206762"
OLD = "2090652699"
REPLY = "2047988252"
ORDER = [CHARM, REPLY]
CASES = ("charm", "falcon", "charm_return", "falcon_return")


class SealedStacks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.stacks = cls.world["M232"]["event"]
        cls.scene = cls.stacks["#6#"]["page"][0]
        cls.guard, = cls.scene["cmdblock"]
        cls.turns, = cls.guard["cmdblocks"]

    def test_reply_and_battle(self):
        unopened = [dict(lvar="G419", op="==", rvar=False)]
        self.assertEqual((self.scene["trigger"], self.guard["reqs"]), (5, unopened))
        for number in (3, 4, 5):
            self.assertEqual(self.stacks[f"#{number}#"]["reqs0"], unopened)
        import archive_quest as q
        stir, _, paper, _, _, captain, speech, _, battle, outcome, last = self.turns
        self.assertIn('paperFold("stir")',stir["code"])
        self.assertEqual(captain, q.CAPTAIN)
        self.assertEqual(speech["reqs"], [q.flag("W")])
        response, = speech["cmdblocks"][0]
        self.assertEqual(speech["cmdblocks"][1], [])
        self.assertEqual(outcome["reqs"], [q.flag("RESULT", 1)])
        self.assertEqual(outcome["cmdblocks"][0], [])
        leave = outcome["cmdblocks"][1]
        self.assertIn('paperFold("retreat")',leave[0]["code"])
        self.assertEqual(leave[-1]["cmd"],"cmd_ret")
        self.assertEqual(last, q.setv("G419"))
        self.assertEqual(self.turns.count(last),1)
        self.assertEqual(keys(self.turns), [PAPER, REPLY])
        self.assertEqual(response["text"], "The library's guarding itself. Of course it is.")
        self.assertEqual((response["name"], response["emo"], response["act"], response["rtfx"]),
                         ("Kakita Rensei", "surprised", "surprise", "860e1840eabe"))
        self.assertEqual((battle["cmd"], battle["mapid"], battle["gid"]), ("cmd_battle1", "M001", 45))
        self.assertEqual([e["id"] for e in self.world["M001"]["encount"][45]["enemies"]], ["E342"] * 4)

    def test_both_discoveries(self):
        monk = self.world["M508"]["event"]["#11#"]["page"]
        opening, menu = monk[0]["cmdblock"]
        for case in CASES:
            answer, expected = MONK[case.split("_")[0]]
            branch = menu["cmdblocks"][int(answer)]
            self.assertEqual(branch[-1], dict(cmd="cmd_compute", lvar="G418", op="=", rvar=True))
            repeat = case.endswith("_return")
            prompt = monk[1]["cmdblock"] if repeat else []
            self.assertEqual(keys([opening, branch, prompt, self.turns]),
                             expected + ([REMIND] if repeat else []) + [PAPER, REPLY])

    def test_source_and_existing_map(self):
        import gen_maps as gm
        import apply_dialog_fixes as fixes
        # Exercise the real insertion on a new build, the previous export, and another pass.
        strip = [fx for fx in fixes.FIXES if fx[1] == "M232"]
        self.assertEqual([fx[0] for fx in strip], ["after", "set"])
        import archive_quest as q
        base = self.turns
        original = deepcopy([base[-1],base[2],base[6]["cmdblocks"][0][0],base[8],base[-1]])
        original[2]["text"] = strip[1][2]
        self.assertEqual(keys(original), [PAPER, OLD])
        with TemporaryDirectory() as folder, patch.object(fixes, "DATA", folder), \
                patch.object(fixes, "FIXES", strip), patch.object(sys, "argv", ["fix"]), \
                patch.object(sys, "stdout"), patch("builtins.print"):
            file = Path(folder) / "map.json"
            fresh = [base[-1], *gm.S02_SPIRITS]
            for commands in (fresh, original, self.turns):
                page = deepcopy(self.scene)
                page["cmdblock"][0]["cmdblocks"][0] = commands
                maps = {"M232": {"event": {"#6#": {"page": [page]}}}}
                q.spirits(maps["M232"]["event"])
                file.write_text(json.dumps(maps), "utf8")
                fixes.main()
                self.assertEqual(load(file)["M232"]["event"]["#6#"]["page"][0], self.scene)

    def test_recordings(self):
        check_pack(self, 133, "aa8a8386bb3b896bc2f4316e1e57e28e6f692480e1d9717dd0ddf87ec81b7845", ORDER)
        ix = load(VO / "index.json")["lines"]
        self.assertEqual(ix[OLD], [5, 28308827, 29140])
        speech = load(PROJECT / "resource/native_human/expressions/trav_rensei_speech.json")
        for k, frames, digest in [
            (CHARM, 150, "0ddb803d0ce2b5c812b36b9903145ef038c48c94d5f45c10208f27a91ba8298c"),
            (REPLY, 96, "155a53a18951c40452bc2617cb4430618c1305c338562c79525c99efd7c4264a"),
            (OLD, 105, "71fe5c6e5e71c94fce66bbb3360bfb48f2bcc51d4981b061ab8766b8b7dd4a8c"),
        ]:
            self.assertEqual(len(speech[k]), frames)
            self.assertEqual(sha256(speech[k].encode()).hexdigest(), digest)
        blob = (VO / "voice133.pak").read_bytes()
        for k in ORDER:
            _, begin, size = ix[k]
            vorbis = blob[begin:begin + size]
            last = vorbis.rindex(b"OggS")
            frames = int.from_bytes(vorbis[last + 6:last + 14], "little")
            self.assertEqual((frames + 959) // 960, len(speech[k]))


def native(case, check):
    answer, first = MONK[case.split("_")[0]]
    again = case.endswith("_return")
    expected = first + ([REMIND] if again else []) + [PAPER, REPLY]
    name = "sealed_stacks_" + case
    shot = name + "_scene"
    if not check:
        import playbot
        steps = ["wait 3500", "talkto 14 30", "wait 1200", "shot " + shot, "wait 19000"]
        if again:
            steps.extend(["talkto 14 30", "wait 10400"])
        # The arrival itself runs #6. Control only returns to the bot in the battle.
        steps.extend(["warp M232 18 15", "wait 5300"])
        _, late = playbot.launch(name, "M508", 12, 30, steps, lead="P101", lv="41", vars_="G403,G417",
                                 hidden=True, fast=False, choice=answer, quiet=True,
                                 extra=["hear", "clock 12"], secs=135)
        assert not late
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (shot + ".png")).is_file()
    assert not re.search(r"BOT NOT reached|AN ERROR|BOT STUCK|Exception in thread|BOT threw |\[RT\] voice:", log)
    assert log.count("BOT MAP M831 ") == 1
    arrival = log.index("BOT MAP M232 ")
    battle = log.index("BOT MAP M831 ")
    assert log.index("HEAR END " + first[-1]) < arrival < log.index("HEAR END " + REPLY) < battle
    assert re.search(r"BOT battle shot \d+ M831: Paper-spirit(?:, Paper-spirit){3}(?:\r?\n|$)", log)
    for event in ("SAY", "END", "CUT"):
        relevant = {k for _, lines in MONK.values() for k in lines} | {PAPER, REPLY, OLD}
        got = [k for k in re.findall("HEAR " + event + r" (-?\d+)", log) if k in relevant]
        assert got == ([] if event == "CUT" else expected), (event, got, expected)
    print(name, expected, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or CASES:
            native(case, sys.argv[1] == "--check")
    else:
        unittest.main()
