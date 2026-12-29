"""Verify that both sides of the Council gate are walkable, with the docket alongside."""
import json
import unittest

import numpy as np
from borders.world import smdl
from court_entry import PROJECT, court


class CourtEntry(unittest.TestCase):
    def test_entry(self):
        gate=PROJECT/"resource/native_environment"
        name="isawa_court_entry"
        # Save the mesh with the production material table, without writing to the game.
        import court_frames
        from borders.mesh import smdl as encode, pm
        model=court()
        keys=list(model.parts)
        mdl,lo,hi=encode(model,keys)
        mats=[(k,.91,court_frames.TEX[k]) for k in keys]
        self.assertEqual((gate/(name+".mdl")).read_bytes(),mdl)
        self.assertEqual((gate/(name+".pm")).read_bytes().replace(b"\r\n",b"\n"),pm(name,lo,hi,mats).encode())
        for _,_,tex in mats:
            self.assertTrue((gate/"tex"/tex).is_file())
        attrs,groups=smdl(mdl)
        pts=attrs[0]
        self.assertTrue(np.isfinite(pts).all())
        self.assertLess(abs(pts[:,1].min()),.035)
        for g in groups:
            t=pts[g]
            # No triangle blocks the central walkable span of 1.6 m.
            self.assertFalse(np.any((t[:,:,1].min(1)<2.10)&(t[:,:,0].min(1)<.80)&(t[:,:,0].max(1)>-.80)))

    def test_docket(self):
        m=json.loads((PROJECT/"data/map.json").read_bytes())["M574"]["event"]
        self.assertEqual(m["#85#"]["pos"][:3],[40,4,50])
        self.assertEqual(m["#85#"]["dest"]["mapid"],"M653")
        self.assertEqual(m["#86#"]["pos"][:3],[42,4,48])
        self.assertIn("G1733",str(m["#86#"]["page"]))


if __name__=="__main__":
    unittest.main()
