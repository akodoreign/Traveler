"""Protect the shared coastal road without altering scenery or movement."""
import unittest

import numpy as np

from borders.world import INDEX
from coast_verge import ORIGINAL, DEST, DESCRIPTOR, KIT, PRJ, read, repair, smdl


class CoastVerge(unittest.TestCase):
    def test_shared_model(self):
        for mid in ("M102", "M105"):
            self.assertEqual(INDEX[mid]["terrain"] + ".pm", DESCRIPTOR)
        self.assertIn('modeldata = "' + DEST + '"', (PRJ / KIT / DESCRIPTOR).read_text(encoding="utf8"))
        self.assertEqual(repair(read(KIT + ORIGINAL)), (PRJ / KIT / DEST).read_bytes())

    def test_projection(self):
        before, old = smdl(read(KIT + ORIGINAL))
        after, groups = smdl((PRJ / KIT / DEST).read_bytes())
        self.assertEqual(len(groups), len(old))
        for a, b in zip(groups, old):
            np.testing.assert_array_equal(a, b)
        ids = np.unique(groups[0])
        for channel, original in before.items():
            keep = np.ones(len(original), dtype=bool)
            if channel in (4, 8):
                keep[ids] = False
            np.testing.assert_array_equal(after[channel][keep], original[keep])
        uv, xyz = after[4][ids], after[0][ids]
        self.assertTrue(np.all((uv > 0) & (uv < 1)))
        self.assertTrue(np.all(after[8][ids] == [1, 0, 0, -1]))
        # Check all three triangle edges in the painted atlas. This catches
        # local stretching and mirrored fragments even inside the texture.
        tri = groups[0]
        edges = np.roll(tri, -1, axis=1)
        delta = after[0][edges] - after[0][tri]
        change = after[4][edges] - after[4][tri]
        np.testing.assert_allclose(change, delta[:, :, [0, 2]] * [16372 / 96, 4615 / 6.5] / 16384, atol=1.e-7)
        np.testing.assert_allclose(uv[:, 0] - 0.5, (xyz[:, 0] - 48) * 16372 / (96 * 16384), atol=1.e-7)


if __name__ == "__main__":
    unittest.main()
