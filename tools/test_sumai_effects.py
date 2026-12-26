"""Run python -X utf8 -E tools/test_sumai_effects.py without a game or save."""
import unittest

from PIL import Image, ImageStat

from sumai_effects import DEST, HEIGHTS, N, ROWS, WIDTH, atlas


class SumaiArtTests(unittest.TestCase):
    def test_budget_and_rebuild(self):
        path = DEST / "sumai_motion.png"
        with Image.open(path) as sheet:
            self.assertEqual(sheet.mode, "RGBA")
            self.assertEqual(sheet.size, (2040, 1528))
            self.assertLess(sheet.width * sheet.height * 4, 12 * 1024**2)
            self.assertLess(path.stat().st_size, 1250 * 1024)
            self.assertTrue(sheet.tobytes() == atlas().tobytes(), "rebuild sumai_effects.py")

    def test_visible_motion(self):
        with Image.open(DEST / "sumai_motion.png") as sheet:
            alpha = sheet.getchannel("A")
            seen = set()
            for row, paint in enumerate(ROWS):
                for i in range(N):
                    with self.subTest(cue=paint.__name__, frame=i):
                        x, y, h = i*WIDTH, sum(HEIGHTS[:row]), HEIGHTS[row]
                        frame = alpha.crop((x, y, x+WIDTH, y+h))
                        bounds = frame.getbbox()
                        if i == N-1:
                            self.assertIsNone(bounds)
                            continue
                        self.assertIsNotNone(bounds)
                        self.assertGreaterEqual(min(bounds[0],bounds[1],WIDTH-bounds[2],h-bounds[3]), 5)
                        self.assertLess(ImageStat.Stat(frame).mean[0], 32)
                        self.assertLess(ImageStat.Stat(frame.crop((WIDTH*.42,h*.42,WIDTH*.58,h*.58))).mean[0], 145)
                        if paint.__name__ == "drum":
                            self.assertIsNone(frame.crop((WIDTH*.39,h*.39,WIDTH*.61,h*.61)).getbbox(), "drum crest remains clear")
                        self.assertFalse(frame.tobytes() in seen, "motion repeated a cell")
                        seen.add(frame.tobytes())
            self.assertEqual(len(seen), 117)


if __name__ == "__main__":
    unittest.main()
