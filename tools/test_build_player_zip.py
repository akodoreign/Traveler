"""Synthetic Git fixtures for the player ZIP builder (no native engine needed)."""
from pathlib import Path
import json
import subprocess
import tempfile
import unittest
import zipfile
import zlib

import build_player_zip as player


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.STDOUT)


class PlayerZipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.repo = cls.root / "repo"
        cls.repo.mkdir()
        git(cls.repo, "init", "-q")
        git(cls.repo, "config", "user.name", "Player archive fixture")
        git(cls.repo, "config", "user.email", "fixture@example.invalid")
        cls.engine = player.ENGINE
        entries = {name: b"fixture" for name in player.ROOT_FILES}
        entries.update({cls.engine + name: b"fixture" for name in player.REQUIRED_ENGINE})
        entries[cls.engine + "addon/traveler_fsr.dll"] = b"fsr"
        entries[cls.engine + "addon/amd_fidelityfx_upscaler_dx12.dll"] = b"amd"
        gen = "v" + "a" * 24
        pack = cls.engine + "project/rtpacks/" + gen + "/pack00000.pak"
        entries[pack] = b"pack"
        entries[cls.engine + "project/rtpacks/active.json"] = json.dumps({
            "generation": gen, "packs": {"pack00000.pak": [4, "fixture"]}}).encode()
        entries["version.json"] = b'{"version":467,"release":"1.06"}'
        entries["docs/playing.md"] = b"guide"
        entries["_art/source.png"] = b"developer artwork"
        entries["tools/generate.py"] = b"developer code"
        manifest = {}
        for name, data in entries.items():
            if player.managed(name):
                crc = zlib.crc32(data)
                manifest[name] = [crc - (1 << 32) if crc >= 1 << 31 else crc, len(data)]
        entries["rt_manifest.json"] = json.dumps({"version":467,"files":manifest}).encode()
        for name, data in entries.items():
            p = cls.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        git(cls.repo, "add", "--", ".")
        git(cls.repo, "commit", "-qm", "fixture release")
        cls.ref = git(cls.repo, "rev-parse", "HEAD").decode().strip()

    def test_exact_player_selection_and_dirty_tree_ignored(self):
        p = self.repo / (self.engine + "boot.sk")
        p.write_bytes(b"dirty developer edit")
        save = self.repo / (self.engine + "savedata/save001.bin")
        save.parent.mkdir(parents=True, exist_ok=True)
        save.write_bytes(b"private save")
        path = self.root / "player.zip"
        result = player.build_archive(self.repo, self.ref, path, level=1, progress=None)
        self.assertEqual(result["excluded_files"], 2)
        with zipfile.ZipFile(path) as z:
            self.assertEqual(z.read(self.engine + "boot.sk"), b"fixture")
            self.assertIn("docs/playing.md", z.namelist())
            self.assertNotIn("_art/source.png", z.namelist())
            self.assertNotIn("tools/generate.py", z.namelist())
            self.assertNotIn(self.engine + "savedata/save001.bin", z.namelist())

    def test_unknown_output_never_overwrites(self):
        path = self.root / "exists.zip"
        path.write_bytes(b"KEEP")
        with self.assertRaises(ValueError):
            player.build_archive(self.repo, self.ref, path, progress=None)
        self.assertEqual(path.read_bytes(), b"KEEP")

    def test_local_data_in_selected_tree_is_rejected(self):
        _, tree = player.committed_tree(self.repo, self.ref)
        name = self.engine + "savedata/save001.bin"
        tree[name] = player.Entry("100644", "bad", 1, name)
        with self.assertRaisesRegex(ValueError, "Local save"):
            player.select_player(tree)

    def test_symlink_rejected(self):
        _, tree = player.committed_tree(self.repo, self.ref)
        name = self.engine + "project/private-link"
        tree[name] = player.Entry("120000", "bad", 1, name)
        with self.assertRaisesRegex(ValueError, "Unsafe or nonregular"):
            player.select_player(tree)

    def test_corrupt_zip_content_detected_even_if_same_size(self):
        _, selected, managed = player.plan_release(self.repo, self.ref)
        bad = self.root / "bad.zip"
        with zipfile.ZipFile(bad, "w") as z:
            for name, entry in selected.items():
                original = git(self.repo, "cat-file", "blob", entry.oid)
                z.writestr(name, b"x" * len(original) if name == self.engine + "boot.sk" else original)
        with self.assertRaisesRegex(ValueError, "ZIP blob differs"):
            player.verify_archive(bad, selected, managed, progress=None)

    def test_bad_manifest_refused(self):
        # Commit the wrong manifest as a distinct fixture ref; base is immutable.
        manifest = self.repo / "rt_manifest.json"
        data = json.loads(manifest.read_bytes())
        data["files"][self.engine + "boot.sk"][1] = 999
        manifest.write_text(json.dumps(data), encoding="utf-8")
        git(self.repo, "add", "--", "rt_manifest.json")
        git(self.repo, "commit", "-qm", "bad manifest")
        with self.assertRaisesRegex(ValueError, "Managed release file"):
            player.plan_release(self.repo, "HEAD")


if __name__ == "__main__":
    unittest.main()
