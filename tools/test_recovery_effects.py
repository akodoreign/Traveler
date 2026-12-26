"""Check recovery routes, atlas coverage and target visibility.

Run python -X utf8 -E tools/test_recovery_effects.py and the companion .sk bot.
"""
import json
import re
import unittest

from PIL import Image, ImageStat

from recovery_effects import DEST, READY, animate, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class RecoveryEffects(unittest.TestCase):
    def test_routes(self):
        source = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")

        def registry(name):
            block = source.split("local "+name+" = {", 1)[1].split("};", 1)[0]
            entries = re.findall(r'(\w+)="(\w+)"', block)
            self.assertEqual(len(entries), len(dict(entries)))
            return dict(entries)

        rows = registry("remedies")
        hands = registry("remedyHands")
        casts = registry("remedyCasts")
        self.assertEqual(set(rows.values()), {row[0] for row in specs()} - READY.keys())
        self.assertEqual(set(hands), set(rows.values()))
        self.assertEqual(set(casts.values()), set(READY))
        for hand in set(hands.values()):
            for ext in (".ptd", ".webp"):
                self.assertTrue((DEST.parent / "spell" / (hand+ext)).is_file())

        skills = {}
        for db in ("skill", "item"):
            skills.update(json.loads((PROJECT / f"data/{db}.json").read_text(encoding="utf8")))
        expected = set()
        charges = set()
        for key, skill in skills.items():
            kind = skill.get("skilltype")
            hit = skill.get("hitact", {})
            if kind == "heal" or (kind == "buff" and hit.get("hitefx") in ("FX002", "FX003", "FX405")):
                expected.add(key)
            if key in rows:
                self.assertEqual(hit["id"], "hit_normal")
                if skill["useact"].get("useefx"):
                    self.assertEqual(skill["useact"]["useefx"], "FX063")
                    self.assertIn(skill["useact"]["id"], ("use_charge", "use_darkcharge"))
                    charges.add(rows[key])
        self.assertEqual(set(rows), expected - {"S300", "S305"})  # already in the kami bank
        self.assertEqual(charges, set(casts))
        self.assertEqual(len(rows), 144)
        self.assertEqual(sum(k.startswith("I") for k in rows), 50)
        for key in ("S043", "S394", "S616", "S190", "I016", "I460", "I461"):
            self.assertEqual(skills[key]["remconds"] & 1, 1)

    def test_emitter_and_memory(self):
        total = 0
        for suffix in (".webp", ".ptd"):
            self.assertEqual({p.stem for p in DEST.glob("*"+suffix)}, {row[0] for row in specs()})
        for name, _, ms, width, frames, size, color in specs():
            with self.subTest(name=name):
                script = (DEST / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(script.count("with ParticleGroupData()"), 1)
                for line in [f'"/resource/efx/rt/recovery/{name}.webp"', f"life = {ms}, life_spr = 0",
                             f'"w":{width/2},"h":{width/2}', f'"frame":[0,{frames}]', "num = 1\n",
                             "localcoord = true", "blend = 1\n", f"aimtype = 0"]:
                    self.assertIn(line, script)
                with Image.open(DEST / f"{name}.webp") as image:
                    self.assertEqual(image.size, (frames*size, size))
                    self.assertLessEqual(image.width, 2048)
                    total += 4 * image.height * image.width
        self.assertLess(total, 34 * 1024**2)

    def test_visible_target_and_clear_tail(self):
        for name, _, _, _, frames, size, _ in specs():
            with self.subTest(name=name), Image.open(DEST / f"{name}.webp") as image:
                alpha = image.getchannel("A")
                motion = set()
                for i in range(frames):
                    cell = alpha.crop((i*size, 0, (i+1)*size, size))
                    generated = animate(name, (i+.5)/frames, size).getchannel("A")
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
