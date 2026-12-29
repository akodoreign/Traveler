"""Verify the whole M963 seamstress page including decline and immediate hand-in."""
import json
from pathlib import Path
import unittest

import seamstresses
from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "_tools/rpgcobo-tool/project"
NAME = "Old Ito"


def spoken(node):
    if isinstance(node, list):
        for child in node:
            yield from spoken(child)
    elif isinstance(node, dict):
        if node.get("cmd") == "cmd_showmsg" and node.get("name"):
            yield node
        for child in node.values():
            yield from spoken(child)


class MountainHem(unittest.TestCase):
    def test_identity_and_dialogue(self):
        import gen_maps
        who, = [r for r in seamstresses.PEOPLE if r["name"] == NAME]
        self.assertEqual((who["map"], who["mdl"], who["bust"]), ("M963", "EP462", "npc_old_woman"))
        cast = json.loads((ROOT/"tools/_speaker_voices.json").read_bytes())
        self.assertEqual(cast[NAME], "old_ito")
        self.assertNotEqual(cast[NAME], cast["Charcoal-burner"])
        event = json.loads((P/"data/map.json").read_bytes())["M963"]["event"]["#6#"]
        made = list(spoken(seamstresses.page(gen_maps, who)))
        actual = list(spoken(event))
        self.assertEqual([(c["name"], c["text"]) for c in made], [(c["name"], c["text"]) for c in actual])
        rows = [c for c in actual if c["name"] == NAME]
        self.assertEqual(len(rows), 14)
        self.assertEqual(len({c["text"] for c in rows}), 12)
        emotions = json.loads((ROOT/"tools/bust_emotions.json").read_bytes())
        voice = P/"resource/voice_en"
        table = json.loads((voice/"index.json").read_bytes())["lines"]
        for c in rows:
            self.assertEqual(c["emo"], emotions[NAME + "\t" + c["text"]])
            n, start, size = table[key(NAME, c["text"])]
            with (voice / f"voice{n:02}.pak").open("rb") as f:
                f.seek(start)
                clip = f.read(size)
            self.assertTrue(clip.startswith(b"OggS") and len(clip) == size)
        reply, = [c for c in actual if c["name"] != NAME]
        self.assertEqual(key(reply["name"], reply["text"]), "1728728387")
        self.assertIn("1728728387", table)

    def test_ingredients(self):
        ingredients = seamstresses.QUESTS["pilgrim"][1]
        self.assertEqual([(row[1], row[2]) for row in ingredients], [("I315", 2), ("I586", 1), ("I271", 2)])


if __name__ == "__main__":
    unittest.main()
