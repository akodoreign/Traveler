"""Run python -X utf8 -E tools/test_paper_effects.py to check the fallback-board art."""
from pathlib import Path
import unittest

from PIL import Image

from paper_effects import ACCENTS, CLUES, DEST, INKS, SIZE, atlas


class PaperTests(unittest.TestCase):
    def test_budget_and_rebuild(self):
        path = DEST / "paper_motion.png"
        with Image.open(path) as sheet:
            self.assertEqual(sheet.mode, "RGBA")
            self.assertEqual(sheet.size, (1344, 672))
            self.assertLess(sheet.width * sheet.height * 4, 4 * 1024**2)
            self.assertLess(path.stat().st_size, 650 * 1024)
            self.assertTrue(sheet.tobytes() == atlas().tobytes(), "rebuild paper_effects.py")

    def test_distinct_cells(self):
        with Image.open(DEST / "paper_motion.png") as sheet:
            seen = set()
            for row, painters in enumerate((CLUES, INKS, ACCENTS)):
                self.assertEqual(len(painters), 6)
                for i in range(6):
                    with self.subTest(row=row, i=i):
                        cell = sheet.crop((i*SIZE, row*SIZE, (i+1)*SIZE, (row+1)*SIZE))
                        l, u, r, b = cell.getchannel("A").getbbox()
                        self.assertGreaterEqual(min(l, u, SIZE-r, SIZE-b), 8)
                        self.assertGreater(min(r-l, b-u), 84)
                        self.assertFalse(cell.tobytes() in seen, "repeated cue")
                        seen.add(cell.tobytes())
            self.assertEqual(len(seen), 18)

    def test_clue_and_design_order(self):
        plugin = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/plugin/rokugan"
        source = (plugin / "RokuganCastleGames.sk").read_text(encoding="utf8")
        for section, terms in (
            ("local CASES", ("a wet umbrella", "fresh red mud", "same blue ink", "footprints in the frost",
                             "snow melting on his sandals", "the stone on the scales")),
            ("class RTInk", ("the crane's wing", "the river", "the tiger's stripe", "the coiled dragon",
                             "the burning phoenix", "Togashi's own mon")),
        ):
            indices = [source.index(term, source.index(section)) for term in terms]
            self.assertEqual(indices, sorted(indices))


if __name__ == "__main__":
    unittest.main()
