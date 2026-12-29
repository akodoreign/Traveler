"""Verify the live Crane room, its eight bookcases and the original Check events."""
import json
from pathlib import Path
import unittest

import numpy as np

import field_furniture as furniture
import field_library as library
import field_register


class ArchiveTests(unittest.TestCase):
    def test_room_is_repeatable(self):
        room = furniture.ENV / "m233_rs1_room"
        source = (room.with_suffix(".mdl").read_bytes(), room.with_suffix(".pm").read_bytes())
        self.assertEqual(source, library.generate(*source))
        self.assertEqual(source[1].count(b'archive_casework'), 1)

    def test_collision_footprints(self):
        cases = library.cases()
        verts = np.concatenate(cases.parts["ink"][0])
        self.assertTrue(np.isfinite(verts).all())
        self.assertGreaterEqual(verts[:, 1].min(), 1)
        self.assertLessEqual(verts[:, 1].max(), 3)
        inside = np.zeros(len(verts), dtype=bool)
        self.assertEqual(len(library.BAYS), 8)
        for x, z, n, side in library.BAYS:
            length = 2.5 if n == 3 else .75*n
            sx, sz = (.5, length) if side else (length, .5)
            here = (abs(verts[:, 0]-x) <= sx/2+.0001) & (abs(verts[:, 2]-z) <= sz/2+.0001)
            self.assertTrue(here.any())
            self.assertFalse((inside & here).any())
            inside |= here
        self.assertTrue(inside.all())

    def test_sealed_stacks(self):
        room = furniture.ENV / "m232_rs1_room"
        source = room.with_suffix(".mdl").read_bytes(), room.with_suffix(".pm").read_bytes()
        self.assertEqual(source, library.generate(*source, sealed=True))
        v = np.concatenate(library.cases(sealed=True).parts["ink"][0])
        self.assertTrue(np.isfinite(v).all())
        stairs = (v[:, 0]>=22.5)&(v[:, 0]<=24)&(v[:, 2]>=10.5)&(v[:, 2]<=12)
        self.assertTrue(stairs.any())
        self.assertLessEqual(v[stairs, 1].max(), 2.5)
        covered = stairs.copy()
        for x, z, n, _ in library.SEALED:
            w = (2.5 if n==3 else .75*n)/2
            here = (abs(v[:, 0]-x)<=w+.0001) & (abs(v[:, 2]-z)<=.2501)
            self.assertTrue(here.any())
            self.assertFalse((covered & here).any())
            covered |= here
        self.assertTrue(covered.all())
        self.assertGreaterEqual(v[:, 1].min(), 1.)
        self.assertLessEqual(v[:, 1].max(), 3.)
        for name, blob in furniture.encode("archive_register", field_register.bookrest()).items():
            self.assertEqual(blob, (furniture.ENV/name).read_bytes(), name)
        events = json.loads((furniture.ENV.parents[1]/"data/map.json").read_bytes())["M232"]["event"]
        self.assertEqual(events["#10#"]["mdlid"], "CE000")
        self.assertEqual(events["#15#"]["mdlid"], "EP216")
        self.assertEqual(events["#13#"]["mdlid"], "EP220")
        self.assertEqual(events["#14#"]["role"], "light")

    def test_furniture(self):
        for key, model in (("archive_lectern", furniture.lectern()), ("field_andon", furniture.lantern())):
            for name, blob in furniture.encode(key, model).items():
                self.assertEqual(blob, (furniture.ENV/name).read_bytes(), name)
        events = json.loads((furniture.ENV.parents[1]/"data/map.json").read_bytes())["M233"]["event"]
        for check, piece in ((3, 11), (4, 12), (6, 13)):
            a, b = events[f"#{check}#"], events[f"#{piece}#"]
            self.assertEqual(a["mdlid"], "CE000")
            self.assertEqual(b["mdlid"], "EP215")
            self.assertEqual(a["pos"][:2], b["pos"][:2])
            self.assertEqual(a["pos"][2]+1, b["pos"][2])
            self.assertTrue(a["page"])
        for light in (8, 10):
            self.assertEqual(events[f"#{light}#"]["role"], "light")
            self.assertEqual(events[f"#{light-1}#"]["mdlid"], "EP220")


if __name__ == "__main__":
    unittest.main()
