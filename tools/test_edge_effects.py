"""Verify seven Support blade routes, including every path of the two combinations."""
import json
import re
import unittest

from PIL import Image, ImageStat

from edge_effects import CONTACTS, DEST, OPENERS, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"
# Opening cut, element mask, motion, guest, hireling, follow-through.
ACTIONS = {
    "S188": ("hunger", 1, "lastCut", 0, 12, []),
    "S430": ("cover", 1, "wardCut", 9, 0, []),
    "S522": ("soot", 4, "shadowCut", 0, 50, []),
    "S540": ("guide", 1, "twoSwords", 0, 54, ["wakizashi"]),
    "S600": ("laces", 1, "laces", 0, 65, []),
    "S602": ("cyclone", 1, "endlessStrike", 16, 0, ["updraft", "crosswind", "spiral"]),
    "S633": ("heirloom", 2052, "fathersTanto", 17, 0, []),
}


class SupportBlades(unittest.TestCase):
    def test_callbacks(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        resource = PROJECT / "resource/native_chara/ability"
        support = json.loads((resource / "support-index.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        route = impact.split("local edgeArts = {", 1)[1].split("};", 1)[0]
        defs = re.findall(r'(S\d{3})=\{ art="(\w+)", bits=(\d+), shape="(\w+)"(?:, follow=(\[.*?\]))? \}', route)
        self.assertCountEqual([k for k, *_ in defs], ACTIONS)
        self.assertCountEqual([name for _, name, *_ in defs], OPENERS)
        self.assertCountEqual([name for head, *_, follow in ACTIONS.values() for name in [head, *follow]], CONTACTS)
        for key, name, bits, shape, seq in defs:
            with self.subTest(key=key):
                sk, row = skills[key], support[key]
                steps = json.loads(seq or "[]")
                self.assertEqual((name, int(bits), shape, sk.get("rt_gnum", 0), sk.get("rt_hire", 0), steps),
                                 ACTIONS[key])
                self.assertEqual((row["phase"], row["movement"], row["bank"], row["shape"]),
                                 ("attack", "gesture", "support", shape))
                self.assertFalse(row.get("travel"))
                self.assertEqual((sk["elembits"], sk["skilltype"], sk["cmdtgt"]), (int(bits), "attack", 1))
                self.assertEqual(sk["atknum"], [2 if steps else 1, 1+len(steps)])
                self.assertEqual((sk["atkact"]["id"], sk["atkact"]["atkdelay"]), ("atk_normal", 100))
                self.assertEqual((sk["hitact"]["id"], sk["hitact"]["hitefx"]), ("hit_normal", "FX023"))
                if key == "S522":
                    cond, = sk["option"]
                    self.assertEqual((cond["condid"], cond["rate"]), ("K002", .5))
                else:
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
        self.assertLess(decoded, 12*1024**2)
        self.assertLess(stored, 960*1024)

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
