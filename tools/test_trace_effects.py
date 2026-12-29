"""Guard targeting, stock timing and the budget for theft and investigation."""
import json
import re
import unittest

from PIL import Image, ImageStat

from trace_effects import CUES, DEST, carry, paint

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class TraceEffects(unittest.TestCase):
    def test_actions(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        rows = impact.split("local traceSkills = {", 1)[1].split("};", 1)[0]
        mapping = dict(re.findall(r'(S\d{3})="(\w+)"', rows))
        self.assertEqual(mapping, {"S004": "purse", "S125": "sleeve", "S580": "hook",
                                   "S122": "deduce", "S400": "evidence"})
        self.assertEqual(set(CUES), {*mapping.values(), "forecast", "spent", "empty",
                                     "denied", "box", "face", "cling"})
        for key in mapping:
            sk = skills[key]
            self.assertEqual(sk["cmdtgt"], 7 if key == "S400" else 1)
            self.assertEqual(sk["atkact"]["id"], "noop")
            self.assertEqual(sk["hitact"]["id"], "noop")
            if key in ("S004", "S125", "S580"):
                self.assertEqual(sk["option"][0]["opttype"], "opt_steal")
        option = (PROJECT / "src/rpg/setting/OptionTypes.sk").read_text(encoding="utf8")
        theft = option.split('key = "opt_steal"', 1)[1].split("category =", 1)[0]
        self.assertEqual(theft.count("sleep( 500)"), 2)
        self.assertEqual(theft.count("::rnd("), 1)
        self.assertLess(theft.index("battle.stoleitems"), theft.rindex("::Rokugan.theftMark"))
        code = impact.split("local traceRoot", 1)[1].split("local oathRoot", 1)[0]
        self.assertNotIn("::rnd(", code)
        self.assertNotIn("this.roll(", code)
        self.assertEqual(re.findall(r"sleep\( (\d+) \)", code), ["8"])  # flight worker only

    def test_budget(self):
        raw, packed = 0, 0
        for name, (_, ms, width, frames, size) in CUES.items():
            with self.subTest(name=name):
                data = (DEST / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/trace/{name}.webp"', data)
                self.assertIn(f'"w":{width/2},"h":{width/2}', data)
                self.assertIn(f'"frame":[0,{frames}]', data)
                self.assertIn(f'life = {ms}, life_spr = 0', data)
                self.assertIn("num = 1\n", data)
                self.assertIn("localcoord = true", data)
                self.assertIn("blend = 1\n", data)
                self.assertLess(ms, 750 if name in ("deduce", "evidence", "forecast") else 500)
                image = DEST / f"{name}.webp"
                packed += image.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (frames*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    raw += strip.width * strip.height * 4
        self.assertLess(raw, 11*1024**2)
        self.assertLess(packed, 850*1024)

    def test_motion(self):
        for name, (draw, _, _, frames, size) in CUES.items():
            with self.subTest(name=name), Image.open(DEST / f"{name}.webp") as strip:
                motion = set()
                for i in range(frames):
                    cell = strip.getchannel("A").crop((size*i, 0, size*(i+1), size))
                    expected = paint(name, (i+.5)/frames, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), expected.tobytes(), f"regenerate {name} frame {i}")
                    box = cell.getbbox()
                    if not box:
                        continue
                    motion.add(cell.tobytes())
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 0)
                    self.assertLess(ImageStat.Stat(cell).mean[0], .16*255)
                    if draw != carry:
                        center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                        self.assertLess(ImageStat.Stat(center).mean[0], .16*255)
                self.assertGreaterEqual(len(motion), frames-1)
                self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
