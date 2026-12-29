"""Check the snow and gravel seams on the M285 road by the scholar’s house."""

import re
import unittest

import numpy as np

import human_fit as hf


class TreatyStreet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = "resource/native_environment/"
        material = hf.read(folder + "m285_phoenix_overland.pm").decode("utf8")
        name = re.search(r'modeldata\s*=\s*"([^"]+)"', material)[1]
        model = hf.Mesh(hf.read(folder + name))
        points = model.stream[0].astype(float)
        # The materials have separate UVs. Count edges by position across them.
        cls.vertices, inverse = np.unique(points, axis=0, return_inverse=True)
        triangles = inverse.ravel()[np.concatenate(model.faces)]
        cls.top = triangles[np.all(np.abs(cls.vertices[triangles, 1] - 2.01855) < .0001, axis=1)]

    def test_no_cracks(self):
        edges = np.concatenate([self.top[:, [i, (i + 1) % 3]] for i in range(3)])
        pairs, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        self.assertLessEqual(counts.max(), 2)
        boundary = self.vertices[pairs[counts == 1]]
        x, _, z = boundary.mean(axis=1).T
        road = (x > .001) & (x < 80.999) & (z > 8.5) & (z < 12.51)
        # The east building footprint starts at z=12 and has no road beneath it.
        building = (x >= 62.99) & (x <= 66.51) & (z >= 11.98)
        gaps = boundary[road & ~building]
        self.assertEqual(len(gaps), 0, f"Open street edges near {gaps[:4]}")

    def test_top_winding(self):
        a, b, c = self.vertices[self.top].transpose(1, 0, 2)
        twice_area = np.cross(b - a, c - a)[:, 1]
        self.assertGreater(twice_area.min(), 0)
        self.assertTrue(np.isfinite(twice_area).all())


if __name__ == "__main__":
    unittest.main()
