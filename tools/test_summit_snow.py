"""Continuity across the torii approach and its snow-covered northern slope."""
import json
import re
import unittest

import numpy as np

import human_fit as hf


class SummitSnow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = "resource/native_environment/"
        cls.row = json.loads(hf.read(root + "index.json"))["M287"]
        pm = hf.read(root + cls.row["terrain"] + ".pm").decode("utf8")
        name = re.search(r'modeldata\s*=\s*"([^"]+)"', pm)[1]
        cls.mesh = hf.Mesh(hf.read(root + name))
        cls.points = cls.mesh.stream[0].astype(float)
        cls.trail, cls.ridge = cls.mesh.faces[2:4]

    def test_snow_surface(self):
        # The base and skirts sit below this surface. No edge should expose them.
        faces = np.concatenate([self.trail, self.ridge])
        points, inverse = np.unique(self.points, axis=0, return_inverse=True)
        triangles = inverse.ravel()[faces]
        edges = np.concatenate([triangles[:, [i, (i + 1) % 3]] for i in range(3)])
        pairs, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        self.assertEqual(counts.max(), 2)
        ends = points[pairs[counts == 1]][:, :, [0, 2]]
        on_perimeter = ((ends[:, 0] == 0) | (ends[:, 0] == [56, 23])) & (np.ptp(ends, axis=1) == 0)
        self.assertTrue(on_perimeter.any(axis=1).all())
        a, b, c = points[triangles].transpose(1, 0, 2)
        area = .5 * np.cross(b - a, c - a)[:, 1]
        self.assertGreater(area.min(), 0.)
        self.assertAlmostEqual(float(area.sum()), 56 * 23)
        ids = np.unique(self.trail)
        uv = self.mesh.stream[4][ids]
        np.testing.assert_allclose(uv, self.points[ids][:, [0, 2]] / [56, 23], atol=.0001)

    def test_pine_roots(self):
        ridge = self.points[np.unique(self.ridge)]
        trees = [a for a in self.row["placements"] if a[0].startswith("castle_snow_pine")]
        self.assertEqual(len(trees), 8)
        for _, x, y, z, scale, *_ in trees:
            with self.subTest(x=x, z=z):
                if z < 14:
                    self.assertLessEqual(z + 1.5 * scale, 14.)
                    ground = 2.019
                else:
                    self.assertGreaterEqual(z - 1.5 * scale, 14.)
                    heights = np.unique(ridge[(ridge[:, 0] == x) & (ridge[:, 2] == z), 1])
                    self.assertEqual(len(heights), 1)
                    ground = heights[0]
                self.assertLessEqual(y, ground)
                self.assertLess(ground - y, .085)


if __name__ == "__main__":
    unittest.main()
