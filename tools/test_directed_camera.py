"""Regression tests for competing shot directors and mismatched map offsets."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/plugin/rokugan"


class ShotContinuity(unittest.TestCase):
    def test_directed_focus_uses_map_offset(self):
        sites = 0
        for path in ROOT.glob("Rokugan*.sk"):
            source = path.read_text(encoding="utf8")
            if not any(t in source for t in ("q.focus", "q.aim", "camwork.toloc")):
                continue
            for shot in re.findall(r"\bsetCamerawork\(\s*\{([^}]+)\}", source):
                if "dpos" not in shot:
                    continue
                with self.subTest(plugin=path.name):
                    self.assertNotRegex(shot, r"\.y\s*-\s*0?\.9\s*,")
                    if 'map.camwork["yoffs"]' in shot:
                        sites += 1
                        if path.name != "RokuganForestRoad.sk":
                            self.assertIn("rtSceneShot=true", shot)
        self.assertGreater(sites, 80)

    def test_emote_cannot_steal_or_reset_a_directed_shot(self):
        source = (ROOT / "RokuganCloseup.sk").read_text(encoding="utf8")
        self.assertIn('cam.data["rtSceneShot"]', source)
        self.assertIn('scene.owner == st.mainevent && scene.aim', source)
        self.assertIn("if( directedShot()) zoom = null", source)
        self.assertIn("if( !directedShot()) try{ ::rpgstage.resetCamerawork", source)
        self.assertIn("if( !act && !zoom)", source)
        self.assertIn("this.closeupPlay( actor, act)", source)


if __name__ == "__main__":
    unittest.main()
