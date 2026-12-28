"""Check the snow garden floor seen in the M286 pond and porch closeups."""

import re
import unittest

import numpy as np

import human_fit as hf


class GardenSnow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = "resource/native_environment/"
        material = hf.read(folder + "m286_phoenix_overland.pm").decode("utf8")
        name = re.search(r'modeldata\s*=\s*"([^"]+)"', material)[1]
        model = hf.Mesh(hf.read(folder + name))
        points = model.stream[0].astype(float)
        # The materials have separate UVs. Count edges by position across them.
        cls.vertices, inverse = np.unique(points, axis=0, return_inverse=True)
        triangles = inverse.ravel()[np.concatenate(model.faces)]
        cls.top = triangles[cls.vertices[triangles, 1].min(axis=1) > 2.0]

    def test_no_cracks(self):
        edges = np.concatenate([self.top[:, [i, (i + 1) % 3]] for i in range(3)])
        pairs, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        self.assertLessEqual(counts.max(), 2)
        # Open edges are legal only on the map perimeter and the pond cutout.
        boundary = self.vertices[pairs[counts == 1]]
        for edge in boundary:
            x, z = edge[:, 0], edge[:, 2]
            outer = any((x == side).all() for side in (0, 46)) or any((z == side).all() for side in (0, 20))
            pond = ((x == 20).all() or (x == 25).all()) and z.min() >= 4 and z.max() <= 6.5
            pond |= ((z == 4).all() or (z == 6.5).all()) and x.min() >= 20 and x.max() <= 25
            self.assertTrue(outer or pond, f"Unmatched floor edge at {edge}")

    def test_top_winding_and_area(self):
        a, b, c = self.vertices[self.top].transpose(1, 0, 2)
        twice_area = np.cross(b - a, c - a)[:, 1]
        self.assertGreater(twice_area.min(), 0)
        self.assertAlmostEqual(twice_area.sum() / 2, 46 * 20 - 5 * 2.5, places=5)


if __name__ == "__main__":
    unittest.main()
