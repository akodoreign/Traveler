"""Guard the original single-target attacks and the frame budget of each strip."""
import json
import re
import unittest

from PIL import Image, ImageStat

from wild_effects import CUES, DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class WildEffects(unittest.TestCase):
    def test_game_routes(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        routes = impact.split("local wildArts = {", 1)[1].split("};", 1)[0]
        mapping = dict(re.findall(r'(S\d{3})=\{ art="(\w+)"', routes))
        self.assertEqual(len(mapping), 20)
        self.assertEqual(set(mapping.values()), set(CUES))
        self.assertEqual(mapping["S981"], "mandibles")
        self.assertEqual(mapping["S490"], "wasp")
        for key in mapping:
            sk = skills[key]
            self.assertTrue(sk["enemyuse"])
            self.assertEqual(sk["skilltype"], "attack")
            self.assertEqual(sk["cmdtgt"], 1)
            self.assertEqual(sk["atknum"], [2, 2] if key == "S490" else [1, 1])
            self.assertEqual(sk["atkact"]["id"], "atk_normal")
            self.assertEqual(sk["hitact"]["id"], "hit_normal")
            self.assertEqual(sk["hitact"]["hitefx"], "FX023")
            self.assertEqual(sk["hitact"]["hitdelay"], 100)
            self.assertEqual(sk.get("rt_pitch_resin"), 2 if key == "S981" else None)
        self.assertEqual([row["condid"] for row in skills["S981"]["option"]], ["K162", "K023"])
        source = impact.split("local wildRoot", 1)[1]
        self.assertIn("waittime=original", source)
        self.assertNotIn("::rnd(", source)
        self.assertNotIn("sleep(", source)

    def test_budgets(self):
        total = disk = 0
        for key, _, ms, width, n, size in specs():
            with self.subTest(key=key):
                data = (DEST / f"{key}.ptd").read_text(encoding="utf8")
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/wild/{key}.webp"', data)
                self.assertIn(f'"w":{width/2},"h":{width/2}', data)
                self.assertIn(f'"frame":[0,{n}]', data)
                self.assertIn(f'life = {ms}, life_spr = 0', data)
                self.assertIn("num = 1\n", data)
                self.assertIn("localcoord = true", data)
                self.assertIn("blend = 1\n", data)
                self.assertLess(ms, 300 if key == "wasp" else 540)
                self.assertLess(width, 2.8)
                image = DEST / f"{key}.webp"
                disk += image.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (n*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    total += strip.width * strip.height * 4
        self.assertLess(total, 18*1024**2)
        self.assertLess(disk, 1500*1024)

    def test_clipping_fade_and_motion(self):
        for key, _, ms, width, n, size in specs():
            with self.subTest(key=key), Image.open(DEST / f"{key}.webp") as strip:
                motion = set()
                for i in range(n):
                    cell = strip.getchannel("A").crop((size*i, 0, size*(i+1), size))
                    expected = paint(key, (i+.5)/n, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), expected.tobytes(), f"regenerate {key} frame {i}")
                    box = cell.getbbox()
                    if not box:
                        continue
                    motion.add(cell.tobytes())
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 2)
                    self.assertLess(ImageStat.Stat(cell).mean[0], .16*255)
                    center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                    self.assertLess(ImageStat.Stat(center).mean[0], .25*255)
                self.assertGreaterEqual(len(motion), n-2)
                self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
