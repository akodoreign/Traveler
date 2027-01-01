"""Exercise Journal filters against the native Squirrel runtime."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "_tools" / "rpgcobo-tool"


@unittest.skipUnless(os.name == "nt" and (ENGINE / "rpgcobo.exe").is_file(), "Windows runtime required")
class JournalSortingTest(unittest.TestCase):
    def test_registered_quests_have_target_locations(self):
        plugin = ENGINE / "project" / "plugin" / "rokugan"
        manual = (plugin / "RokuganJournal.sk").read_text(encoding="utf-8").split("local has =", 1)[0]
        generated = (plugin / "RokuganJournalData.sk").read_text(encoding="utf-8")
        marker = (plugin / "RokuganMarkerData.sk").read_text(encoding="utf-8").split("::Rokugan.MK_QUEST <- {", 1)[1]
        marker = marker.split("};", 1)[0]
        quest_ids = set(re.findall(r"\bid\s*=\s*(\d+),\s*who\s*=", manual + generated))
        # the v171 regional journey (open G1801) is routed by RokuganMarker.sk mkGoal itself, not MK_QUEST
        quest_ids -= set(re.findall(r'\bid\s*=\s*(\d+),\s*who\s*=\s*\w+,\s*title\s*=\s*"[^"]*",\s*open\s*=\s*\["G1801"\]',
                                    manual))
        locations = {key: json.loads(row) for key, row in re.findall(r"\[(\d+)\]\s*=\s*(\[.*?\])", marker)}
        # These postgame jobs move with the player. Both displays must use their registered provider.
        registry = (plugin / "plugin.sk").read_text(encoding="utf-8")
        journal = (plugin / "RokuganJournal.sk").read_text(encoding="utf-8")
        compass = (plugin / "RokuganMarker.sk").read_text(encoding="utf-8")
        for key, file, function in (("17", "FallenMaps", "fallenGoal"),
                                    ("18", "TwelfthName", "payrollGoal"),
                                    ("19", "Supper", "supperGoal")):
            with self.subTest(quest=key):
                script = "Rokugan" + file + ".sk"
                self.assertIn(key, quest_ids)
                self.assertIn('"/' + script + '"', registry)
                self.assertIn("::Rokugan." + function + " <- function(", (plugin / script).read_text(encoding="utf-8"))
                self.assertRegex(journal, rf"q\.id\s*==\s*{key}\b.*\bthis\.{function}\(")
                self.assertRegex(compass, rf"\btid\s*==\s*{key}\b.*\breturn this\.{function}\(")
                quest_ids.remove(key)
        self.assertFalse(quest_ids - locations.keys(), f"quests without target maps: {sorted(quest_ids - locations.keys())}")
        for key in quest_ids:
            self.assertGreaterEqual(len(locations[key]), 4, key)
            self.assertTrue(locations[key][0] and locations[key][3], key)

    def test_eligibility_counts_and_tracking(self):
        root = ROOT / (".rt-journal-test-" + uuid.uuid4().hex)
        root.mkdir()
        self.addCleanup(shutil.rmtree, root)
        project = root / "project"
        project.mkdir()
        for name in ("rpgcobo.exe", "sakanagl.dll", "boot.sk"):
            shutil.copyfile(ENGINE / name, root / name)
        shutil.copytree(ENGINE / "project" / "system", project / "system")
        (project / "sakana.proj").write_text(
            '{"appname":"journaltest","permission":{"file":[7],"addon":[1]}}', encoding="utf-8")
        (root / "profile.json").write_text(
            json.dumps({"profile": str(root), "source": str(ENGINE)}), encoding="utf-8")
        source = (ENGINE / "project" / "plugin" / "rokugan" / "RokuganJournal.sk").read_text(encoding="utf-8")
        (project / "journal_helpers.sk").write_text(source.split("local journalUI = function", 1)[0], encoding="utf-8")
        marker = (ENGINE / "project" / "plugin" / "rokugan" / "RokuganMarker.sk").read_text(encoding="utf-8")
        (project / "marker_helpers.sk").write_text(marker.split("::Rokugan.mkGoal <-", 1)[0], encoding="utf-8")
        shutil.copyfile(ROOT / "tools" / "test_journal_sorting.sk", project / "testplay.sk")
        for name in ("os-temp", "roaming", "local"):
            (root / name).mkdir()
        env = os.environ.copy()
        env.update(TEMP=str(root / "os-temp"), TMP=str(root / "os-temp"),
                   APPDATA=str(root / "roaming"), LOCALAPPDATA=str(root / "local"))
        proc = subprocess.run([str(root / "rpgcobo.exe"), "-testplay"], cwd=root, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        output = proc.stdout.decode("utf-8", errors="replace")
        self.assertIn("[JOURNAL TEST] eligibility, counts and tracking OK", output, output)
        self.assertNotIn("Exception in thread", output)


if __name__ == "__main__":
    unittest.main()
