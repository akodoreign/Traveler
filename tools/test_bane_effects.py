"""Check the hostile spell routes, native delays, alpha, clipping and budgets."""
import json
import re
import unittest

from PIL import Image, ImageStat

from bane_effects import CONTACTS, DEST, FLIGHTS, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class BaneEffects(unittest.TestCase):
    def test_routes(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        clean = (PLUGIN / "RokuganCleanHits.sk").read_text(encoding="utf8")
        far = set(re.findall(r"S\d{3}", clean.split("local farNames =", 1)[0]))
        rows = impact.split("local baneArts = {", 1)[1].split("};", 1)[0]
        arts = re.findall(r'(S\d{3})=\{ art="(\w+)", anchor="(\w+)"(?:, cast="(\w+)_cast")?', rows)
        self.assertEqual(len(arts), 23)
        self.assertEqual({k for k, _, _, f in arts if not f}, {"S134", "S417", "S438", "S468"})
        self.assertEqual({art for _, art, _, _ in arts}, set(CONTACTS))
        self.assertEqual({f for _, _, _, f in arts if f}, set(FLIGHTS))
        for key, _, anchor, flight in arts:
            with self.subTest(key=key):
                sk = skills[key]
                self.assertIn(anchor, ("head", "throat", "strike", "chest"))
                self.assertEqual(key in far, bool(flight))
                self.assertTrue(sk["enemyuse"])
                self.assertEqual(sk["skilltype"], "attack")
                self.assertEqual(sk["atknum"], [1, 1])
                self.assertEqual(sk["cmdtgt"], 1)
                self.assertFalse(sk["elembits"] & 16)
                self.assertEqual(sk["useact"]["id"], "use_normal")
                self.assertEqual(sk["atkact"]["id"], "atk_normal")
                self.assertEqual(sk["atkact"]["atkdelay"], 100)
                self.assertIsNone(sk["atkact"]["atkefx"])
                self.assertEqual(sk["hitact"]["id"], "hit_normal")
                self.assertEqual(sk["hitact"]["hitefx"], "FX023")
                self.assertEqual(sk["hitact"]["hitdelay"], 100)
                self.assertEqual(sk["hitact"]["hitsnd"], "SE201")

    def test_battle_clock(self):
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        source = impact.split("local baneRoot", 1)[1].split("// Return the same wait", 1)[0]
        for forbidden in ("rnd(", "sleep(", "wait(", "playSound(", "putCondition(", "removeCondition("):
            self.assertNotIn(forbidden, source)
        battle = (PLUGIN / "RokuganBattle.sk").read_text(encoding="utf8")
        release = battle.split("local delay = ::Rokugan.contactIn(", 1)[1].split("efx( atkefx);", 1)[0]
        self.assertEqual(release.count(".baneFlight("), 1)
        self.assertEqual(release.count(".arrowFlight("), 1)
        self.assertEqual(release.count("wait("), 1)
        self.assertIn("wait( delay );", release)

    def test_budgets(self):
        disk = rgba = 0
        for key, ms, width, count, size in specs():
            with self.subTest(key=key):
                data = (DEST / f"{key}.ptd").read_text(encoding="utf8")
                path = DEST / f"{key}.webp"
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/bane/{key}.webp"', data)
                self.assertIn(f'"w":{width/2},"h":{width/2}', data)
                self.assertIn(f'"frame":[0,{count}]', data)
                self.assertIn(f'life = {ms}, life_spr = 0', data)
                for token in ("localcoord = true", "num = 1\n", "blend = 1\n"):
                    self.assertIn(token, data)
                if key.endswith("_cast"):
                    self.assertEqual(ms, 495)
                else:
                    self.assertLess(ms, 480)
                with Image.open(path) as strip:
                    self.assertEqual(strip.size, (count*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    rgba += strip.width*strip.height*4
                disk += path.stat().st_size
        self.assertLess(disk, 2*1024**2)
        self.assertLess(rgba, 24*1024**2)

    def test_motion_and_silhouette(self):
        for key, ms, width, count, size in specs():
            with self.subTest(key=key), Image.open(DEST / f"{key}.webp") as strip:
                movement = set()
                for k in range(count):
                    cell = strip.getchannel("A").crop((k*size, 0, (k+1)*size, size))
                    expected = paint(key, (k+.5)/count, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), expected.tobytes(), f"regenerate {key} frame {k}")
                    box = cell.getbbox()
                    if not box:
                        continue
                    movement.add(cell.tobytes())
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 2)
                    if key in CONTACTS:
                        self.assertLess(ImageStat.Stat(cell).mean[0], .16*255)
                        center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                        self.assertLess(ImageStat.Stat(center).mean[0], .25*255)
                self.assertGreaterEqual(len(movement), count-2)
                if key in CONTACTS:
                    self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
