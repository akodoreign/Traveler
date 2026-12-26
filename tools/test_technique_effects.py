"""Check technique identity, flight coverage, atlas budgets and target visibility.

Run python -X utf8 -E tools/test_technique_effects.py and the companion .sk bot.
"""
import json
import re
import unittest

from PIL import Image, ImageStat

from technique_effects import CONTACTS, CUES, DEST, SHOTS, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class TechniqueEffects(unittest.TestCase):
    def test_routes(self):
        source = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        rows = re.findall(r'(S\d{3})=\{ impact="(\w+)"(?:, charge="(\w+)")?(, travel=true)? \}', source)
        self.assertEqual(len(rows), 27)
        self.assertEqual(len({row[0] for row in rows}), len(rows))
        self.assertEqual({row[1] for row in rows}, set(CONTACTS))
        self.assertEqual({row[2] for row in rows if row[2]}, set(CUES))
        self.assertEqual({row[1] for row in rows if row[3]}, set(SHOTS))
        profiles = {}
        for index in (PROJECT / "resource/native_chara/ability").glob("*-index.json"):
            profiles.update(json.loads(index.read_text(encoding="utf8")))
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        for key, impact, charge, travel in rows:
            with self.subTest(key=key, impact=impact):
                item, profile = skills[key], profiles.get(key, {})
                self.assertEqual(item["skilltype"], "attack")
                self.assertEqual(item["hitact"]["id"], "hit_normal")
                self.assertIn(item["hitact"]["hitefx"], ("FX023", "FX027"))
                self.assertEqual(bool(charge), profile.get("phase") == "attack")
                self.assertEqual(bool(travel), bool(profile.get("travel")))

    def test_emitter_and_memory(self):
        total = 0
        for suffix in (".webp", ".ptd"):
            self.assertEqual({p.stem for p in DEST.glob("*"+suffix)}, {row[0] for row in specs()})
        for name, _, ms, width, frames, size, hand in specs():
            with self.subTest(name=name):
                script = (DEST / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(script.count("with ParticleGroupData()"), 1)
                for line in [f'"/resource/efx/rt/technique/{name}.webp"', f"life = {ms}, life_spr = 0",
                             f'"w":{width/2},"h":{width/2}', f'"frame":[0,{frames}]', "num = 1\n",
                             "localcoord = true", "blend = 1\n", f"aimtype = {int(hand)}"]:
                    self.assertIn(line, script)
                with Image.open(DEST / f"{name}.webp") as image:
                    self.assertEqual(image.size, (frames*size, size))
                    self.assertLessEqual(image.width, 2048)
                    total += 4 * image.height * image.width
        self.assertLess(total, 32 * 1024**2)

    def test_visible_target_and_clear_tail(self):
        for name, paint, _, _, frames, size, _ in specs():
            with self.subTest(name=name), Image.open(DEST / f"{name}.webp") as image:
                alpha = image.getchannel("A")
                motion = set()
                for i in range(frames):
                    cell = alpha.crop((i*size, 0, (i+1)*size, size))
                    generated = paint(name, (i+.5)/frames, size).getchannel("A")
                    self.assertEqual(cell.tobytes(), generated.tobytes(), msg=f"regenerate {name} at frame {i}")
                    rect = cell.getbbox()
                    if rect:
                        self.assertGreater(min(rect[0], rect[1], size-rect[2], size-rect[3]), 0, (i, rect))
                        motion.add(cell.tobytes())
                    if name in CONTACTS:
                        center = cell.crop((size*.42, size*.34, size*.58, size*.66))
                        self.assertLess(ImageStat.Stat(center).mean[0], .56*255, (name, i))
                self.assertGreaterEqual(len(motion), frames-2)
                if not name.endswith("_flight"):
                    self.assertIsNone(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
