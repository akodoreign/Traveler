"""Keep the story panel large enough for every shipped objective."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "_tools/rpgcobo-tool/project/plugin/rokugan"


def wrap(text, limit):
    while len(text) > limit:
        i = text.rfind(" ", 0, limit + 1)
        if i <= 0:
            raise AssertionError("unbreakable word in objective")
        yield text[:i]
        text = text[i + 1:]
    if text:
        yield text


class StoryHeight(unittest.TestCase):
    def test_all_objective_lines_are_visible(self):
        hud = (PLUGIN / "RokuganHUD.sk").read_text("utf8")
        chars = int(re.search(r"CHARS = (\d+)", hud)[1])
        cap, cut = map(int, re.search(
            r"if\( length\( story\) > (\d+)\) story = story.slice\( 0, (\d+)\);", hud
        ).groups())
        self.assertEqual(cap, cut)
        items = json.loads((ROOT / "tools/_objectives.json").read_bytes())
        self.assertIn("Council court", items[245])
        for number, item in enumerate(items, 1):
            with self.subTest(number=number):
                lines = list(wrap(item, chars))
                self.assertEqual(" ".join(lines[:cut]), item)


if __name__ == "__main__":
    unittest.main()
