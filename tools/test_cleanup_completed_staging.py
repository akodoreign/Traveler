import hashlib
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import cleanup_completed_staging as cleanup


class CompletedStagingCleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.stage = root / "stage"
        self.retained = root / "retained"
        self.stage.mkdir()
        self.retained.mkdir()
        self.source = self.stage / "M141.bw"
        self.copy = self.retained / "M141.bw"
        self.source.write_bytes(b"verified map")
        self.copy.write_bytes(b"verified map")
        self.record = {
            "path": "M141.bw",
            "retained_path": "M141.bw",
            "sha256": hashlib.sha256(b"verified map").hexdigest(),
        }
        self.receipt = {
            "status": "completed",
            "completion_evidence": "integration and retained copy verified",
            "files": [self.record],
        }

    def test_dry_run_and_explicit_deletion_preserve_retained_map(self):
        self.assertEqual(cleanup.cleanup(self.stage, self.retained, self.receipt), ["M141.bw"])
        self.assertTrue(self.source.exists())
        self.assertEqual(cleanup.cleanup(self.stage, self.retained, self.receipt, apply=True), ["M141.bw"])
        self.assertFalse(self.source.exists())
        self.assertEqual(self.copy.read_bytes(), b"verified map")

    def test_pending_or_unverified_work_is_not_deleted(self):
        for update in ({"status": "pending"}, {"completion_evidence": ""}):
            with self.subTest(update=update):
                with self.assertRaisesRegex(ValueError, "completion"):
                    cleanup.cleanup(self.stage, self.retained, dict(self.receipt, **update), apply=True)
                self.assertTrue(self.source.exists())

    def test_changed_retained_copy_aborts_all_deletions(self):
        extra = self.stage / "other.bw"
        extra.write_bytes(b"other")
        retained_extra = self.retained / "other.bw"
        retained_extra.write_bytes(b"changed")
        record = {"path": "other.bw", "retained_path": "other.bw",
                  "sha256": hashlib.sha256(b"other").hexdigest()}
        with self.assertRaisesRegex(ValueError, "changed"):
            cleanup.cleanup(self.stage, self.retained, dict(self.receipt, files=[self.record, record]), apply=True)
        self.assertTrue(self.source.exists())
        self.assertTrue(extra.exists())

    def test_changed_source_is_preserved(self):
        self.source.write_bytes(b"new work")
        with self.assertRaisesRegex(ValueError, "changed"):
            cleanup.cleanup(self.stage, self.retained, self.receipt, apply=True)
        self.assertEqual(self.source.read_bytes(), b"new work")

    def test_unsafe_duplicate_and_nested_paths_are_rejected(self):
        for path in ("..\\outside.bw", "rtpacks\\map.bw", "profiles\\map.bw"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    cleanup.cleanup(self.stage, self.retained,
                                    dict(self.receipt, files=[self.record, dict(self.record, path=path)]), apply=True)
                self.assertTrue(self.source.exists())
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            cleanup.cleanup(self.stage, self.retained, dict(self.receipt, files=[self.record, self.record]), apply=True)
        with self.assertRaisesRegex(ValueError, "separate"):
            cleanup.cleanup(self.stage, self.stage, self.receipt, apply=True)

    def test_git_worktree_and_hardlinks_are_protected(self):
        subprocess.run(["git", "init", "--quiet", str(self.stage)], check=True)
        with self.assertRaisesRegex(ValueError, "Git working tree"):
            cleanup.cleanup(self.stage, self.retained, self.receipt, apply=True)
        other = self.retained / "hardlink.bw"
        try:
            os.link(self.copy, other)
        except OSError as exc:
            self.skipTest(f"Hard links unavailable: {exc}")
        # A hard-linked source must be rejected even outside a Git working tree.
        with tempfile.TemporaryDirectory() as external:
            stage = Path(external)
            os.link(self.copy, stage / "M141.bw")
            with self.assertRaisesRegex(ValueError, "Hard-linked"):
                cleanup.cleanup(stage, self.retained, self.receipt, apply=True)


if __name__ == "__main__":
    unittest.main()
