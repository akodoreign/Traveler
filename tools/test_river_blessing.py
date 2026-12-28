"""Keep the shrine keeper's answer and Haruki's aftermath in the same voice."""
import sys
import unittest

from pack_voices import key
from test_frost_voices import check_pack
from test_nezumi_guards import PROJECT, ROOT, VO, load, messages
from test_river_friend import AFTER, FRIEND, HERO, exchanges, preview, tags

BLESS = ["570834580", "-32977488", "-1712105688"]
PLEDGE = "I will. First, I have to find what got out."
GHOST = "Shrine-keeper's Ghost"


class RiverBlessing(unittest.TestCase):
    def test_pack(self):
        check_pack(self, 106, "7140d5e1872a02e4bc7b26f608d658620e603e0b982f4ca42ec6f5de5599eb40", [BLESS[0], BLESS[2], AFTER[0], AFTER[2]])
        index = load(VO / "index.json")["lines"]
        self.assertIn("-363622458", index)
        self.assertNotEqual(index["-363622458"], index[BLESS[2]])

    def test_source(self):
        story = ROOT / "docs/story/production/phoenix-ch1.md"
        self.assertEqual(story.read_text("utf8").splitlines().count("HARUKI: " + PLEDGE), 1)
        moods = load(ROOT / "tools/bust_emotions.json")
        self.assertEqual(moods[HERO + "\t" + PLEDGE], "determined")
        fixes = (ROOT / "tools/apply_dialog_fixes.py").read_text("utf8")
        self.assertIn(f'("dir", "M250", "{HERO}|{PLEDGE}", {{"emo": "determined", "act": "nod"}})', fixes)
        self.assertEqual(key(HERO, PLEDGE), BLESS[2])

    def test_bless_and_fight(self):
        maps = load(PROJECT / "data/map.json")
        events = maps["M250"]["event"]
        _, stones = exchanges(maps)
        if "#95#" in events:
            self.assertEqual(events["#95#"]["mdlid"], "EP616")
            page = events["#95#"]["page"][1]
            choice = page["cmdblock"][4]
            block = choice["cmdblocks"][0]
            lines = block[2:5]
            self.assertEqual([(m["lvar"], m["rvar"]) for m in block if m["cmd"] == "cmd_compute"],
                             [("G589", True), ("G1899", True), ("G1227", 373)])
            self.assertEqual(stones[5]["gid"], 77)
        else:
            choice = stones[4]
            block = choice["cmdblocks"][0]
            lines = block[1:4]
            self.assertEqual(block[0]["lvar"], "G589")
        self.assertEqual((choice["cmd"], len(choice["cmdblocks"])), ("cmd_choices", 1))
        self.assertEqual(tags(lines), BLESS)
        self.assertEqual([(m["name"], m.get("emo")) for m in lines],
                         [(HERO, "neutral"), (GHOST, None), (HERO, "determined")])
        self.assertEqual((lines[2]["text"], lines[2]["act"]), (PLEDGE, "nod"))
        self.assertEqual(tags(stones[8:11]), AFTER)
        self.assertEqual([(m["name"], m.get("emo")) for m in stones[8:11]],
                         [(HERO, "neutral"), (FRIEND, None), (HERO, "sad")])
        self.assertEqual([m for m in messages(maps) if m["text"] == PLEDGE], [lines[2]])


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        preview(sys.argv[1] == "--check", "test_river_blessing", BLESS + AFTER,
                "G585,G586,G590,G591,G1661,G470,G597,G1898,G1227=372",
                (8650, 29800), "[RIVER-BLESSING] M250 finished", 75, 20)
    else:
        unittest.main()
