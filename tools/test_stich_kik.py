"""Only EP357 loses the near hand. Squeak and the warrior use their original faces."""
from pathlib import Path
import numpy as np
import unittest
import human_fit as h
import stich_kik as g


class NezumiGuide(unittest.TestCase):
    def test_guide(self):
        original=g.source()
        tri,kept,lip=g.band(original)
        self.assertEqual(len(original.faces[0]),64138)
        self.assertEqual(len(kept),62067)
        self.assertEqual(len(lip),45)
        other=original.bones.index("arm-1")
        for source in (original.faces[0],kept):
            used=original.weights()[:,other]>.85
            far=source[used[source].all(1)]
            if source is kept:np.testing.assert_array_equal(far,hand)
            else:hand=far
        changed=original.under(tri)
        np.testing.assert_array_equal(changed.weights(),original.weights())
        np.testing.assert_array_equal(changed.points,original.points)
        np.testing.assert_array_equal(changed.faces[0],kept)

    def test_weave(self):
        first=g.assets()
        self.assertEqual(first,g.assets())
        self.assertEqual(len(first),3)
        for name,raw in first.items():
            self.assertEqual(raw,(h.PROJECT/"resource/native_environment"/name).read_bytes())
        mesh=h.Mesh(first[g.WRAP+".mdl"])
        self.assertEqual(mesh.bones,g.source().bones)
        self.assertTrue(np.all(mesh.weights()[:,mesh.bones.index("arm1")]==1.))
        f=mesh.faces[0]
        self.assertTrue(np.isfinite(mesh.points).all() and f.max()<len(mesh.points))
        pairs=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
        np.testing.assert_array_equal(np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True)[1],2)
        self.assertLess(mesh.points[:,2].max(),-10.)
        self.assertGreater(mesh.points[:,1].min(),37.)


if __name__=="__main__":unittest.main()
