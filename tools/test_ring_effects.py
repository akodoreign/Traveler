"""Check five-Ring wards, curses and offensive items against native data.

Run python -X utf8 -E tools/test_ring_effects.py and its companion .sk bot.
"""
import json
import re
import unittest

from PIL import Image, ImageStat

from ring_effects import DEST, RINGS, GROUND, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class RingEffects(unittest.TestCase):
    def test_routes(self):
        source = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        registry = source.split("local ringArts = {", 1)[1].split("};", 1)[0]
        ground = source.split("local groundArts = {", 1)[1].split("};", 1)[0]
        self.assertEqual(set(re.findall(r'(\w+)=true', ground)), GROUND | {"repelled"})
        data = {}
        for db in ("skill", "item"):
            data.update(json.loads((PROJECT / f"data/{db}.json").read_text(encoding="utf8")))
        expected = set()
        for key, skill in data.items():
            kind = skill.get("skilltype")
            hit = skill.get("hitact", {})
            if hit.get("id") != "hit_normal":
                continue
            if key.startswith("I") and kind == "attack":
                expected.add(key)
            if key.startswith("S") and kind in ("buff", "debuff") and key not in ("S302","S305","S306"):
                if hit.get("hitefx") not in ("FX002","FX003","FX405"):
                    expected.add(key)
        rows = {}
        for bank, details in re.findall(r'(\w+)=\{([^}]+)\}', registry):
            entries = re.findall(r'([IS]\d{3})="(\w+)"', details)
            self.assertEqual([tag for _, tag in entries], RINGS[bank].split())
            for key, name in entries:
                self.assertNotIn(key, rows)
                rows[key] = name
                hit = data[key]["hitact"]
                if bank == "item":
                    self.assertEqual(data[key]["skilltype"], "attack")
                    self.assertEqual(hit["hitefx"], "FX016")
                else:
                    self.assertEqual(hit["hitefx"], "FX"+str(int(key[1:])+100))
                    for ext in (".ptd",".webp"):
                        self.assertTrue((DEST.parent / "spell" / (bank+ext)).is_file())
        self.assertEqual(set(rows), expected)
        self.assertEqual(len(rows), 71)
        self.assertEqual(len(set(rows.values())), 71)
        self.assertEqual(set(rows.values()) | {"repelled"}, {row[0] for row in specs()})
        timers = {entry[0]:entry[2] for entry in specs()}
        for key in ("S333", "S337", "S348", "S354", "S364", "S369", "S372", "S377", "I198"):
            self.assertLessEqual(timers[rows[key]], 540)

    def test_emitter_and_memory(self):
        total = 0
        for suffix in (".webp", ".ptd"):
            self.assertEqual({p.stem for p in DEST.glob("*"+suffix)}, {row[0] for row in specs()})
        for name, _, ms, width, frames, size in specs():
            with self.subTest(name=name):
                script = (DEST / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(script.count("with ParticleGroupData()"), 1)
                for line in [f'"/resource/efx/rt/rings/{name}.webp"', f"life = {ms}, life_spr = 0",
                             f'"w":{width/2},"h":{width/2}', f'"frame":[0,{frames}]', "num = 1\n",
                             "localcoord = true", "blend = 1\n", "aimtype = 0"]:
                    self.assertIn(line, script)
                with Image.open(DEST / f"{name}.webp") as image:
                    self.assertEqual(image.size, (frames*size, size))
                    self.assertLessEqual(image.width, 2048)
                    total += 4 * image.height * image.width
        self.assertLess(total, 37 * 1024**2)

    def test_visible_target_and_clear_tail(self):
        for name, _, _, _, frames, size in specs():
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
                    center = cell.crop((size*.42, size*.34, size*.58, size*.66))
                    self.assertLess(ImageStat.Stat(center).mean[0], .30*255, (name, i))
                self.assertGreaterEqual(len(motion), frames-2)
                self.assertIsNone(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
