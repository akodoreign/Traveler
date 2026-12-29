"""Ashimita at the Magonojo. Run --engine for the two conversations or --check for their log."""
import re
import sys
import unittest
from pathlib import Path

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, load, messages

FRIEND, HERO = "Shiba Ashimita", "Isawa Haruki"
TOLD, HISTORY, PROMPT = "436422216", "1344575681", "1055352892"
DENIAL = "1917792716"
SUPPLY = [TOLD, DENIAL, HISTORY]
AFTER = ["-1780062626", PROMPT, "-779472565"]


def tags(lines):
    return [key(m["name"], m["text"]) for m in lines]


def exchanges(maps):
    events = maps["M250"]["event"]
    if "#93#" in events:
        bank = events["#93#"]["page"][0]["cmdblock"][2:6]
        stones = events["#96#"]["page"][0]["cmdblock"]
    else:
        # Unsplit authoring layout, before the river walk.
        bank = events["#11#"]["page"][0]["cmdblock"][0]["cmdblocks"][0][5:9]
        stones = events["#13#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
    return bank, stones


class RiverFriend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = load(PROJECT / "data/map.json")

    def test_pack(self):
        check_pack(self, 104, "43b684de790b2c3c446c640093cbd14b53427bcaa857a8d0cb6cded439965541", [TOLD, HISTORY, PROMPT])
        actors = load(PROJECT / "data/player.json")
        self.assertEqual([actors[n]["name"] for n in ("P131", "P104")], [FRIEND, HERO])
        portraits = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text("utf8")
        self.assertIn('["Shiba Ashimita"] = "npc_shiba_ashimita"', portraits)
        self.assertTrue((PROJECT / "resource/bust/npc_shiba_ashimita/neutral.png").is_file())

    def test_river_and_road(self):
        bank, stones = exchanges(self.maps)
        self.assertEqual([m["name"] for m in bank[:3]], [FRIEND, HERO, FRIEND])
        self.assertEqual(tags(bank[:3]), SUPPLY)
        self.assertEqual(bank[3]["cmd"], "cmd_choices")
        keep, drop = bank[3]["cmdblocks"]
        self.assertEqual([m["num"] for m in keep if m.get("itemid") == "I165"], [1])
        self.assertIn(dict(cmd="cmd_compute", lvar="G571", op="=", rvar=True), keep)
        self.assertFalse(any(m.get("itemid") == "I165" or m.get("lvar") == "G571" for m in drop))
        self.assertEqual([m["name"] for m in stones[8:11]], [HERO, FRIEND, HERO])
        self.assertEqual(tags(stones[8:11]), AFTER)
        self.assertEqual([m["gid"] for m in stones[:8] if m["cmd"] == "cmd_battle1"], [77])
        if "#96#" in self.maps["M250"]["event"]:
            self.assertEqual(stones[11], dict(cmd="cmd_compute", lvar="G598", op="=", rvar=True))
        self.assertEqual(stones[-1]["rvar"], 43)

    def test_refusal_is_shared(self):
        road = exchanges(self.maps)[0][1]
        inn = self.maps["M282"]["event"]["#10#"]["page"][1]["cmdblock"][3]
        for m in [road, inn]:
            self.assertEqual((m["name"], m["text"], m["emo"]), (HERO, "No.", "worried"))
            self.assertEqual(key(m["name"], m["text"]), DENIAL)
        same = [m for m in messages(self.maps) if m["name"] == HERO and m["text"] == "No."]
        self.assertCountEqual(same, [road, inn])


def preview(check, stem, order, vars_, times, marker, x, z):
    shot = stem + "_scene"
    if not check:
        import playbot
        probe = str(Path(__file__).resolve().with_name(stem + ".sk"))
        _, late = playbot.launch(stem, "M250", x, z,
                                 ["wait 4100", "evalf " + probe, "wait " + str(times[0]), "shot " + shot,
                                  "wait " + str(times[1]), "vars G598"], lead="P104", party="P131", lv="10",
                                 vars_=vars_, hidden=True, quiet=True, fast=False,
                                 extra=["hear", "clock 15"], secs=100)
        assert not late
    folder = ROOT / "_art/preview/bot" / stem
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (shot + ".png")).is_file()
    assert not re.search(r"BOT evalf .* threw |AN ERROR|Exception in thread|\[RT\] voice:|BOT threw ", log)
    assert log.count(marker) == 1
    for tag in ("SAY", "END", "CUT"):
        heard = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k in order]
        assert heard == ([] if tag == "CUT" else order), (tag, heard)
    print(stem, "all", len(order), "lines completed.")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        preview(sys.argv[1] == "--check", "test_river_friend", SUPPLY + AFTER,
                "G585,G586,G590,G591,G1661,G470,G1895,G1896,G1897,G1227=371",
                (4950, 25500), "[RIVER-FRIEND] M250 finished", 100, 18)
    else:
        unittest.main()
