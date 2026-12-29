"""Run python -X utf8 -E tools/test_table_effects.py without opening the game."""
import unittest

from PIL import Image, ImageStat

from table_effects import DEST, N, ROWS, SIZE, atlas


class TableArtTests(unittest.TestCase):
    def test_build_and_budget(self):
        path = DEST / "table_motion.png"
        with Image.open(path) as sheet:
            self.assertEqual(sheet.mode, "RGBA")
            self.assertEqual(sheet.size, (1344, 2016))
            self.assertLess(sheet.width * sheet.height * 4, 11 * 1024 ** 2)
            self.assertLess(path.stat().st_size, 1700 * 1024)
            self.assertTrue(sheet.tobytes() == atlas().tobytes(), "rebuild table_effects.py")

    def test_motion_and_padding(self):
        with Image.open(DEST / "table_motion.png") as sheet:
            alpha = sheet.getchannel("A")
            poses = set()
            for row, name in enumerate(ROWS):
                frames = set()
                for i in range(N):
                    with self.subTest(row=name, frame=i):
                        x, y = SIZE * i, SIZE * row
                        frame = alpha.crop((x, y, x+SIZE, y+SIZE))
                        bounds = frame.getbbox()
                        if i == N-1:
                            self.assertIsNone(bounds, "transparent exit")
                            continue
                        self.assertIsNotNone(bounds)
                        self.assertGreaterEqual(min(bounds[0], bounds[1], SIZE-bounds[2], SIZE-bounds[3]), 5)
                        limit = .23 if name == "seal" else .15
                        self.assertLess(ImageStat.Stat(frame).mean[0] / 255, limit)
                        frames.add(frame.tobytes())
                        if i == 4:
                            poses.add(frame.tobytes())
                self.assertEqual(len(frames), N-1, name)
            self.assertEqual(len(poses), len(ROWS))

    def test_readable_targets(self):
        with Image.open(DEST / "table_motion.png") as sheet:
            alpha = sheet.getchannel("A")
            for row, name in enumerate(ROWS):
                if name in ("match", "mismatch", "wet", "spill", "seal"):
                    continue
                # Inscribed clear squares over card faces, clues, stones and rings.
                r = 22 if name == "turn" else 10 if name in ("evidence", "doubt") else 8
                for i in range(N):
                    with self.subTest(row=name, frame=i):
                        x, y = SIZE*i + SIZE//2, SIZE*row + SIZE//2
                        self.assertIsNone(alpha.crop((x-r, y-r, x+r, y+r)).getbbox())


if __name__ == "__main__":
    unittest.main()
