import hashlib
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import cleanup_rejected_previews as cleanup


class CleanupRejectedPreviewsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.preview = self.root / "candidate.png"
        self.preview.write_bytes(b"preview")
        self.record = {
            "status": "rejected",
            "kind": "non-map-preview",
            "path": "candidate.png",
            "sha256": hashlib.sha256(b"preview").hexdigest(),
        }

    def test_only_explicitly_rejected_preview_is_deleted(self):
        pending = self.root / "pending.png"
        pending.write_bytes(b"pending")
        records = [self.record, {"status": "pending", "path": "pending.png"}]
        self.assertEqual(cleanup.cleanup(self.root, records), ["candidate.png"])
        self.assertTrue(self.preview.exists())
        self.assertEqual(cleanup.cleanup(self.root, records, apply=True), ["candidate.png"])
        self.assertFalse(self.preview.exists())
        self.assertTrue(pending.exists())

    def test_changed_preview_and_map_are_preserved(self):
        self.preview.write_bytes(b"new work")
        with self.assertRaisesRegex(ValueError, "changed"):
            cleanup.cleanup(self.root, [self.record], apply=True)
        self.assertTrue(self.preview.exists())
        map_record = dict(self.record, kind="map")
        with self.assertRaisesRegex(ValueError, "separate review"):
            cleanup.cleanup(self.root, [map_record], apply=True)
        self.assertTrue(self.preview.exists())

    def test_unsafe_paths_abort_before_deletion(self):
        for path in ("..\\outside.png", "maps\\room.png", "project\\preview.png"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    cleanup.cleanup(self.root, [self.record, dict(self.record, path=path)], apply=True)
                self.assertTrue(self.preview.exists())

    def test_non_preview_assets_are_protected(self):
        asset = self.root / "model.glb"
        asset.write_bytes(b"model")
        with self.assertRaisesRegex(ValueError, "Not a preview image"):
            cleanup.cleanup(self.root, [dict(self.record, path="model.glb")], apply=True)
        self.assertTrue(asset.exists())

    def test_git_worktree_is_protected(self):
        subprocess.run(["git", "init", "--quiet", str(self.root)], check=True)
        with self.assertRaisesRegex(ValueError, "Git working tree"):
            cleanup.cleanup(self.root, [self.record], apply=True)
        self.assertTrue(self.preview.exists())

    def test_hardlinked_preview_is_protected(self):
        try:
            os.link(self.preview, self.root / "other.png")
        except OSError as exc:
            self.skipTest(f"Hard links unavailable: {exc}")
        with self.assertRaisesRegex(ValueError, "Hard-linked"):
            cleanup.cleanup(self.root, [self.record], apply=True)
        self.assertTrue(self.preview.exists())


if __name__ == "__main__":
    unittest.main()
