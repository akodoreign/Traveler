"""Check the two hired heavies and Hiruma Goro."""
import json
import re
import unittest

from PIL import Image, ImageStat

from heavy_effects import CONTACTS, DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"
# Design, guest number, hire number, shape, gesture release in ms.
ACTIONS = {
    "S178": ("wall", 0, 6, "impact", 610),
    "S186": ("drum", 0, 10, "roller", 560),
    "S406": ("fists", 7, 0, "trollStone", 650),
}


class SupportHeavy(unittest.TestCase):
    def test_callbacks(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        resource = PROJECT / "resource/native_chara/ability"
        support = json.loads((resource / "support-index.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        route = impact.split("local heavyArts = {", 1)[1].split("};", 1)[0]
        defs = re.findall(r'(S\d{3})=\{ art="(\w+)", bits=(\d+), shape="(\w+)"(?:, travel=(\d+))? \}', route)
        self.assertCountEqual([k for k, *_ in defs], ACTIONS)
        self.assertEqual({name for _, name, *_ in defs}, set(CONTACTS))
        for key, name, bits, shape, travel in defs:
            with self.subTest(key=key):
                sk, row = skills[key], support[key]
                self.assertEqual((name, sk.get("rt_gnum", 0), sk.get("rt_hire", 0), shape, round(row["beats"][2]*1000)),
                                 ACTIONS[key])
                self.assertEqual(bool(sk.get("rt_guest")), key == "S406")
                self.assertEqual((row["phase"], row["movement"], row["bank"], row["shape"]),
                                 ("attack", "gesture", "support", shape))
                self.assertFalse(row.get("asset"))
                self.assertEqual((row.get("travel", 0), int(travel or 0)), (310, 310) if key == "S186" else (0, 0))
                self.assertEqual(int(bits), 4096 if key == "S406" else 8)
                self.assertEqual((sk["elembits"], sk["skilltype"], sk["cmdtgt"]), (int(bits), "attack", 1))
                self.assertEqual(sk["atknum"], [1, 1])
                self.assertEqual((sk["atkact"]["id"], sk["atkact"]["atkdelay"]), ("atk_normal", 100))
                self.assertEqual((sk["hitact"]["id"], sk["hitact"]["hitefx"]), ("hit_normal", "FX023"))
                if key == "S186":
                    option, = sk["option"]
                    self.assertEqual((option["opttype"], option["condid"], option["rate"],
                                      option["whom"], option["when"]), ("opt_putcond", "K029", 1, 0, 0))
                else:
                    self.assertFalse(sk["option"])
        logic = impact.split("::Rokugan.callRoute <-", 1)[1].split("::Rokugan.impactEffect <-", 1)[0]
        for token in ("sleep(", "rnd(", "playSound(", "::rpgvar", ".addPoint(", "putCondition("):
            self.assertNotIn(token, logic)

    def test_only_roller_follows_the_floor(self):
        src = (PLUGIN / "RokuganAbilityAnimation.sk").read_text(encoding="utf8")
        launch = src.split("local launch = function(", 1)[1].split("local placeOnTarget =", 1)[0]
        self.assertIn('id == "S186" && spell && spell["heavy"] && spell.callTarget == target && spell.impact == "drum"', launch)
        self.assertIn('local point = roller ? rollerPoint(', launch)
        self.assertIn('curvePoint( source, dest, side, row.shape, t )', launch)
        self.assertEqual(launch.count("rollerPoint("), 1)
        self.assertEqual(launch.count("sleep("), 1)
        self.assertIn("local duration = float( row.travel )", launch)
        self.assertIn("moving.timescale = 495.0 / duration", launch)
        path = src.split("local rollerPoint = function(", 1)[1].split("local launch =", 1)[0]
        for token in ("sleep(", "rnd(", "playSound(", "putCondition(", "fillBlock(", "dmg.", "skGetTime("):
            self.assertNotIn(token, path)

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
                self.assertLess(width, 3.5)
                if hand:
                    self.assertEqual(ms, 763)
                elif key == "drum_flight":
                    self.assertEqual(ms, 530)
                else:
                    self.assertLess(ms, 470)
                image = DEST / f"{key}.webp"
                stored += image.stat().st_size + ptd.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (n*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    decoded += strip.width * strip.height * 4
        self.assertLess(decoded, 5*1024**2)
        self.assertLess(stored, 464*1024)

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
                    if key == "drum_flight":
                        self.assertLess(ImageStat.Stat(cell).mean[0], .25*255)
                        self.assertGreaterEqual(cell.getpixel((size//2, size//2)), 190)
                        continue
                    self.assertLess(ImageStat.Stat(cell).mean[0], .20*255)
                    center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                    self.assertLess(ImageStat.Stat(center).mean[0], .21*255)
                self.assertGreaterEqual(len(seen), n-2)
                self.assertEqual(bool(cell.getbbox()), key == "drum_flight")


if __name__ == "__main__":
    unittest.main()
