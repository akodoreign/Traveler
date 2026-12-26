"""Native Kata inventory, bounded animation budget and open silhouettes."""
import json
import re
import unittest

from PIL import Image, ImageStat

from kata_effects import ARTS, DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class KataEffects(unittest.TestCase):
    def test_routes(self):
        source = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        registry = source.split("local kataArts = {", 1)[1].split("};", 1)[0]
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        profiles = json.loads((PROJECT / "resource/native_chara/ability/school-index.json").read_text(encoding="utf8"))
        rows = {}
        for bank, details in re.findall(r'(\w+)=\{([^}]+)\}', registry):
            for ext in (".ptd", ".webp"):
                self.assertTrue((DEST.parent / "spell" / (bank+ext)).is_file())
            for key, name in re.findall(r'(S\d{3})="(\w+)"', details):
                self.assertNotIn(key, rows)
                rows[key] = name
                stance = skills[key]["rt_knostrike"]
                self.assertEqual(stance, name in ARTS["stance"].split())
                self.assertEqual(profiles[key]["phase"], "use" if stance else "attack")
                self.assertFalse(profiles[key].get("travel"))
        self.assertEqual(set(rows), {key for key, skill in skills.items() if skill.get("rt_kata")})
        self.assertEqual(len(rows), 59)
        self.assertEqual(set(rows.values()), {row[0] for row in specs()})
        self.assertEqual(len(set(rows.values())), 59)

    def test_emitter_and_memory(self):
        total = 0
        for suffix in (".webp", ".ptd"):
            self.assertEqual({p.stem for p in DEST.glob("*"+suffix)}, {row[0] for row in specs()})
        for name, _, ms, width, frames, size in specs():
            with self.subTest(name=name):
                script = (DEST / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(script.count("with ParticleGroupData()"), 1)
                for line in [f'"/resource/efx/rt/kata/{name}.webp"', f"life = {ms}, life_spr = 0",
                             f'"w":{width/2},"h":{width/2}', f'"frame":[0,{frames}]', "num = 1\n",
                             "localcoord = true", "blend = 1\n", "aimtype = 0"]:
                    self.assertIn(line, script)
                with Image.open(DEST / f"{name}.webp") as image:
                    self.assertEqual(image.size, (frames*size, size))
                    self.assertLessEqual(image.width, 2048)
                    total += 4 * image.height * image.width
        self.assertLess(total, 46 * 1024**2)

    def test_visible_target_and_clear_tail(self):
        for name, _, _, _, frames, size in specs():
            with self.subTest(name=name), Image.open(DEST / f"{name}.webp") as image:
                alpha = image.getchannel("A")
                motion = set()
                for i in range(frames):
                    cell = alpha.crop((i*size, 0, (i+1)*size, size))
                    generated = paint(name, (i+.5)/frames, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), generated.tobytes(), msg=f"regenerate {name} at frame {i}")
                    rect = cell.getbbox()
                    if rect:
                        self.assertGreater(min(rect[0], rect[1], size-rect[2], size-rect[3]), 0, (i, rect))
                        motion.add(cell.tobytes())
                    center = cell.crop((size*.42, size*.34, size*.58, size*.66))
                    self.assertLess(ImageStat.Stat(center).mean[0], .30*255, (name, i))
                self.assertGreaterEqual(len(motion), frames-2)
                self.assertIsNone(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
