"""Check the nine hired thrusts, including both sources for Picket Thrust."""
import json
import re
import unittest

from PIL import Image, ImageStat

from pike_effects import CONTACTS, DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"
# Art, hireling, shape, travel time, optional shared asset.
ACTIONS = {
    "S191": ("boarding", 14, "boardingPike", 320, ""),
    "S433": ("rank", 20, "spearLine", 320, ""),
    "S444": ("stray", 25, "crookedSpear", 315, ""),
    "S454": ("matsu", 29, "matsuSpur", 320, ""),
    "S487": ("diver", 40, "harpoon", 350, ""),
    "S494": ("pinion", 42, "cranePike", 322, ""),
    "S528": ("picket", 51, "picket", 320, ""),
    "S553": ("picket", 57, "picket", 320, "S528"),
    "S568": ("sergeant", 62, "sergeantThrust", 335, ""),
}


class SupportPikes(unittest.TestCase):
    def test_callbacks(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        resource = PROJECT / "resource/native_chara/ability"
        support = json.loads((resource / "support-index.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        route = impact.split("local pikeArts = {", 1)[1].split("};", 1)[0]
        defs = re.findall(r'(S\d{3})=\{ art="(\w+)", bits=2, shape="(\w+)", travel=(\d+)(?:, asset="(\w+)")? \}', route)
        self.assertCountEqual([k for k, *_ in defs], ACTIONS)
        self.assertEqual({name for _, name, *_ in defs}, set(CONTACTS))
        self.assertEqual(skills["S528"]["name"], skills["S553"]["name"])
        self.assertNotEqual(skills["S528"]["atkform"], skills["S553"]["atkform"])
        for key, name, shape, ms, shared in defs:
            with self.subTest(key=key):
                sk, row = skills[key], support[key]
                self.assertEqual((name, sk["rt_hire"], shape, int(ms), shared), ACTIONS[key])
                self.assertFalse(sk.get("rt_guest") or sk.get("rt_gnum"))
                self.assertEqual((row["phase"], row["movement"], row["bank"], row["shape"]),
                                 ("attack", "gesture", "support", shape))
                self.assertEqual((row["travel"], row.get("asset", "")), (int(ms), shared))
                self.assertEqual((sk["elembits"], sk["skilltype"], sk["cmdtgt"]), (2, "attack", 1))
                self.assertEqual(sk["atknum"], [1, 1])
                self.assertEqual((sk["atkact"]["id"], sk["atkact"]["atkdelay"]), ("atk_normal", 100))
                self.assertEqual((sk["hitact"]["id"], sk["hitact"]["hitefx"]), ("hit_normal", "FX023"))
                self.assertFalse(sk["option"])
        logic = impact.split("::Rokugan.callRoute <-", 1)[1].split("::Rokugan.impactEffect <-", 1)[0]
        for token in ("sleep(", "rnd(", "playSound(", "::rpgvar", ".addPoint(", "putCondition("):
            self.assertNotIn(token, logic)

    def test_single_particle_budget(self):
        decoded = stored = 0
        for key, ms, width, n, size, hand in specs():
            with self.subTest(key=key):
                ptd = DEST / f"{key}.ptd"
                data = ptd.read_text(encoding="utf8")
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/caller/{key}.webp"', data)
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
                    self.assertLess(ms, 470)
                image = DEST / f"{key}.webp"
                stored += image.stat().st_size + ptd.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (n*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    decoded += strip.width * strip.height * 4
        self.assertLess(decoded, 12*1024**2)
        self.assertLess(stored, 1024**2)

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
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 2)
                    self.assertLess(ImageStat.Stat(cell).mean[0], .20*255)
                    if key in CONTACTS:
                        center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                        self.assertLess(ImageStat.Stat(center).mean[0], .21*255)
                self.assertGreaterEqual(len(seen), n-2 if key in CONTACTS else n)
                if key in CONTACTS:
                    self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
