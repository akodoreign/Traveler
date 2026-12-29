"""Independently check every calcite base vertex against the installed cave floor."""
import contextlib
import io
import json
import unittest
from copy import deepcopy

import numpy as np

from egg_calcite import ENV, ANCHORS, heights, nearby, ridge_rows, settle, triangles


class Calcite(unittest.TestCase):
    def test_rebuild(self):
        maps = json.loads((ENV / "index.json").read_bytes())
        rebuilt = deepcopy(maps)
        with contextlib.redirect_stdout(io.StringIO()):
            settle(rebuilt)
        self.assertEqual(rebuilt, maps)

    def test_contact(self):
        maps = json.loads((ENV / "index.json").read_bytes())
        model = np.concatenate(list(triangles("scorp2_m_egg_calcite"))).reshape(-1, 3)
        base = np.unique(model[model[:, 1] <= .016], axis=0)
        self.assertGreater(len(base), 500)
        for mid, anchors in ANCHORS.items():
            d = maps[mid]
            rock = np.concatenate(list(triangles(d["terrain"])))
            rows = ridge_rows(d)
            self.assertEqual(len(rows), len(anchors))
            for i, (_, x, y, z, size, yaw) in enumerate(rows):
                with self.subTest(mid=mid, x=x, z=z):
                    for other in rows[:i]:
                        self.assertGreater(np.hypot(x-other[1], z-other[3]), .76*(size+other[4]))
                    for angle in (yaw, -yaw):
                        c, s = np.cos(angle), np.sin(angle)
                        pts = base[:, [0, 2]] @ [[c, -s], [s, c]] * size + [x, z]
                        surface = heights(nearby(rock, x, z, 1), pts)
                        gaps = y + size*base[:, 1] - surface
                        self.assertLessEqual(gaps.max(), .002)
                        self.assertLess(np.median(-gaps), .55*size)


if __name__ == "__main__":
    unittest.main()
