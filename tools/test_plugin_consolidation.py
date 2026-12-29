"""Structural tests: no duplicated helper definitions or arena load wrappers.

Native behavior is tested separately by tools/test_scene_helpers.sk in a
disposable game profile; this source test does not launch the engine.
"""
from pathlib import Path
import re
import unittest

PLUGIN = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/plugin/rokugan"
SCENES = {
    "RokuganHoju.sk": ("actor", "walk", "face", "place", "member", "joint", "turn", "prop"),
    "RokuganMagonojo.sk": ("actor", "walk", "face", "place", "member", "joint", "turn", "prop"),
    "RokuganPleasantEaves.sk": ("actor", "walk", "face", "place", "joint", "turn", "prop"),
    "RokuganQuarry.sk": ("actor", "walk", "face"),
    "RokuganUshimo.sk": ("actor", "walk", "face", "place", "member", "joint", "turn", "prop"),
}
ARENA = ("arenaSnapshot", "arenaRestore", "arenaBegin", "arenaActive",
         "arenaWon", "arenaStop", "arenaReport", "arenaFinish")


def read(name):
    return (PLUGIN / name).read_text(encoding="utf-8-sig")


class SceneConsolidationTests(unittest.TestCase):
    def test_all_shared_helpers_defined_once_and_loaded_first(self):
        util = read("RokuganUtil.sk")
        loader = read("plugin.sk")
        for name in {key for keys in SCENES.values() for key in keys}:
            shared = "scene" + name.capitalize()
            self.assertEqual(len(re.findall(r"::RTU\." + shared + r"\s*<-\s*function", util)), 1)
        for scene in SCENES:
            self.assertLess(loader.index('"/RokuganUtil.sk"'), loader.index('"/' + scene + '"'))

    def test_scene_helpers_are_aliases_not_duplicate_closures(self):
        for scene, names in SCENES.items():
            src = read(scene)
            for name in names:
                with self.subTest(scene=scene, helper=name):
                    self.assertRegex(src, r"\blocal\s+" + name + r"\s*=\s*::RTU\.scene" + name.capitalize() + r"\s*;")
                    self.assertNotRegex(src, r"\blocal\s+" + name + r"\s*=\s*function")

    def test_arena_has_one_owner_and_one_recovery_hook(self):
        field, boss, loader = (read(name) for name in ("RokuganField.sk", "RokuganBossChallenge.sk", "plugin.sk"))
        for helper in ARENA:
            self.assertNotRegex(field, r"::Rokugan\." + helper + r"\s*<-")
            self.assertEqual(len(re.findall(r"::Rokugan\." + helper + r"\s*<-\s*function", boss)), 1)
        self.assertEqual(loader.count('"/RokuganBossChallenge.sk"'), 1)
        self.assertNotIn("::RPGMain._rt_arena_loadGame <-", field)
        self.assertEqual(boss.count("::RPGMain._rt_arena_loadGame <-"), 1)


if __name__ == "__main__":
    unittest.main()
