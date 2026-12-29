"""Guard the native attack paths and the frame budget of each strip."""
import json
import re
import unittest

from PIL import Image, ImageStat

import reach_effects as weapons
import snare_effects as snares
import veil_effects as curses
from reach_effects import DEST

BANKS = (weapons, snares, curses)
CUES = {key for group in BANKS for key in group.CUES}
FLIGHTS = {key for group in BANKS for key in group.FLIGHTS}

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class ReachEffects(unittest.TestCase):
    def test_game_routes(self):
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        routes = impact.split("local reachArts = {", 1)[1].split("};", 1)[0]
        mapping = dict(re.findall(r'(S\d{3})=\{ art="(\w+)"', routes))
        self.assertEqual(len(mapping), 29)
        self.assertEqual(set(mapping.values()), CUES)
        self.assertEqual(len(CUES), sum(len(bank.CUES) for bank in BANKS))
        self.assertEqual(len(CUES), len(mapping))
        bits = dict(re.findall(r'(S\d{3})=\{ .*?bits=(\d+)', routes))
        cast = dict(re.findall(r'(S\d{3})=\{ .*?cast="(\w+)"', routes))
        self.assertEqual(cast, {"S491": "shot", "S592": "shaft", "S612": "pin", "S647": "grit",
                                "S673": "tress", "S674": "wisp", "S534": "flung", "S556": "fingers",
                                "S557": "mattock", "S570": "tear", "S626": "fan", "S629": "grasp",
                                "S640": "letter", "S682": "debt"})
        self.assertEqual(set(cast.values()), FLIGHTS)
        self.assertEqual(len(FLIGHTS), sum(len(bank.FLIGHTS) for bank in BANKS))
        self.assertTrue(CUES.isdisjoint(FLIGHTS))
        conditions = {"S612": "K001", "S647": "K002", "S657": "K003", "S661": "K051",
                      "S409": "K052", "S419": "K054", "S486": "K051", "S524": "K051",
                      "S535": "K026", "S673": "K003", "S674": "K021",
                      "S534": "K002", "S626": "K004", "S681": "K004", "S682": "K021"}
        clean = (PLUGIN / "RokuganCleanHits.sk").read_text(encoding="utf8")
        ranged = set(re.findall(r"S\d{3}", clean.split("local farSkills", 1)[1].split("local farNames", 1)[0]))
        self.assertEqual(set(mapping) & ranged, set(cast))
        for key in mapping:
            sk = skills[key]
            self.assertTrue(sk["enemyuse"])
            self.assertEqual(sk["skilltype"], "attack")
            self.assertEqual(bool(sk.get("rt_pullwax")), key == "S556")
            self.assertEqual(sk["cmdtgt"], 1)
            self.assertEqual(sk["atknum"], [1, 1])
            self.assertEqual(int(bits[key]), sk["elembits"])
            self.assertEqual(sk["atkact"]["atkdelay"], 100)
            self.assertEqual(sk["atkact"]["id"], "atk_normal")
            self.assertEqual(sk["hitact"]["id"], "hit_normal")
            self.assertEqual(sk["hitact"]["hitefx"], "FX023")
            self.assertEqual(sk["hitact"]["hitdelay"], 100)
            expected = [conditions[key]] if key in conditions else []
            self.assertEqual([row["condid"] for row in sk["option"]], expected)
        self.assertNotIn("S003", mapping)
        self.assertNotIn("S013", mapping)
        self.assertNotIn("S301", mapping)
        self.assertEqual(skills["S301"]["name"], skills["S571"]["name"])
        source = impact.split("local hostileArt", 1)[1]
        self.assertIn("waittime=original", source)
        battle = (PLUGIN / "RokuganBattle.sk").read_text(encoding="utf8")
        self.assertEqual(battle.count('::Rokugan.reachFlight( rp3d, this["dmg"], delay )'), 1)
        self.assertIn('delay != 100', source)
        self.assertIn('actor["nativeWeaponKind"] == "yumi"', source)
        self.assertIn('sk["rt_spear_throw"]', source)
        self.assertIn('!allowBowBit', source)
        self.assertIn('::Rokugan.arrowFlight( rp3d, this["dmg"], delay )', battle)
        self.assertNotIn("::rnd", source)
        self.assertNotIn("sleep(", source)

    def test_budgets(self):
        for group in BANKS:
            self.check_budget(group)

    def check_budget(self, group):
        total = disk = 0
        for key, _, ms, width, n, size in group.specs():
            with self.subTest(key=key):
                data = (DEST / f"{key}.ptd").read_text(encoding="utf8")
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/reach/{key}.webp"', data)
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
        self.assertLess(total, 10*1024**2)
        self.assertLess(disk, 800*1024)

    def test_clipping_fade_and_motion(self):
        for group in BANKS:
            self.check_motion(group)

    def check_motion(self, group):
        for key, _, ms, width, n, size in group.specs():
            with self.subTest(key=key), Image.open(DEST / f"{key}.webp") as strip:
                motion = set()
                for i in range(n):
                    cell = strip.getchannel("A").crop((size*i, 0, size*(i+1), size))
                    expected = group.paint(key, (i+.5)/n, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), expected.tobytes(), f"regenerate {key} frame {i}")
                    box = cell.getbbox()
                    if not box:
                        continue
                    motion.add(cell.tobytes())
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 2)
                    self.assertLess(ImageStat.Stat(cell).mean[0], .16*255)
                    center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                    if key not in FLIGHTS:
                        self.assertLess(ImageStat.Stat(center).mean[0], .25*255)
                self.assertGreaterEqual(len(motion), n-2)
                if key in FLIGHTS:
                    self.assertEqual(ms, 495)  # engine scales this strip to the existing 100 ms throw
                    self.assertEqual(len(motion), n)
                else:
                    self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
