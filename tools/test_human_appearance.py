import copy
import re
import unittest

from refresh_human_foes import MATCHES, RESOURCE, SKIN_TINT, read, validate
from vary_npc_outfits import plan


class HumanAppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.humans = read(RESOURCE / "native_human/index.json")
        cls.foes = read(RESOURCE / "native_foe/index.json")
        cls.tailoring = read(RESOURCE / "native_tailoring/index.json")
        cls.enemies = read(RESOURCE.parent / "data/enemy.json")

    def test_all_live_human_encounters_use_complete_portrait_models(self):
        validate(RESOURCE, self.humans, self.foes, self.tailoring, self.enemies)
        for key, donor in MATCHES.items():
            with self.subTest(key=key):
                self.assertEqual(self.humans[key]["base"], self.humans[donor]["base"])
                if key not in SKIN_TINT:
                    self.assertEqual(self.humans[key]["face"], self.humans[donor]["face"])
                    self.assertEqual((RESOURCE / "native_human" / (key + ".pm")).read_text(),
                                     (RESOURCE / "native_human" / (donor + ".pm")).read_text())

    def test_rejects_legacy_helmet_override_and_a100_defaults(self):
        humans = copy.deepcopy(self.humans)
        humans["EP129"]["hatFace"] = "EP129_face_under_kabuto"
        with self.assertRaisesRegex(ValueError, "legacy covered face"):
            validate(RESOURCE, humans, self.foes, self.tailoring, self.enemies)
        tailoring = copy.deepcopy(self.tailoring)
        tailoring["defaults"]["side_ryoichi"] = {"mesh": "A100"}
        with self.assertRaisesRegex(ValueError, "A100 NPC default"):
            validate(RESOURCE, self.humans, self.foes, tailoring, self.enemies)

    def test_outfit_plan_replaces_companion_npc_defaults_without_reshuffling(self):
        defaults = {
            "side_ryoichi": {"mesh": "A100"},
            "side_custom": {"mesh": "A124", "was": "A100", "palette": "bespoke"},
            "trav_rensei": {"mesh": "A100"},
            "side_miko": {"mesh": "A100"},
        }
        before = copy.deepcopy(defaults)
        replacements = plan(defaults)
        self.assertNotEqual(replacements["side_ryoichi"], "A100")
        self.assertEqual(replacements["side_miko"], "A209")
        self.assertNotIn("side_custom", replacements)
        self.assertNotIn("trav_rensei", replacements)
        self.assertEqual(defaults, before)
        self.assertEqual(plan(self.tailoring["defaults"]), {})
        self.assertEqual(self.tailoring["items"]["A100"]["mesh"], "A100")

    def test_ukita_uses_a_fitted_portrait_and_matching_body(self):
        ukita = self.humans["side_ukita"]
        donor = self.humans["side_h_guide"]
        self.assertEqual(ukita["base"], donor["base"])
        self.assertEqual(ukita["face"], donor["face"])
        for suffix in (".pm", ".mdl"):
            self.assertTrue((RESOURCE / "native_human" / (ukita["face"] + suffix)).is_file())
        self.assertEqual((RESOURCE / "native_human/side_ukita.pm").read_text(),
                         (RESOURCE / "native_human/side_h_guide.pm").read_text())

    def test_attached_parts_and_replacement_dyes_exist(self):
        for key, person in self.humans.items():
            if not self.foes.get(key, {}).get("human"):
                continue
            with self.subTest(key=key):
                body = (RESOURCE / "native_human" / (key + ".pm")).read_text()
                self.assertIn(f'modeldata = "{person["base"]}.mdl"', body)
                for part in ("face", "hatFace", "hat", "mask", "weapon"):
                    if not person.get(part):
                        continue
                    path = RESOURCE / "native_human" / (person[part] + ".pm")
                    self.assertTrue(path.is_file(), path)
                    for ref in re.findall(r'(?:modeldata|texture\d+)\s*=\s*"([^"]+)"', path.read_text()):
                        self.assertTrue((path.parent / ref).is_file(), (key, part, ref))
                clothing = self.tailoring["defaults"][key]
                self.assertNotIn("A100", clothing.get("palette", ""))
                for suffix in (".pm", ".mdl"):
                    self.assertTrue((RESOURCE / "native_tailoring" / (clothing["mesh"] + suffix)).is_file())
                if clothing.get("dyed"):
                    dye = clothing.get("palette", clothing["mesh"])
                    self.assertTrue((RESOURCE / "native_tailoring" / "tex" / clothing["clan"] /
                                     (dye + ".png")).is_file(), (key, dye))


if __name__ == "__main__":
    unittest.main()
