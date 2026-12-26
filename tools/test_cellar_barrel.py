"""Cask reconstruction and native trigger, hand contact and exit checks."""
from copy import deepcopy
from pathlib import Path
import json
import math
import re
import sys
import unittest

import cellar_barrel as cask

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"


class CellarTests(unittest.TestCase):
    def test_installed(self):
        maps = json.loads((PROJECT/"data/map.json").read_bytes())
        installed = maps["M153"]["event"]["#10#"]
        seq = installed["page"][0]["cmdblock"][0]["cmdblocks"][0]
        before = deepcopy(installed)
        moves = [c for c in seq if "cellarBeat" in c.get("code","")]
        self.assertEqual([c["code"] for c in moves],
                         [f'::Rokugan.cellarBeat("{k}");' for k in ("near","break","lift","lower","back","end")])
        for c in moves:
            i=seq.index(c)
            if c != moves[-1]:
                self.assertEqual(seq[i+1]["cmd"], "cmd_wait")
                del seq[i+1]
            del seq[i]
        self.assertEqual(seq[0]["lvar"],"G275")
        self.assertIn("laughter",seq[8]["text"])
        cask.stage(maps)
        cask.stage(maps)
        self.assertEqual(installed,before)

    def test_cask(self):
        files = cask.build()
        self.assertEqual(len(files),8)
        for name,data in files.items():
            self.assertEqual((PROJECT/"resource/native_environment"/name).read_bytes(),data)

    def test_contact_motion(self):
        from motfile import load
        from drop_soup_motion import local_matrix
        import numpy as np
        src = PROJECT/"resource/native_environment/hida_reach.mot"
        self.assertEqual(src.read_bytes(),cask.reach_motion(PROJECT))
        parts = load(src)["parts"]
        town = load(PROJECT/"resource/native_chara/town.mot")["parts"]
        self.assertEqual(len(parts),len(town))
        for a,b in zip(parts,town):
            self.assertEqual((a["name"],a["parent"]),(b["name"],b["parent"]))
            np.testing.assert_array_equal(a["bind"],b["bind"])
        feet = {}
        for f in range(57):
            world = {}
            for bone in parts:
                mat = local_matrix(bone["keys"][f]) @ world.get(bone["parent"],np.eye(4))
                world[bone["id"]] = mat
                xyz = mat[3,:3]
                if bone["name"] in ("footN","footF"):
                    np.testing.assert_allclose(xyz,feet.setdefault(bone["name"],xyz),atol=.08)
                if bone["name"] in ("handN","handF") and f in (20,56):
                    np.testing.assert_allclose(xyz[:2],(31.5,34.) if f==20 else (15.,65.),atol=.09)
                    self.assertAlmostEqual(abs(xyz[2]),15.,delta=.09)


def engine():
    import playbot,test_siege
    name="cellar223"
    flags=["G270","G271","G272","G273","G274","G1644"]
    base=[v for v in test_siege.CH2 if v not in flags and not v.startswith("G23") and v not in ("G230","G211")]
    steps=["wait 2350","evalf "+str(Path(__file__).resolve().with_suffix(".sk")),"shot "+name+"_before",
           "goto 84 18 18200","until G275 18000","wait 1400","shot "+name+"_after","vars G275 G276",
           "pos","goto 92 18 7000","untilmap M501 20000","wait 1800","pos","shot "+name+"_keep"]
    _,late=playbot._launch(name,"M153",77,18,steps,vars_=",".join(base+flags),lead="P100",lv="39",
                           hidden=True,quiet=True,secs=112)
    log=(ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "BOT done M501" in log
    assert "BOT var G275 = true" in log and "BOT var G276 = false" in log
    assert all(err not in log for err in ("STUCK","NOT reached","NOT set","Exception in thread","AN ERROR"))
    def events(tag):
        rows=re.findall(r"\["+tag+r"\] (\w+) (.*)",log)
        assert [k for k,_ in rows]==["near","seal","lift","lower","back"]
        return {k:list(map(float,v.split())) for k,v in rows}
    props, hands = events("CASK"), events("LID")
    assert [p[0] for p in props.values()]==[1,0,0,0,0]
    assert props["lift"][2]-props["near"][2]>.38
    assert math.dist(props["lower"][1:4],props["near"][1:4])<.005
    for beat in ("seal","lift","lower"):
        _,x,y,z=props[beat][:4]
        for i in (0,3):
            a,b,c=hands[beat][i:i+3]
            assert .2<math.hypot(x-a,z-c)<.29 and abs(b-y)<.035
    assert log.count("Upstairs: laughter.")==1
    print("Cellar discovery, seal, two hand contacts, lid return and servants' stair passed.")


if __name__=="__main__":
    engine() if "--engine" in sys.argv else unittest.main()
