"""Check element identity, flight coverage, atlas budgets and target visibility.

Run python -X utf8 -E tools/test_element_effects.py and the companion .sk bot.
"""
import json
import re
import unittest

from PIL import Image, ImageStat

from element_effects import DEST, FLIGHTS, HITS, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class ElementEffects(unittest.TestCase):
    def test_routes(self):
        source = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        source = source.split("local elements = {", 1)[1].split("};", 1)[0]
        rows = re.findall(r'(S\d{3})=\{ art="(\w+)"(?:, hand="(\w+)")?(, quick=true)? \}', source)
        self.assertEqual(len(rows), 26)
        self.assertEqual(len({row[0] for row in rows}), len(rows))
        self.assertEqual({row[1] for row in rows}, set(HITS))
        self.assertEqual({row[2] for row in rows if row[2]}, {"frost","silk","fire","void","gust"})
        self.assertEqual({row[1] for row in rows if row[2]}, set(FLIGHTS))
        profiles = {}
        for index in (PROJECT / "resource/native_chara/ability").glob("*-index.json"):
            profiles.update(json.loads(index.read_text(encoding="utf8")))
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        for key, impact, hand, quick in rows:
            with self.subTest(key=key, impact=impact):
                item, profile = skills[key], profiles.get(key, {})
                self.assertEqual(item["skilltype"], "attack")
                self.assertEqual(item["hitact"]["id"], "hit_normal")
                self.assertRegex(item["hitact"]["hitefx"], r"^FX(4\d\d|04[2367])$")
                self.assertEqual(bool(hand), bool(profile.get("travel") or quick))
                self.assertEqual(bool(quick), key in ("S077","S391"))
                if quick:
                    self.assertEqual(item["hitact"]["hitdelay"], 100)
                if hand:
                    folder = DEST if hand in ("frost","silk") else DEST.parent / "spell"
                    for ext in (".ptd",".webp"):
                        self.assertTrue((folder / (hand+ext)).is_file())

    def test_emitter_and_memory(self):
        total = 0
        for suffix in (".webp", ".ptd"):
            self.assertEqual({p.stem for p in DEST.glob("*"+suffix)}, {row[0] for row in specs()})
        for name, _, ms, width, frames, size, billboard in specs():
            with self.subTest(name=name):
                script = (DEST / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(script.count("with ParticleGroupData()"), 1)
                for line in [f'"/resource/efx/rt/element/{name}.webp"', f"life = {ms}, life_spr = 0",
                             f'"w":{width/2},"h":{width/2}', f'"frame":[0,{frames}]', "num = 1\n",
                             "localcoord = true", "blend = 1\n", f"aimtype = {int(billboard)}"]:
                    self.assertIn(line, script)
                with Image.open(DEST / f"{name}.webp") as image:
                    self.assertEqual(image.size, (frames*size, size))
                    self.assertLessEqual(image.width, 2160)
                    total += 4 * image.height * image.width
        self.assertLess(total, 38 * 1024**2)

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
                    if name in HITS:
                        center = cell.crop((size*.42, size*.34, size*.58, size*.66))
                        self.assertLess(ImageStat.Stat(center).mean[0], .40*255, (name, i))
                self.assertGreaterEqual(len(motion), frames-2)
                if not name.endswith("_flight"):
                    self.assertIsNone(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
