"""Regenerate the worn jade, then pose it on the actual EP133 battle rig."""
from pathlib import Path
import json
import unittest
import numpy as np

import human_fit as fit
import otamai_bindings as art


class JadeBindings(unittest.TestCase):
    def test_opponents(self):
        enemies=json.loads((fit.PROJECT/"data/enemy.json").read_bytes())
        wearers={k:(v["mdlid"],v["rt_chains"]) for k,v in enemies.items() if v.get("rt_chains")}
        self.assertEqual(wearers,dict.fromkeys(("E358","E360","E399"),("EP133",3)))

    def test_packed_chain_motion(self):
        clips=json.loads(fit.read("resource/native_foe/index.json"))["EP133"]["animap"]
        frames={f for c in clips if c["id"] in ("stand","fight","attack","magic","damage","guard")
                for f in range(c["st"],c["en"]+1)}
        self.assertGreater(len(frames),20)
        for i in (1,2,3):
            name,mesh,desc=art.build(i)
            prefix="resource/native_environment/"+name
            self.assertTrue(fit.read(prefix+".mdl")==mesh,name)
            self.assertEqual(fit.read(prefix+".pm"),desc)
            m=fit.Mesh(mesh)
            self.assertEqual(m.bones,["pelvis","chest","spine"])
            # Sixteen interlocking oval links. The third binding also carries the seal.
            pts=m.points
            self.assertEqual(len(pts)>16*960,i==3)
            centers=pts[:16*960].reshape(16,960,3).mean(axis=1)
            weights=m.weights()[:16*960].reshape(16,960,3).mean(axis=1)
            for f in frames:
                world=fit.frame("native_foe/EP133",f)
                self.assertTrue(set(m.bones)<=set(world))
                at=fit.skin(centers,weights,m.bones,world)
                distances=np.linalg.norm(at-np.roll(at,1,axis=0),axis=1)
                self.assertTrue(np.all((distances>2.)&(distances<7.)),(name,f,distances))


if __name__=="__main__":
    unittest.main()
