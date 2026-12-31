"""Validate every packed personal victory bank. --engine samples the eight live rigs."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

import celebration_cloth as cloth
import human_fit as hf
import motfile


class VictoryCloth(unittest.TestCase):
    def test_hip_tracks(self):
        index = json.loads(hf.read(cloth.ROOT+"index.json"))
        names = sorted(k for k in hf.packs()[1] if k.startswith(cloth.ROOT) and k.endswith(".mot"))
        self.assertGreaterEqual(len(names), 20)
        bind = hf.bind()
        for path in names:
            with self.subTest(bank=path):
                parts, _ = cloth.split(hf.read(path))
                self.assertEqual(set(parts), set(bind))
                lo, hi = parts["pelvis"][:2]
                frames = {i for s in cloth.groups(index, Path(path).stem)
                          if lo <= s["st"] <= s["en"] <= hi for i in range(s["st"], s["en"]+1)}
                self.assertEqual(frames, set(range(lo, hi+1)))
                for name in cloth.PANELS:
                    parent = "pelvis" if name.endswith("a") else name[:-1]+"a"
                    r = motfile._In(parts[name][2])
                    self.assertEqual(r.t(), name)
                    r.b()
                    self.assertEqual(r.b()-1, parts[parent][2][2+len(parent)])
                    self.assertFalse(r.b())
                    np.testing.assert_allclose(np.array([r.f() for _ in range(16)]).reshape(4,4), bind[name])
                    r.f()
                    start, end, keys = motfile._timeline(r)
                    self.assertEqual((start,end), (lo,hi))
                    self.assertTrue(np.isfinite([k["p"]+k["q"]+k["s"] for k in keys]).all())
                    if parent == "pelvis":
                        anchor = (bind[name] @ np.linalg.inv(bind[parent]))[3,:3]
                        delta = np.array([k["p"] for k in keys])-anchor
                        self.assertLess(np.max(np.abs(delta)), .015, name)


if __name__ == "__main__":
    if sys.argv[1:] == ["--engine"]:
        from battle_pose_probe import probe
        probe("test_celebration_cloth", "waist", 3, ["first", "second"])
    else:
        unittest.main()
