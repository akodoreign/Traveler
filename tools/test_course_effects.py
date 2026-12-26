"""python -X utf8 -E tools/test_course_effects.py (no field or save required)."""
import unittest

from PIL import Image, ImageStat

from course_effects import DEST, N, ROWS, SIZE, atlas, trace


class CourseArtTests(unittest.TestCase):
    def test_build_and_budget(self):
        disk = decoded = 0
        for name, size, paint in (("motion", 1728, atlas), ("trace", 128, trace)):
            path = DEST / f"course_{name}.png"
            with self.subTest(name=name), Image.open(path) as sheet:
                disk += path.stat().st_size
                decoded += sheet.width * sheet.height * 4
                self.assertEqual(sheet.mode, "RGBA")
                self.assertEqual(sheet.size, (size, size))
                self.assertTrue(sheet.tobytes() == paint().tobytes(), "rebuild course_effects.py")
        self.assertLess(decoded, 12 * 1024 ** 2)
        self.assertLess(disk, 1536 * 1024)

    def test_cells(self):
        with Image.open(DEST / "course_motion.png") as sheet:
            alpha = sheet.getchannel("A")
            motions = set()
            for row, name in enumerate(ROWS):
                previous = None
                for i in range(N):
                    with self.subTest(row=name, frame=i):
                        x, y = SIZE * i, SIZE * row
                        f = alpha.crop((x, y, x+SIZE, y+SIZE))
                        box = f.getbbox()
                        if i == N - 1:
                            self.assertIsNone(box, "final cell must be transparent")
                            continue
                        self.assertIsNotNone(box)
                        self.assertGreaterEqual(min(box[0], box[1], SIZE-box[2], SIZE-box[3]), 7)
                        self.assertLess(ImageStat.Stat(f).mean[0] / 255, 0.15)
                        if name in ("bull", "straw", "goblin", "lantern", "crow", "board", "release"):
                            c = SIZE // 2
                            self.assertIsNone(f.crop((c-11, c-11, c+11, c+11)).getbbox())
                        pixels = f.tobytes()
                        self.assertTrue(previous != pixels, "repeated frame")
                        previous = pixels
                        if i == 4:
                            motions.add(pixels)
            self.assertEqual(len(motions), len(ROWS))

    def test_arrow_stroke_margin(self):
        with Image.open(DEST / "course_trace.png") as trace_sheet:
            alpha = trace_sheet.getchannel("A")
            left, top, right, bottom = alpha.getbbox()
            # Transparent edges remain clear when rotated into portrait or diagonal flight.
            self.assertGreaterEqual(min(left, top, 128-right, 128-bottom), 4)
            self.assertLess(bottom-top, 55)
            self.assertGreater(right-left, 84)


if __name__ == "__main__":
    unittest.main()
