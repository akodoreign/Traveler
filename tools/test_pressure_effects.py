"""Guard the native multi-hit sequences and the frame budget of each strip."""
import json
import re
import unittest

from PIL import Image, ImageStat

from pressure_effects import CUES, DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class PressureEffects(unittest.TestCase):
    def test_game_routes(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        routes = impact.split("local pressureArts = {", 1)[1].split("};", 1)[0]
        mapping = dict(re.findall(r'(S\d{3})=\{ art="(\w+)"', routes))
        self.assertEqual(len(mapping), 21)
        self.assertEqual(set(mapping.values()) | set(re.findall(r'(?:cast|link|finish)="(\w+)"', routes)), set(CUES))
        counts = {"S149": 2, "S411": 2, "S415": 3, "S664": 3}
        conditions = {"S137": "K021", "S152": "K021", "S531": "K051", "S649": "K051"}
        beats = {line.strip()[:4] for line in routes.splitlines() if "rhythm=true" in line}
        self.assertEqual(beats, set(counts) | {"S160"})
        for key in mapping:
            sk = skills[key]
            self.assertTrue(sk["enemyuse"])
            self.assertEqual(sk["skilltype"], "attack")
            self.assertEqual(sk["cmdtgt"], 1)
            self.assertEqual(sk["atknum"], [counts.get(key, 1)] * 2)
            self.assertEqual(sk["atkact"]["id"], "atk_normal")
            self.assertEqual(sk["hitact"]["id"], "hit_normal")
            self.assertEqual(sk["hitact"]["hitefx"], "FX023")
            self.assertEqual(sk["hitact"]["hitdelay"], 100)
            expected = [conditions[key]] if key in conditions else []
            self.assertEqual([row["condid"] for row in sk["option"]], expected)
        self.assertNotIn("S003", mapping)
        self.assertNotIn("S013", mapping)
        source = impact.split("local hostileArt", 1)[1]
        self.assertIn("waittime=original", source)
        battle = (PLUGIN / "RokuganBattle.sk").read_text(encoding="utf8")
        self.assertEqual(battle.count('::Rokugan.boulderFlight( rp3d, this["dmg"], delay )'), 1)
        self.assertIn('delay != 100', source)
        self.assertIn('dmg.cmd.rtPressureBeat++', source)
        self.assertNotIn("::rnd", source)
        self.assertNotIn("sleep(", source)

    def test_budgets(self):
        total = disk = 0
        for key, _, ms, width, n, size in specs():
            with self.subTest(key=key):
                data = (DEST / f"{key}.ptd").read_text(encoding="utf8")
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/pressure/{key}.webp"', data)
                self.assertIn(f'"w":{width/2},"h":{width/2}', data)
                self.assertIn(f'"frame":[0,{n}]', data)
                self.assertIn(f'life = {ms}, life_spr = 0', data)
                self.assertIn("num = 1\n", data)
                self.assertIn("localcoord = true", data)
                self.assertIn("blend = 1\n", data)
                self.assertLess(ms, 500)
                self.assertLess(width, 3.25)
                image = DEST / f"{key}.webp"
                disk += image.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (n*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    total += strip.width * strip.height * 4
        self.assertLess(total, 21*1024**2)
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
                    if key != "hurled":
                        self.assertLess(ImageStat.Stat(center).mean[0], .25*255)
                self.assertGreaterEqual(len(motion), n-2)
                if key == "hurled":
                    self.assertEqual(ms, 495)  # engine scales this strip to the existing 100 ms throw
                    self.assertEqual(len(motion), n)
                else:
                    self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
