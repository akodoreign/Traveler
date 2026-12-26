"""Area attacks, timed projectile coverage and single-tile memory budget."""
import json
import re
import unittest

from PIL import Image, ImageStat

from volley_effects import DEST, FEET, FLIGHTS, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


class VolleyEffects(unittest.TestCase):
    def test_routes(self):
        source = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        registry = source.split("local volleyArts = {", 1)[1].split("};", 1)[0]
        ground = source.split("local volleyGround = {", 1)[1].split("};", 1)[0]
        self.assertEqual(set(re.findall(r'(\w+)=true', ground)), FEET)
        skills = json.loads((PROJECT / "data/skill.json").read_text(encoding="utf8"))
        profiles = {}
        for bank in ("school", "support", "spell"):
            path = PROJECT / f"resource/native_chara/ability/{bank}-index.json"
            profiles.update(json.loads(path.read_text(encoding="utf8")))
        expected = {k for k, s in skills.items() if s.get("skilltype") == "attack" and
                    s.get("hitact", {}).get("hitefx") in ("FX404","FX458","FX463","FX479") and
                    not 300 <= int(k[1:]) < 400}
        names, flights = {}, set()
        for key, details in re.findall(r'(S\d{3})=\{([^}]+)\}', registry):
            name = re.search(r'art="(\w+)"', details)[1]
            self.assertNotIn(key, names)
            names[key] = name
            skill = skills[key]
            hand = re.search(r'hand="(\w+)"', details)
            self.assertEqual(bool(hand), bool(skill.get("rt_hire")) or key == "S147")
            self.assertEqual("quick=true" in details, key == "S111")
            self.assertEqual("still=true" in details, key == "S147")
            self.assertEqual(skill["hitact"]["id"], "hit_normal")
            self.assertEqual(skill["atkact"]["id"], "noop")
            self.assertEqual(skill["hitact"]["hitdelay"], 100)
            if hand:
                for ext in (".ptd", ".webp"):
                    self.assertTrue((DEST.parent / "spell" / (hand[1]+ext)).is_file())
                self.assertEqual(profiles[key]["phase"], "attack")
                self.assertEqual(bool(profiles[key].get("travel")), key != "S147")
            if skill.get("rt_hire") or key == "S111":
                flights.add(name)
        self.assertEqual(set(names), expected)
        self.assertEqual(len(set(names.values())), 23)
        self.assertEqual(flights, set(FLIGHTS))
        emissions = set(names.values()) | {f"{s}_flight" for s in flights}
        emissions.update(f"faces{n}" for n in (2,3,4,5))
        self.assertEqual(emissions, {spec[0] for spec in specs()})

    def test_emitter_and_memory(self):
        total = 0
        for suffix in (".webp", ".ptd"):
            self.assertEqual({p.stem for p in DEST.glob("*"+suffix)}, {row[0] for row in specs()})
        for name, _, ms, width, frames, size in specs():
            with self.subTest(name=name):
                script = (DEST / f"{name}.ptd").read_text(encoding="utf8")
                self.assertEqual(script.count("with ParticleGroupData()"), 1)
                for line in [f'"/resource/efx/rt/volley/{name}.webp"', f"life = {ms}, life_spr = 0",
                             f'"w":{width/2},"h":{width/2}', f'"frame":[0,{frames}]', "num = 1\n",
                             "localcoord = true", "blend = 1\n", "aimtype = 0"]:
                    self.assertIn(line, script)
                with Image.open(DEST / f"{name}.webp") as image:
                    self.assertEqual(image.size, (frames*size, size))
                    self.assertLessEqual(image.width, 2048)
                    total += 4 * image.height * image.width
        self.assertLess(total, 27 * 1024**2)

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
                    if not name.endswith("_flight"):
                        self.assertLess(ImageStat.Stat(center).mean[0], .30*255, (name, i))
                self.assertGreaterEqual(len(motion), frames-2)
                self.assertEqual(bool(cell.getbbox()), name.endswith("_flight"))


if __name__ == "__main__":
    unittest.main()
