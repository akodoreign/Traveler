"""Verify that only street shading and material assignment changed in M438."""
import unittest

import numpy as np

from oracle_paving import DEST, HEIGHT, KIT, PRJ, ROAD, SCARLET, SOURCE, read, repair, smdl


class OracleStreet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = read(KIT + SOURCE + ".mdl")
        dst = (PRJ / KIT / DEST).read_bytes()
        cls.reproduced = repair(src) == dst
        cls.old = smdl(src)
        cls.new = smdl(dst)

    def test_model(self):
        self.assertTrue(self.reproduced)
        pm = (PRJ / KIT / (SOURCE + ".pm")).read_text(encoding="utf8")
        self.assertIn('modeldata = "' + DEST + '"', pm)

    def test_street(self):
        ch, groups = self.new
        old, before = self.old
        top = np.all(old[0][before[SCARLET], 1] == HEIGHT, axis=1)
        self.assertEqual(int(top.sum()), 20)
        for i, tri in enumerate(before):
            if i == SCARLET:
                tri = tri[~top]
            if i == ROAD:
                tri = np.concatenate((tri, before[SCARLET][top]))
            np.testing.assert_array_equal(groups[i], tri)
        street = groups[ROAD]
        ids = np.unique(street[np.all(ch[0][street, 1] == HEIGHT, axis=1)])
        np.testing.assert_allclose(ch[4][ids], ch[0][ids][:, [0, 2]] / [84, 31])
        self.assertTrue(np.all(ch[8][ids] == [1, 0, 0, -1]))
        for role, buf in old.items():
            keep = np.ones(len(buf), dtype=bool)
            if role in (4, 8):
                keep[ids] = False
            if role == 2:
                keep[before[SCARLET][top]] = False
            np.testing.assert_array_equal(ch[role][keep], buf[keep])


if __name__ == "__main__":
    unittest.main()
