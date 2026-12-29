"""The guest house and boathouse timbers stand clear of their wall panels."""
import unittest

import numpy as np

from guest_house_posts import BOATHOUSE, ROOM, PROJECTION, finish, smdl


class GuestHouse(unittest.TestCase):
    def test_dressed_room(self):
        for path in (ROOM, BOATHOUSE):
            raw = path.read_bytes()
            self.assertEqual(finish(raw), raw)
            with self.assertRaises(ValueError):
                finish(raw[:-1])

    def test_timber_clearance(self):
        self.check_clearance(ROOM, 3, 20)
        self.check_clearance(BOATHOUSE, 1, 10)  # wider planks, fewer faces than the plaster

    def check_clearance(self, path, group, min_faces):
        channels, groups = smdl(path.read_bytes())
        wood, panels = (channels[0][groups[k]] for k in (0, group))
        for axis, wall, sign in ((0, 3, 1), (0, 13, -1), (2, 10, -1), (2, 5, -1)):
            # Sample the flat upright faces above the sill, below the lintel.
            for triangles, offset in ((wood, sign * PROJECTION), (panels, 0)):
                coords = triangles[:, :, axis]
                y = triangles[:, :, 1].mean(axis=1)
                flat = np.ptp(coords, axis=1) < 1e-6
                mask = flat & (abs(coords[:, 0] - wall) < .05) & (y > 1.55) & (y < 3.44)
                self.assertGreater(np.count_nonzero(mask), min_faces)
                np.testing.assert_allclose(coords[mask], wall + offset, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
