"""Audit script-to-spell routing and native atlas budgets without booting the game.

Run python -X utf8 -E tools/test_kami_effects.py and the companion .sk bot.
"""
import json
import re
import unittest

from PIL import Image, ImageStat

from kami_effects import FOLDER, SEEDS, SPELLS

PROJECT = FOLDER.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"
FLIGHTS = {"spark", "tide", "gem", "gust", "fire"}


class MagicSheets(unittest.TestCase):
    def test_routing(self):
        source = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        rows = re.findall(r'(S\d{3})=\["(\w+)","(\w+)"\]', source)
        self.assertEqual(len(rows), len(SPELLS))
        self.assertEqual(len({r[0] for r in rows}), len(rows))
        self.assertEqual({r[1] for r in rows}, set(SPELLS))
        self.assertEqual({r[2] for r in rows}, set(SEEDS))
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        profiles = {}
        for index in (PROJECT / "resource/native_chara/ability").glob("*-index.json"):
            profiles.update(json.loads(index.read_text(encoding="utf8")))
        flying = set()
        for key, name, seed in rows:
            with self.subTest(key=key, name=name):
                hit = skills[key]["hitact"]
                self.assertEqual(hit["id"], "hit_normal")
                self.assertRegex(hit["hitefx"], r"^FX4\d\d$")
                row = profiles.get(key, {})
                if row.get("travel"):
                    self.assertEqual(row["phase"], "attack")
                    self.assertGreater(row["travel"], 0)
                    flying.add(seed)
        self.assertEqual(flying, FLIGHTS)
        self.assertIn("float( row.travel )", (PLUGIN / "RokuganAbilityAnimation.sk").read_text(encoding="utf8"))

    def test_atlases(self):
        sizes = {k:(w, ms, 160, 20) for k,(w, ms) in SPELLS.items()}
        sizes.update({k:(1.15, 763, 96, 16) for k in SEEDS})
        sizes.update({k+"_bolt":(2.16, 530, 112, 12) for k in FLIGHTS})
        for ext in (".ptd",".webp"):
            self.assertEqual({p.stem for p in FOLDER.glob("*"+ext)}, set(sizes))
        rgba = 0
        for name, (w, ms, s, n) in sizes.items():
            with self.subTest(name=name):
                ptd = (FOLDER / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(ptd.count("with ParticleGroupData()"), 1)
                for item in [f'"/resource/efx/rt/spell/{name}.webp"', f"life = {ms}, life_spr = 0",
                             f'"w":{w/2},"h":{w/2}', f'"frame":[0,{n}]', "num = 1\n",
                             "localcoord = true", "blend = 1\n", f"aimtype = {int(name in SEEDS)}"]:
                    self.assertIn(item, ptd)
                with Image.open(FOLDER / f"{name}.webp") as image:
                    self.assertEqual(image.size, (s*n, s))
                    self.assertLessEqual(image.width, 4096)
                    rgba += image.width*image.height*4
                    alpha = image.getchannel("A")
                    areas = []
                    for i in range(n):
                        frame = alpha.crop((s*i, 0, s*(i+1), s))
                        rect = frame.getbbox()
                        if rect:
                            self.assertGreater(min(rect[0],rect[1],s-rect[2],s-rect[3]), 0, (i,rect))
                        if name == "breath":
                            # A small foe sits in the opening between the two
                            # flame trails. Bound the mean coverage of its torso.
                            chest = frame.crop((63, 70, 97, 104))
                            self.assertLess(ImageStat.Stat(chest).mean[0]/255, .24, i)
                        areas.append(ImageStat.Stat(frame).sum[0]/(255*s*s))
                    self.assertTrue(.05 < max(areas) < .35)
                    if name in SPELLS:
                        self.assertLess(areas[-1], max(areas)*.01)
                        self.assertGreater(max(areas[2:10]), max(areas)*.75)
                    if name in SEEDS:
                        self.assertLess(areas[-1], max(areas)*.08)
                    # Bolts end on arrival. Vanishing earlier would make a
                    # slow cast look like a miss on the way to its target.
                    if name.endswith("_bolt"):
                        self.assertGreater(min(areas), max(areas)*.45)
        self.assertLess(rgba, 36*1024*1024)


if __name__ == "__main__":
    unittest.main()
