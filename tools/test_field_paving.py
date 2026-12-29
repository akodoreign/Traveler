"""Regression tests for bounded paving gaps and protected openings."""
import unittest
import numpy as np

from field_paving import close_level, cross


def sample(island=False, width=.1, floor=None, open_edge=False):
    points, faces = [], []

    def quad(x0, x1, z0, z1):
        j = len(points)
        points.extend(((x0,0.,z0), (x0,0.,z1), (x1,0.,z1), (x1,0.,z0)))
        faces.extend(((j,j+1,j+2), (j,j+2,j+3)))

    z = (0., .5-width/2, .5+width/2, 1.)
    for row in range(3):
        for col in range(3):
            if row == 1 and (col == 1 or (col == 0 and open_edge)):
                continue
            quad(col, col+1, z[row], z[row+1])
    if island:
        quad(1.45,1.55,.48,.52)
    data = {0:np.asarray(points)}
    total = 0.
    for _, xyz, _, _, cells in close_level(data, [np.asarray(faces)], 0., None, floor):
        a,b,c = xyz[cells][:,:,[0,2]].transpose((1,0,2))
        total += cross(c-a,b-a).sum()*.5
    return total


class Paving(unittest.TestCase):
    def test_enclosed_slit(self):
        self.assertAlmostEqual(sample(), .100)

    def test_island_keeps_entire_gap_open(self):
        self.assertEqual(sample(island=True), 0.)

    def test_open_boundary(self):
        self.assertEqual(sample(open_edge=True), 0.)

    def test_deliberate_square(self):
        self.assertEqual(sample(width=.5), 0.)

    def test_different_floor(self):
        self.assertEqual(sample(floor=np.ones((2,6))), 0.)
        self.assertAlmostEqual(sample(floor=np.zeros((2,6))), .100)


if __name__ == '__main__':
    unittest.main()
