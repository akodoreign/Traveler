"""Regress the Empress's four calls, fan outcomes and small-particle budget."""
import json
import re
import unittest

from PIL import Image, ImageStat

from oath_effects import CUES, DEST, paint

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class OathEffects(unittest.TestCase):
    def test_commands_and_messages(self):
        data = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        src = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        rows = src.split("local oathSkills = {", 1)[1].split("};", 1)[0]
        names = dict(re.findall(r'(S\d{3})="(\w+)"', rows))
        self.assertEqual(names, {k: data[k]["rt_exploit"] for k in ("S635", "S636", "S637", "S638")})
        self.assertEqual(set(CUES), {*names.values(), "slip", "flight"})
        hazard = (PLUGIN / "RokuganHazard.sk").read_text(encoding="utf8")
        speech = hazard.split("::Rokugan._rt_pre_exploit", 1)[1].split('log( "exploit', 1)[0]
        labels = set(re.findall(r'(?:(?:this\.bark\( "\w+",)|this\.pop\() \w+, "([^"]+)"', speech))
        self.assertEqual(len(labels), 10)
        layout = src.split("local oathRows = {", 1)[1].split("};", 1)[0]
        self.assertEqual(set(re.findall(r'\["([^"]+)"\]', layout)), labels | {"SUKI!"})
        self.assertLess(speech.index("f.skip++"), speech.index("this.oathMark("))
        self.assertLess(speech.index("this.breakEnemy("), speech.index("this.oathMark("))

    def test_native_budget(self):
        raw = 0
        for k, (_, ms, width, frames, size) in CUES.items():
            with self.subTest(name=k):
                data = (DEST / f"{k}.ptd").read_text(encoding="utf8")
                self.assertEqual(data.count("with ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/oath/{k}.webp"', data)
                self.assertIn(f'"w":{width/2},"h":{width/2}', data)
                self.assertIn(f'"frame":[0,{frames}]', data)
                self.assertIn(f'life = {ms}, life_spr = 0', data)
                self.assertIn("num = 1\n", data)
                self.assertIn("localcoord = true", data)
                self.assertIn("blend = 1\n", data)
                self.assertLess(ms, 800)
                with Image.open(DEST / f"{k}.webp") as image:
                    self.assertEqual(image.size, (frames*size, size))
                    self.assertLessEqual(image.width, 2048)
                    raw += image.width * image.height * 4
        self.assertLess(raw, 6 * 1024 ** 2)

    def test_motion_and_clear_center(self):
        for name, (_, _, _, frames, size) in CUES.items():
            with self.subTest(name=name), Image.open(DEST / f"{name}.webp") as image:
                motion = set()
                for i in range(frames):
                    cell = image.getchannel("A").crop((size*i, 0, size*(i+1), size))
                    expected = paint(name, (i+.5)/frames, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), expected.tobytes(), f"regenerate {name} frame {i}")
                    box = cell.getbbox()
                    if not box:
                        continue
                    motion.add(cell.tobytes())
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 0)
                    self.assertLess(ImageStat.Stat(cell).mean[0], .16*255)
                    if name not in ("stone", "flight"):
                        center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                        self.assertLess(ImageStat.Stat(center).mean[0], .17*255)
                self.assertGreaterEqual(len(motion), frames-1)
                self.assertEqual(bool(cell.getbbox()), name == "flight")


if __name__ == "__main__":
    unittest.main()
