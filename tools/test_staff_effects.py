"""Check Kiku's guest call and the seven hired staff styles."""
import json
import re
import unittest

from PIL import Image, ImageStat

from staff_effects import CONTACTS, DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"
# Design, guest number, hire number, shape, gesture release in ms.
ACTIONS = {
    "S401": ("kiku", 6, 0, "battleJoy", 580),
    "S459": ("oak", 0, 31, "staffSweep", 570),
    "S464": ("porter", 0, 32, "porterSweep", 630),
    "S466": ("temple", 0, 34, "templeStaff", 570),
    "S475": ("gate", 0, 37, "gatePost", 610),
    "S479": ("novice", 0, 38, "noviceStaff", 610),
    "S503": ("broom", 0, 47, "sweptClean", 610),
    "S560": ("wake", 0, 59, "wakeStaff", 590),
}


class SupportStaff(unittest.TestCase):
    def test_callbacks(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        resource = PROJECT / "resource/native_chara/ability"
        support = json.loads((resource / "support-index.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        route = impact.split("local staffArts = {", 1)[1].split("};", 1)[0]
        defs = re.findall(r'(S\d{3})=\{ art="(\w+)", bits=32, shape="(\w+)" \}', route)
        self.assertCountEqual([k for k, *_ in defs], ACTIONS)
        self.assertEqual({name for _, name, *_ in defs}, set(CONTACTS))
        for key, name, shape in defs:
            with self.subTest(key=key):
                sk, row = skills[key], support[key]
                self.assertEqual((name, sk.get("rt_gnum", 0), sk.get("rt_hire", 0), shape, round(row["beats"][2]*1000)),
                                 ACTIONS[key])
                self.assertEqual(bool(sk.get("rt_guest")), key == "S401")
                self.assertEqual((row["phase"], row["movement"], row["bank"], row["shape"]),
                                 ("attack", "gesture", "support", shape))
                self.assertFalse(row.get("asset") or row.get("travel"))
                self.assertEqual((sk["elembits"], sk["skilltype"], sk["cmdtgt"]), (32, "attack", 1))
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
                else:
                    self.assertLess(ms, 470)
                image = DEST / f"{key}.webp"
                stored += image.stat().st_size + ptd.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (n*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    decoded += strip.width * strip.height * 4
        self.assertLess(decoded, 10*1024**2)
        self.assertLess(stored, 768*1024)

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
                    center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                    self.assertLess(ImageStat.Stat(center).mean[0], .21*255)
                self.assertGreaterEqual(len(seen), n-2)
                self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
