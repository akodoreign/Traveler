"""Run with python -X utf8 -E tools/test_mask_effects.py, no game or save required."""
import json
import unittest
from PIL import Image, ImageStat

from mask_effects import DEST, GESTURES, PAINTS, paint


class MaskArtTests(unittest.TestCase):
    def test_materials_and_budget(self):
        source = json.loads((DEST.parents[1]/"sadane/sadane.json").read_bytes())
        types = {m["type"].lower() for m in source["masks"].values()}
        self.assertEqual(types, set(PAINTS))
        self.assertEqual(len(GESTURES), 12)
        disk = decoded = 0
        for name in [*PAINTS, "stage"]:
            p = DEST / f"duel_move_{name}.png"
            disk += p.stat().st_size
            with Image.open(p) as sheet:
                self.assertEqual(sheet.mode, "RGBA")
                self.assertEqual(sheet.size, (1344, 1344) if name == "stage" else (640, 640))
                decoded += sheet.width * sheet.height * 4
        self.assertLess(decoded, 18 * 1024 ** 2)  # If every mask is used in a session.
        self.assertLess(disk, 3 * 1024 ** 2)

    def test_animation(self):
        for name in [*PAINTS, "stage"]:
            with self.subTest(name=name), Image.open(DEST / f"duel_move_{name}.png") as sheet:
                self.assertTrue(sheet.tobytes() == paint(name).tobytes(), "rebuild mask_effects.py")
                stage = name == "stage"
                n = 12 if stage else 5
                w = sheet.width // n
                alpha = sheet.getchannel("A")
                previous = None
                for i in range(n*n):
                    x, y = i % n * w, i // n * w
                    frame = alpha.crop((x, y, x+w, y+w))
                    gesture = GESTURES[i//12] if stage else ""
                    last = (i%n == n-1 and gesture != "drain") if stage else i == 24
                    box = frame.getbbox()
                    if last:
                        self.assertIsNone(box, i)
                        continue
                    self.assertIsNotNone(box, i)
                    self.assertGreaterEqual(min(box[0], box[1], w-box[2], w-box[3]), 2, i)
                    self.assertLess(ImageStat.Stat(frame).mean[0]/255, .20, i)
                    # The mask's eyes remain visible through every on-mask cue.
                    if (stage and gesture not in ("drain", "miss", "fall")) or (not stage and i >= 10):
                        p = w // 2
                        self.assertIsNone(frame.crop((p-10, p-10, p+10, p+10)).getbbox(), i)
                    pixels = frame.tobytes()
                    self.assertTrue(pixels != previous, i)
                    previous = pixels


if __name__ == "__main__":
    unittest.main()
