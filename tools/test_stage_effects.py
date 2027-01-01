"""Run python -X utf8 -E tools/test_stage_effects.py without launching the game."""
from itertools import accumulate
from pathlib import Path
import unittest

from PIL import Image, ImageStat

from build_dance_art import OUT, streamer
from stage_effects import DEST, HEIGHTS, N, ROWS, W, atlas, petal


class StageArtTests(unittest.TestCase):
    def test_streamer_sheet(self):
        with Image.open(OUT / "streamer.png") as sheet:
            self.assertEqual(sheet.mode, "RGBA")
            self.assertEqual(sheet.size, (16 * 64, 64))
            self.assertEqual(sheet.tobytes(), streamer().tobytes())
            frames = set()
            for k in range(16):
                alpha = sheet.crop((k*64, 0, (k+1)*64, 64)).getchannel("A")
                l, u, r, b = alpha.getbbox()
                self.assertGreaterEqual(min(l, u, 64-r, 64-b), 2)
                self.assertLess(ImageStat.Stat(alpha).mean[0], 32)
                frames.add(alpha.tobytes())
            self.assertEqual(len(frames), 16)

    def test_budget_and_rebuild(self):
        path = DEST / "stage_motion.png"
        with Image.open(path) as sheet:
            self.assertEqual(sheet.mode, "RGBA")
            self.assertEqual(sheet.size, (1500, 2030))
            self.assertLess(sheet.width * sheet.height * 4, 12 * 1024**2)
            self.assertLess(path.stat().st_size, 1200 * 1024)
            self.assertTrue(sheet.tobytes() == atlas().tobytes(), "rebuild stage_effects.py")

    def test_matching_rows(self):
        plugin = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/plugin/rokugan"
        source = (plugin / "RokuganStageEffects.sk").read_text(encoding="utf8")
        self.assertIn("local edges = " + str([0, *accumulate(HEIGHTS)]), source)
        self.assertEqual(len(HEIGHTS), len(ROWS))
        self.assertEqual((N, W), (10, 150))
        self.assertEqual(HEIGHTS[-1], 86)
        for i, paint in enumerate(ROWS[:-1]):
            name = "perfect" if i == 0 else paint.__name__
            self.assertRegex(source, rf"\b{name} = {i}\b")

    def test_motion_and_clear_centers(self):
        with Image.open(DEST / "stage_motion.png") as sheet:
            alpha = sheet.getchannel("A")
            seen = set()
            for row, paint in enumerate(ROWS):
                y, h = sum(HEIGHTS[:row]), HEIGHTS[row]
                w = h if paint is petal else W
                for i in range(8 if paint is petal else N):
                    with self.subTest(cue=paint.__name__, frame=i):
                        frame = alpha.crop((i*w, y, (i+1)*w, y+h))
                        bounds = frame.getbbox()
                        if i == N-1:
                            self.assertIsNone(bounds)
                            continue
                        self.assertIsNotNone(bounds)
                        l, u, r, b = bounds
                        self.assertGreaterEqual(min(l, u, w-r, h-b), 5)
                        if paint is not petal:
                            self.assertLess(ImageStat.Stat(frame).mean[0], 34)
                            center = frame.crop((w*.42, h*.42, w*.58, h*.58))
                            self.assertLess(ImageStat.Stat(center).mean[0], 73)
                        if row < 3:
                            key = frame.crop((w*.32, h*.32, w*.68, h*.68))
                            self.assertIsNone(key.getbbox(), "keep the arrow and face buttons clear")
                        self.assertFalse(frame.tobytes() in seen, "motion repeated a cell")
                        seen.add(frame.tobytes())
            self.assertEqual(len(seen), 152)


if __name__ == "__main__":
    unittest.main()
