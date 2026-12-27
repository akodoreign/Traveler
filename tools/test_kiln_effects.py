"""Check Ember Palm and Spark flights and Sayo's separate Hanabi contact."""
import json
import re
import unittest

from PIL import Image, ImageStat

from kiln_effects import DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"
MOVES = {
    "S537": ("palm", "spell", "attack", 280),
    "S615": ("spark", "spell", "attack", 240),
    "S577": ("hanabi", "support", "use", 0),
}


def load(rel):
    return json.loads((PROJECT / rel).read_text(encoding="utf8"))


class FireEffects(unittest.TestCase):
    def test_fire_routes(self):
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        table = impact.split("local kilnArts = {", 1)[1].split("};", 1)[0]
        self.assertEqual(set(re.findall(r"\bS\d{3}\b", table)), set(MOVES))
        skills = load("data/skill.json")
        paths = set()
        for key, (art, bank, phase, flight) in MOVES.items():
            with self.subTest(key=key):
                sk = skills[key]
                profile = load(f"resource/native_chara/ability/{bank}-index.json")[key]
                self.assertEqual((profile["shape"], profile["element"], profile["phase"]),
                                 (art, "fire", phase))
                self.assertEqual(profile.get("travel", 0), flight)
                self.assertEqual((sk["elembits"], sk["cmdtgt"], sk["atknum"]), (64, 1, [1, 1]))
                self.assertEqual((sk["atkact"]["id"], sk["atkact"]["atkdelay"]), ("atk_normal", 100))
                self.assertEqual((sk["hitact"]["id"], sk["hitact"]["hitefx"]), ("hit_normal", "FX023"))
                self.assertIn(key+'={ art="'+art+'"', table)
                paths.add(art)
                if flight:
                    self.assertIn(f'gesture="{profile["gesture"]}", travel={flight}', table)
                    paths.update((art+"_hand", art+"_flight"))
        self.assertEqual(paths, {key for key, *_ in specs()})
        logic = impact.split("::Rokugan.kilnRoute <-", 1)[1].split("::Rokugan.impactEffect <-", 1)[0]
        for token in ("sleep(", "rnd", "playSound(", "::rpgvar", "usesLeft(", "recipeCount(", "addItemID("):
            self.assertNotIn(token, logic)

    def test_sources_and_timing(self):
        skills = load("data/skill.json")
        self.assertEqual(skills["S537"]["consume"], [0, 6])
        self.assertIn("S537", {v.get("skillid") for v in load("data/player.json")["P139"]["lvoption"]})
        for key in ["S615", "S616"]:
            self.assertEqual((skills[key]["rt_usekey"], skills[key]["rt_uses"]), ("ember", 1))
            self.assertIn(key, {v.get("skillid") for v in load("data/armor.json")["A164"]["option"]})
        self.assertEqual(skills["S577"]["rt_recipe"], ["I420", "I421"])
        src = (PLUGIN / "RokuganAbilityAnimation.sk").read_text(encoding="utf8")
        self.assertIn('id == "S537" || id == "S615"', src)
        self.assertIn("kiln && layer && spell == kiln && onStage( stage, battle )", src)
        self.assertIn("local duration = float( row.travel )", src)
        self.assertIn("moving.timescale = 495.0 / duration", src)
        self.assertNotIn('"S577"', src)

    def test_single_particle_budget(self):
        decoded = stored = 0
        for key, ms, width, n, size, hand in specs():
            with self.subTest(key=key):
                ptd = DEST / f"{key}.ptd"
                data = ptd.read_text(encoding="utf8")
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/kiln/{key}.webp"', data)
                self.assertIn(f'"w":{width/2},"h":{width/2}', data)
                self.assertIn(f'"frame":[0,{n}]', data)
                self.assertIn(f'life = {ms}, life_spr = 0', data)
                self.assertIn(f'aimtype = {int(hand)}', data)
                self.assertIn("num = 1\n", data)
                self.assertIn("blend = 1\n", data)
                self.assertLess(width, 3.4)
                if hand:
                    self.assertEqual(ms, 763)
                elif key.endswith("_flight"):
                    self.assertEqual(ms, 530)
                else:
                    self.assertLess(ms, 640)
                image = DEST / f"{key}.webp"
                stored += image.stat().st_size + ptd.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (n*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    decoded += strip.width * strip.height * 4
        self.assertLess(decoded, 5*1024**2)
        self.assertLess(stored, 450*1024)

    def test_clipping_motion_and_silhouette(self):
        for key, _, _, n, size, _ in specs():
            with self.subTest(key=key), Image.open(DEST / f"{key}.webp") as strip:
                seen = set()
                for i in range(n):
                    cell = strip.getchannel("A").crop((size*i, 0, size*(i+1), size))
                    expected = paint(key, (i+.5)/n, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), expected.tobytes(), f"regenerate {key} frame {i}")
                    box = cell.getbbox()
                    if not box:
                        continue
                    seen.add(cell.tobytes())
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 3)
                    self.assertLess(ImageStat.Stat(cell).mean[0], .20*255)
                    if "_" not in key:
                        center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                        self.assertLess(ImageStat.Stat(center).mean[0], .16*255)
                self.assertGreaterEqual(len(seen), n if key.endswith('_flight') else n-2)
                if not key.endswith('_flight'):
                    self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
