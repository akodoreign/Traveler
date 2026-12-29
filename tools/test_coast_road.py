"""Check coast geometry, UVs, ground coverage and the original non-road art."""
import unittest

import numpy as np

from borders.world import KIT, PRJ, read, smdl
from coast_road import TOWN, CLIFF, rebuild


class CoastRoad(unittest.TestCase):
    spec = TOWN

    @classmethod
    def setUpClass(cls):
        original = read(KIT + cls.spec.source)
        data = (PRJ / KIT / cls.spec.dest).read_bytes()
        cls.source, cls.fixed = smdl(original), smdl(data)
        cls.reproduced = rebuild(cls.spec, original) == data

    def test_descriptor_and_generation(self):
        pm = (PRJ / KIT / self.spec.source).with_suffix(".pm").read_text(encoding="utf8")
        self.assertIn('modeldata = "' + self.spec.dest + '"', pm)
        self.assertTrue(self.reproduced)

    def test_non_road(self):
        before, groups = self.source
        after, rebuilt = self.fixed
        self.assertEqual(len(groups), len(rebuilt))
        for i, tri in enumerate(groups):
            if i == self.spec.path:
                continue
            if i == self.spec.red:
                red = np.all(before[0][tri, 1] == self.spec.height, axis=1)
                self.assertEqual(int(red.sum()), 2*self.spec.paint)
                tri = tri[~red]
            for field, data in before.items():
                self.assertTrue(np.array_equal(data[tri], after[field][rebuilt[i]]), (i, field))

    def test_road_surface(self):
        ch, groups = self.fixed
        tri = groups[self.spec.path]
        points = ch[0][tri]
        self.assertTrue(np.all(points[:, :, 1] == self.spec.height))
        self.assertTrue(np.allclose(ch[4][tri], points[:, :, [0, 2]] / [self.spec.xsize/2, self.spec.zsize/2]))
        normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
        self.assertTrue(np.all(normals == [0., .25, 0.]))
        # Every exposed half-metre cell gets exactly two upward-facing triangles.
        cells = np.floor(points[:, :, [0, 2]].mean(axis=1) * 2).astype(int)
        n = np.zeros((self.spec.zsize, self.spec.xsize), int)
        np.add.at(n, (cells[:, 1], cells[:, 0]), 1)
        self.assertTrue(np.array_equal(n, self.coverage()))
        self.assertEqual(len(np.unique(np.sort(tri, axis=1), axis=0)), len(tri))

    def coverage(self):
        expected = np.zeros((56, 162), int)
        expected[13:, :] = 2
        expected[26:34, 34:50] = 0
        expected[26:32, 56:66] = 0
        expected[26:32, 72:82] = 0
        expected[13:15, 109] = 0
        return expected


class CliffRoad(CoastRoad):
    spec = CLIFF

    def coverage(self):
        return np.full((52, 132), 2)


if __name__ == "__main__":
    unittest.main()
