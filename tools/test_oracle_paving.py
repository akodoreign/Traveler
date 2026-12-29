"""Check the M438 street and every non-street triangle and vertex stream."""
import unittest

import numpy as np

from borders.world import KIT, PRJ, read, smdl
from oracle_paving import DEST, HEIGHT, ROAD, SCARLET, SOURCE, repair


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
        self.assertEqual(len(before), len(groups))
        for i, tri in enumerate(before):
            new = groups[i]
            if i == SCARLET:
                tri = tri[~top]
            if i == ROAD:
                tri = tri[~np.all(old[0][tri, 1] == HEIGHT, axis=1)]
                new = new[~np.all(ch[0][new, 1] == HEIGHT, axis=1)]
            for role, buf in old.items():
                np.testing.assert_array_equal(ch[role][new], buf[tri])

    def test_paving(self):
        ch, groups = self.new
        street = groups[ROAD]
        tri = street[np.all(ch[0][street, 1] == HEIGHT, axis=1)]
        ids = np.unique(tri)
        np.testing.assert_allclose(ch[4][ids], ch[0][ids][:, [0, 2]] / [84, 31])
        self.assertTrue(np.all(ch[8][ids] == [1, 0, 0, -1]))
        p = ch[0][tri]
        normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        self.assertTrue(np.all(normal == [0., .25, 0.]))
        self.assertEqual(len(np.unique(np.sort(tri, axis=1), axis=0)), len(tri))
        cells = np.floor(p[:, :, [0, 2]].mean(axis=1) * 2).astype(int)
        count = np.zeros((62, 168), int)
        np.add.at(count, (cells[:, 1], cells[:, 0]), 1)
        expected = np.zeros_like(count)
        expected[10:] = 2
        expected[27:33, 30:40] = 0
        expected[27:35, 60:74] = 0
        expected[27:34, 80:92] = 0
        expected[28:33, 102:109] = 0
        expected[27:34, 118:130] = 0
        expected[28:34, 132:140] = 0
        np.testing.assert_array_equal(count, expected)


if __name__ == "__main__":
    unittest.main()
