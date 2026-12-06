"""Exercise the menu presentation wrapper with a private headless runtime."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "_tools" / "rpgcobo-tool"


@unittest.skipUnless(os.name == "nt" and (ENGINE / "rpgcobo.exe").is_file(), "Windows runtime required")
class MenuPresentationTest(unittest.TestCase):
    def setUp(self):
        self.root = ROOT / (".rt-menu-test-" + uuid.uuid4().hex)
        self.root.mkdir()
        self.addCleanup(shutil.rmtree, self.root)
        self.project = self.root / "project"
        self.project.mkdir()
        for name in ("rpgcobo.exe", "sakanagl.dll", "boot.sk"):
            shutil.copyfile(ENGINE / name, self.root / name)
        shutil.copytree(ENGINE / "project" / "system", self.project / "system")
        plugin = self.project / "plugin" / "rokugan"
        plugin.mkdir(parents=True)
        shutil.copyfile(ENGINE / "project" / "plugin" / "rokugan" / "RokuganMenuUI.sk",
                        plugin / "RokuganMenuUI.sk")
        (self.project / "sakana.proj").write_text(
            '{"appname":"menutest","permission":{"file":[7],"addon":[1]}}', encoding="utf-8")
        (self.root / "profile.json").write_text(
            json.dumps({"profile": str(self.root), "source": str(ENGINE)}), encoding="utf-8")
        for name in ("os-temp", "roaming", "local"):
            (self.root / name).mkdir()
        self.env = os.environ.copy()
        self.env.update(TEMP=str(self.root / "os-temp"), TMP=str(self.root / "os-temp"),
                        APPDATA=str(self.root / "roaming"), LOCALAPPDATA=str(self.root / "local"))

    def run_script(self, script, expected):
        (self.project / "testplay.sk").write_text(script, encoding="utf-8")
        proc = subprocess.run([str(self.root / "rpgcobo.exe"), "-testplay"], cwd=self.root, env=self.env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        output = proc.stdout.decode("utf-8", errors="replace")
        self.assertIn(expected, output, output)
        self.assertNotIn("Exception in thread", output)

    def test_scoped_views_and_rebuilt_rows(self):
        script = (ROOT / "tools" / "test_menu_presentation.sk").read_text(encoding="utf-8")
        self.run_script(script, "[MENU TEST] scoped views and rebuilt rows OK")

    def test_headwear_choice_can_be_bound_and_changed(self):
        source = (ENGINE / "project" / "src" / "rpg" / "ui" / "SystemMenuUI.sk").read_text(encoding="utf-8")

        def declaration(name):
            start = source.index("local " + name + " = {")
            return source[start:source.index("\n};", start) + 3]

        script = """
::clientconf <- { game = { showheadwear = 1 } };
::ClientConfig <- { showHeadwear = @() ::clientconf.game.showheadwear };
%s
%s
if (headwearconf.type != "choice" || length(headwearconf.list) != 2) throw "invalid headwear choice";
headwearconf.set(0);
if (headwearconf.get() != 0) throw "headwear choice did not update";
printf("[MENU TEST] headwear choice OK\\n");
skExit(0);
""" % (declaration("onoffconf"), declaration("headwearconf"))
        self.run_script(script, "[MENU TEST] headwear choice OK")


if __name__ == "__main__":
    unittest.main()
