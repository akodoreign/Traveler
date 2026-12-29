"""Check both terrain meshes and preserve every material outside the ash."""
import unittest

import numpy as np

from oracle_ash import TILES, KIT, PRJ, read, smdl, install


class AshLayers(unittest.TestCase):
    def test_rebuild(self):
        install()

    def test_terrain(self):
        for _, source, target, _ in TILES:
            with self.subTest(model=source):
                before, old = smdl(read(KIT + source + ".mdl"))
                after, groups = smdl((PRJ / KIT / (target + ".mdl")).read_bytes())
                self.assertEqual(len(groups), len(old))
                for a, b in zip(old, groups):
                    np.testing.assert_array_equal(a, b)
                ids = np.unique(groups[0])
                for key, data in before.items():
                    mask = np.ones(len(data), dtype=bool)
                    if key in (4, 8):
                        mask[ids] = False
                    np.testing.assert_array_equal(data[mask], after[key][mask])
                if 8 in before:
                    self.assertTrue(np.all(after[8][ids] == [1, 0, 0, 1]))
                uv, pos = after[4][ids], before[0][ids]
                np.testing.assert_allclose(uv * [4.6, -4.6] + [0, 4.6], pos[:, [0, 2]], atol=5e-6)
                self.assertGreater(np.abs(before[4][ids]).max(), 10000)
                self.assertLess(np.abs(uv).max(), 19)


if __name__ == "__main__":
    unittest.main()
