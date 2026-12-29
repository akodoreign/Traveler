"""Check the installed contact sheets and their native particle definitions.

Run python -X utf8 -E tools/test_ink_effects.py. The companion .sk test is
a bot fixture for an actual M001 group 3 battle, never a saved game.
"""
import re
import unittest

from PIL import Image, ImageStat

from ink_effects import CONTACT, HITS, LIT


class ContactSheets(unittest.TestCase):
    def test_contact_bank(self):
        total = 0
        for name, (ms, width, frames, size) in HITS.items():
            with self.subTest(name=name):
                ptd = (CONTACT / f"{name}.ptd").read_text(encoding="utf8")
                count = 1 + (name in LIT)
                self.assertEqual(ptd.count("with ParticleGroupData()"), count)
                self.assertEqual(ptd.count(f'"/resource/efx/rt/contact/{name}.webp"'), count)
                self.assertEqual(ptd.count(f"life = {ms}, life_spr = 0"), count)
                self.assertEqual(ptd.count("num = 1\n"), count)
                self.assertEqual(ptd.count(f'"w":{width/2},"h":{width/2}'), count)
                self.assertEqual(ptd.count("aimtype = 0"), count)
                self.assertEqual(re.findall(r'"frame":\[0,(\d+)\]', ptd),
                                 [str(frames)] * count if frames > 1 else [])
                with Image.open(CONTACT / f"{name}.webp") as image:
                    self.assertEqual(image.size, (size*frames, size))
                    self.assertLessEqual(image.width, 4096)
                    total += image.width*image.height*4
                    alpha = image.getchannel("A")
                    areas = []
                    for i in range(frames):
                        frame = alpha.crop((i*size, 0, (i+1)*size, size))
                        box = frame.getbbox()
                        if box:
                            self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 0, (i, box))
                        areas.append(ImageStat.Stat(frame).sum[0] / (255*size*size))
                    self.assertGreater(max(areas), .01)
                    self.assertLess(max(areas), .16)
                    if frames > 1:
                        self.assertLess(areas[-1], .01*max(areas))
        self.assertLess(total, 26*1024*1024)


if __name__ == "__main__":
    unittest.main()
