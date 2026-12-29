"""Run python -X utf8 -E tools/test_kitchen_effects.py without a game or save."""
import unittest

from PIL import Image, ImageStat

from kitchen_effects import DEST, N, ROWS, SIZE, atlas


class KitchenArtTests(unittest.TestCase):
    def test_rebuild_and_budget(self):
        path = DEST / "kitchen_motion.png"
        with Image.open(path) as sheet:
            self.assertEqual(sheet.mode, "RGBA")
            self.assertEqual(sheet.size, (1440, 2040))
            self.assertLess(sheet.width * sheet.height * 4, 12 * 1024 ** 2)
            self.assertLess(path.stat().st_size, 1600 * 1024)
            self.assertTrue(sheet.tobytes() == atlas().tobytes(), "rebuild kitchen_effects.py")

    def test_motion_and_visibility(self):
        clear = {"stir": 4, "paw": 5, "flip": 18, "slap": 8}
        poses = set()
        with Image.open(DEST / "kitchen_motion.png") as sheet:
            alpha = sheet.getchannel("A")
            for row, name in enumerate(ROWS):
                frames = set()
                for i in range(N):
                    with self.subTest(row=name, frame=i):
                        x, y = SIZE*i, SIZE*row
                        frame = alpha.crop((x, y, x+SIZE, y+SIZE))
                        bounds = frame.getbbox()
                        if i == N-1 or (name == "steam" and i == 0):
                            self.assertIsNone(bounds, "clear transition")
                            continue
                        self.assertIsNotNone(bounds)
                        self.assertGreaterEqual(min(bounds[0], bounds[1], SIZE-bounds[2], SIZE-bounds[3]), 5)
                        self.assertLess(ImageStat.Stat(frame).mean[0] / 255, .19)
                        if name == "steam":
                            self.assertLessEqual(frame.getextrema()[1], 105)
                        if name in clear:
                            c, r = SIZE//2, clear[name]
                            self.assertIsNone(frame.crop((c-r, c-r, c+r, c+r)).getbbox())
                        frames.add(frame.tobytes())
                        if i == 4:
                            poses.add(frame.tobytes())
                self.assertEqual(len(frames), N-(2 if name == "steam" else 1), name)
        self.assertEqual(len(poses), len(ROWS))


if __name__ == "__main__":
    unittest.main()
