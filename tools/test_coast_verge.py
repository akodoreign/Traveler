"""Protect the shared coastal road without altering scenery or movement."""
import unittest

import numpy as np

from borders.world import INDEX
from coast_verge import ORIGINAL, DEST, DESCRIPTOR, KIT, read, repair, smdl


class CoastVerge(unittest.TestCase):
    def test_shared_model(self):
        for mid in ("M102", "M105"):
            self.assertEqual(INDEX[mid]["terrain"] + ".pm", DESCRIPTOR)
        self.assertIn('modeldata = "' + DEST + '"', read(KIT + DESCRIPTOR).decode("utf8"))
        self.assertEqual(repair(read(KIT + ORIGINAL)), read(KIT + DEST))

    def test_no_open_edges_beside_the_road(self):
        before, _ = smdl(read(KIT + ORIGINAL))
        after, groups = smdl(read(KIT + DEST))
        tri = groups[0]
        # Count by position, including edges whose triangles use separate UV indices.
        points, ids = np.unique(after[0][tri].reshape(-1, 3), axis=0, return_inverse=True)
        ids = ids.reshape(-1, 3)
        edges = np.stack((ids, np.roll(ids, -1, axis=1)), axis=2).reshape(-1, 2)
        pairs, uses = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        ends = points[pairs]
        band = ((ends[:, :, 2] > 12) & (ends[:, :, 2] < 13)).all(axis=1)
        self.assertTrue(band.any())
        np.testing.assert_array_equal(uses[band], 2)
        for mesh in (before, after):
            a, b, c = mesh[0][tri].transpose(1, 0, 2)
            self.assertTrue(np.all(np.cross(b-a, c-a)[:, 1] > 0))

    def test_projection(self):
        before, old = smdl(read(KIT + ORIGINAL))
        after, groups = smdl(read(KIT + DEST))
        self.assertEqual(len(groups), len(old))
        for a, b in zip(groups, old):
            np.testing.assert_array_equal(a, b)
        ids = np.unique(groups[0])
        turf = ids[before[0][ids, 1] == 2.091796875]
        for channel, original in before.items():
            keep = np.ones(len(original), dtype=bool)
            if channel in (4, 8):
                keep[ids] = False
            if channel in (0, 1):
                keep[turf] = False
            np.testing.assert_array_equal(after[channel][keep], original[keep])
        uv, xyz = after[4][ids], after[0][ids]
        self.assertTrue(np.all((uv > 0) & (uv < 1)))
        normal, tangent = after[1][ids], after[8][ids, :3]
        self.assertTrue(np.all(after[8][ids, 3] == -1))
        self.assertTrue(np.all(normal[:, 1] > .95) and np.all(tangent[:, 0] > .95))
        np.testing.assert_allclose((normal*tangent).sum(axis=1), 0, atol=4.e-5)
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
