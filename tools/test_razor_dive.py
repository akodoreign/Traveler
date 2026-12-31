"""Native Razor's Edge contact probe. Run with --engine and an M001 formation."""
import argparse
import unittest

import numpy as np

from human_fit import read, frame
from razor_dive import BANK, HIT, generate


class Razor(unittest.TestCase):
    def test_packed_dive(self):
        self.assertEqual(generate(), read(BANK))


    def test_closed_grips_and_descent(self):
        key = BANK.removeprefix("resource/").removesuffix(".mot")
        for f in range(9, HIT + 5):
            world = frame(key, f)
            rod = world["weapon"]
            for side, along in (("N", -14.96), ("F", 1.83)):
                palm = np.array([-1.41, 2.81, -.70, 1.]) @ world["hand" + side]
                np.testing.assert_allclose(palm @ np.linalg.inv(rod), [0, along, 0, 1], atol=.08)
        points = []
        for f in range(30, HIT + 1):
            world = frame(key, f)
            points.append((np.array([0., 61.94, 0., 1.]) @ world["weapon"])[1])
        self.assertTrue(np.all(np.diff(points) < 0))
        self.assertLess(world["weapon"][1, 1], -.90)
        for foot in ("footN", "footF"):
            self.assertGreater(world[foot][3, 1], points[-1])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=int)
    opts = parser.parse_args()
    if opts.engine:
        from battle_pose_probe import probe
        probe("test_razor_dive", "razor", opts.engine, "apex drive impact leave draw ready".split())
    else:
        unittest.main()
