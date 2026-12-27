"""Verify Gendo's native responses against the existing encounter branches."""
import json
import re
import unittest

from PIL import Image, ImageStat

from reply_effects import DEST, paint, specs

PROJECT = DEST.parents[3]
PLUGIN = PROJECT / "plugin/rokugan"


def load(rel):
    return json.loads((PROJECT / rel).read_text(encoding="utf8"))


class ReplyEffects(unittest.TestCase):
    def test_gendo_gestures(self):
        skills = load("data/skill.json")
        profiles = load("resource/native_chara/ability/school-index.json")
        impact = (PLUGIN / "RokuganImpact.sk").read_text(encoding="utf8")
        table = impact.split("local replies = {", 1)[1].split("};", 1)[0]
        self.assertEqual(set(re.findall(r"\bS\d{3}\b", table)), {"S476", "S483"})
        for key, flag, shape, style in (("S476", "rt_interrogate", "iris", "accuse"),
                                         ("S483", "rt_bow", "crescent", "bow")):
            with self.subTest(key=key):
                sk, row = skills[key], profiles[key]
                self.assertTrue(sk[flag])
                self.assertEqual((sk["cmdtgt"], sk["elembits"], sk["atknum"]), (1, 0, [1, 1]))
                self.assertEqual((sk["atkact"]["id"], sk["atkact"]["atkdelay"]), ("atk_normal", 100))
                self.assertEqual((sk["hitact"]["id"], sk["hitact"]["hitefx"]), ("hit_normal", "FX023"))
                self.assertEqual((row["shape"], row["style"], row["phase"]), (shape, style, "attack"))
                self.assertFalse(row.get("travel") or row.get("asset"))
                self.assertIn(key+'={ flag="'+flag+'", shape="'+shape+'", style="'+style+'"', table)
        self.assertEqual(skills["S476"]["consume"], [1, 4])
        self.assertEqual(skills["S476"]["option"][0]["condid"], "K021")
        self.assertEqual(skills["S483"]["consume"], [0, 0])
        logic = impact.split("::Rokugan.replyCue <-", 1)[1].split("::Rokugan.impactEffect <-", 1)[0]
        self.assertIn('dmg.src.dataid == "P102"', logic)
        self.assertIn("cue.target != enemy", logic)
        self.assertIn("elementPath( replyRoot, kind )", logic)
        self.assertNotRegex(logic, r"\b(?:sleep|rnd|random|breakEnemy|pop|bark|playSound|putCondition)\b")
        self.assertNotIn("dmg.val", logic)

    def test_reply_follows_encounter(self):
        hazard = (PLUGIN / "RokuganHazard.sk").read_text(encoding="utf8")
        names = {name for name, *_ in specs()}
        self.assertEqual(names, {"discern", "unbind", "refuse", "spill"})
        def after(marker):
            return hazard.split(marker, 1)[1].split("\n};", 1)[0]

        ask = after("::Rokugan._rt_attack_interr <-")
        self.assertEqual(ask.count("this.replyCue("), 1)
        self.assertLess(ask.index('"SEEN THROUGH"'), ask.index("this.replyCue("))
        self.assertLess(ask.index("e.escaped = true"), ask.index("this.replyCue("))
        self.assertIn('e.escaped ? "unbind" : "discern"', ask)
        bow = after("::Rokugan._rt_attack_bow <-")
        self.assertEqual(bow.count("this.replyCue("), 2)
        marks = [bow.index(t) for t in ('"rt_kappa"', '"refuse"', ".broken) return;",
                                        '"BOWS BACK"', "this.breakEnemy(", '"spill"')]
        self.assertEqual(marks, sorted(marks))
        for part in (ask, bow):
            self.assertEqual(part.count('if( this["replyCue"] )'), part.count("this.replyCue("))

    def test_single_particle_budget(self):
        decoded = stored = 0
        for key, ms, width, n, size in specs():
            with self.subTest(key=key):
                ptd = DEST / f"{key}.ptd"
                data = ptd.read_text(encoding="utf8")
                self.assertEqual(data.count("ParticleGroupData()"), 1)
                self.assertIn(f'"/resource/efx/rt/reply/{key}.webp"', data)
                self.assertIn(f'"w":{width/2},"h":{width/2}', data)
                self.assertIn(f'"frame":[0,{n}]', data)
                self.assertIn(f'life = {ms}, life_spr = 0', data)
                self.assertIn('aimtype = 0', data)
                self.assertIn("num = 1\n", data)
                self.assertIn("blend = 1\n", data)
                self.assertLessEqual(width, 3.4)
                self.assertLess(ms, 600)
                image = DEST / f"{key}.webp"
                stored += image.stat().st_size + ptd.stat().st_size
                with Image.open(image) as strip:
                    self.assertEqual(strip.size, (n*size, size))
                    self.assertLessEqual(strip.width, 2048)
                    decoded += strip.width * strip.height * 4
        self.assertLess(decoded, 4*1024**2)
        self.assertLess(stored, 240*1024)

    def test_clipping_motion_and_silhouette(self):
        for key, _, _, n, size in specs():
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
                    self.assertGreater(min(box[0], box[1], size-box[2], size-box[3]), 5)
                    self.assertLess(ImageStat.Stat(cell).mean[0], .15*255)
                    center = cell.crop((.4*size, .3*size, .6*size, .65*size))
                    self.assertLess(ImageStat.Stat(center).mean[0], .10*255)
                self.assertEqual(len(seen), n-1)
                self.assertFalse(cell.getbbox())


if __name__ == "__main__":
    unittest.main()
