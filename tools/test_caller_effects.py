"""Verify Support artwork, command identities and authored release intervals."""
import json
import re
import unittest

from PIL import Image, ImageStat

from caller_effects import CONTACTS, DEST, FLIGHTS, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"
ACTIONS = {
    # asset, element flags, guest number, hireling number, travel ms, condition
    "S145": ("letter", 0, 3, 0, 0, "K025"),
    "S174": ("earth", 512, 0, 2, 360, "K029"),
    "S429": ("ancestor", 1024, 8, 0, 350, None),
    "S458": ("cupped", 64, 0, 30, 286, None),
    "S478": ("recall", 0, 11, 0, 0, None),
    "S559": ("karasu", 2048, 12, 0, 347, None),
    "S596": ("blood", 4096, 15, 0, 0, "K006"),
}


class CallerEffects(unittest.TestCase):
    def test_profiles_and_callbacks(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        resource = PROJECT / "resource/native_chara/ability"
        support = json.loads((resource / "support-index.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        route = impact.split("local callArts = {", 1)[1].split("};", 1)[0]
        defs = re.findall(r'(S\d{3})=\{ art="(\w+)", bits=(\d+)(?:, travel=(\d+))? \}', route)
        self.assertEqual({k for k, *_ in defs}, set(ACTIONS))
        self.assertEqual({name for _, name, *_ in defs} | {"raised"}, set(CONTACTS))
        self.assertEqual({name for _, name, _, ms in defs if ms} | {"raised"}, set(FLIGHTS))
        for key, name, bits, ms in defs:
            with self.subTest(key=key):
                sk = skills[key]
                row = support[key]
                num = sk.get("rt_gnum", 0)
                hire = sk.get("rt_hire", 0)
                opt = sk.get("option") or []
                self.assertEqual((name, int(bits), num, hire, int(ms or 0),
                                  opt[0]["condid"] if opt else None), ACTIONS[key])
                self.assertEqual((row["phase"], row["movement"], row["bank"]), ("attack", "gesture", "support"))
                self.assertEqual(int(ms or 0), row.get("travel", 0))
                self.assertEqual((sk["skilltype"], sk["cmdtgt"], sk["atknum"]), ("attack", 1, [1, 1]))
                self.assertEqual((sk["elembits"], bool(sk.get("rt_guest"))), (int(bits), bool(num)))
                self.assertEqual(sk["atkact"]["id"], "atk_normal")
                self.assertEqual(sk["atkact"]["atkdelay"], 100)
                self.assertEqual(sk["hitact"]["id"], "hit_normal")
                self.assertEqual(sk["hitact"]["hitefx"], "FX023")
                self.assertEqual(bool(sk.get("rt_jade_raise")), key == "S174")
                self.assertEqual(bool(sk.get("rt_interrogate")), key == "S478")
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
