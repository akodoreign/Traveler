"""Validate condition cues, atlas boundaries, fade, coverage and GPU bounds.

Run python -X utf8 -E tools/test_condition_effects.py and the companion
tools/test_condition_effects.sk probe in a temporary M001 group 3 battle.
"""
import json
import re
import unittest

from PIL import Image, ImageStat

from condition_effects import CUES, FOLDER, FRAMES, MS, SIZE

PROJECT = FOLDER.parents[3]


class ConditionSheets(unittest.TestCase):
    def test_routing(self):
        conditions = json.loads((PROJECT / "data/cond.json").read_text(encoding="utf8"))
        starts = {k:v["efx_start"] for k,v in conditions.items()
                  if k.startswith("K") and v.get("efx_start")}
        code = (PROJECT / "plugin/rokugan/RokuganImpact.sk").read_text(encoding="utf8")
        routes = re.findall(r'(K\d\d\d)=\["(FX\d\d\d)","(torso|brow|head|ground)"\]', code)
        self.assertEqual(len(routes), len(starts))
        self.assertEqual({k:fx for k,fx,_ in routes}, starts)
        self.assertEqual(set(starts), set(CUES))
        for suffix in (".ptd", ".webp"):
            self.assertEqual({p.stem for p in FOLDER.glob("*"+suffix)}, set(starts))

    def test_frames_and_budget(self):
        total = 0
        self.assertLess(MS, 500)  # The native icon owns the next animation.
        for key, (_, width) in CUES.items():
            with self.subTest(key=key):
                source = (FOLDER / f"{key}.ptd").read_text(encoding="utf8")
                self.assertEqual(source.count("with ParticleGroupData()"), 1)
                for item in [f'"/resource/efx/rt/status/{key}.webp"', f"life = {MS}, life_spr = 0",
                             f'"w":{width/2},"h":{width/2}', f'"frame":[0,{FRAMES}]', "num = 1\n",
                             "aimtype = 0", "blend = 1\n", "overlay = 0.0"]:
                    self.assertIn(item, source)
                with Image.open(FOLDER / f"{key}.webp") as image:
                    total += image.width * image.height * 4
                    self.assertEqual(image.size, (SIZE*FRAMES, SIZE))
                    self.assertLessEqual(image.width, 2048)
                    alpha = image.getchannel("A")
                    areas = []
                    for i in range(FRAMES):
                        frame = alpha.crop((i*SIZE, 0, (i+1)*SIZE, SIZE))
                        box = frame.getbbox()
                        if box:
                            margin = min(box[0], box[1], SIZE-box[2], SIZE-box[3])
                            self.assertGreaterEqual(margin, 2, (i,box))
                        areas.append(ImageStat.Stat(frame).mean[0]/255)
                        # Keep a compact cue legible without filling the target.
                        center = frame.crop((39,39,73,73))
                        self.assertLess(ImageStat.Stat(center).mean[0]/255, .81, i)
                    peak = max(areas)
                    self.assertTrue(.05 < peak < .24, peak)
                    self.assertLess(areas[0], .14*peak)
                    self.assertEqual(areas[-1], 0.)
                    self.assertGreater(max(areas[2:10]), .85*peak)
        self.assertLess(total, 16*1024*1024)


if __name__ == "__main__":
    unittest.main()
