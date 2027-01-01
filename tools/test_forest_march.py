"""Check the pre-reunion cutaway and the unchanged Osano-Wo waystone choices."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import forest_march as scene
import forest_march_assets as art
import human_fit as h
import roads_together as reunion

ROOT=Path(__file__).resolve().parents[1]
BOT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
EIGHT=",".join(f"P10{i}" for i in range(8))
CASES=("offer","rest","legacy","modern","guest","cut")
SHRINE=("offer","rest")


class Edge(unittest.TestCase):
    def test_only_the_two_lines(self):
        db=json.loads((h.PROJECT/"data/map.json").read_bytes())
        current={mid:db[mid] for mid in ("M444","M446")}
        bare={mid:scene.original(room,mid) for mid,room in current.items()}
        new=deepcopy(bare)
        scene.stage(new)
        saved=deepcopy(new)
        reunion.stage(new)
        scene.stage(new)
        self.assertEqual(saved,new)
        self.assertIn(current,(bare,new))
        for mid,room in new.items():
            self.assertEqual(bare[mid],scene.original(room,mid))
            self.assertEqual([n for n in room["event"] if room["event"][n]!=bare[mid]["event"][n]],
                             ["#3#" if mid=="M444" else "#7#"])
        old=scene.path(bare["M444"],"M444")
        newroad=scene.path(new["M444"],"M444")
        self.assertEqual(newroad[3:6],[scene.cue("host"),old[3],scene.cue("back")])
        before=scene.path(bare["M446"],"M446")
        after=scene.path(new["M446"],"M446")
        self.assertEqual(after,[scene.cue("rice"),before[0],scene.cue("end"),before[1]])
        self.assertEqual(before[1]["cmdblocks"][0][-1]["key"],"menu_save")
        self.assertEqual(before[1]["text2"],"Leave it be.")
        newroad.pop(5)
        with self.assertRaises(ValueError):scene.stage(new)

    def test_registered_art(self):
        for key,data in art.assets():
            self.assertEqual(hashlib.sha256(h.read("resource/native_environment/"+key)).digest(),
                             hashlib.sha256(data).digest(),key)

    def test_waystone_foot(self):
        e=h.table("native_environment/index.json")["M446"]
        self.assertIn(["thunder_prop_waystone",23.2,1.976,12.8,1.,.28],e["placements"])
        p=h.mesh("native_environment/"+e["terrain"])[0].points
        flat=p[(abs(p[:,0]-23.05)<.35)&(abs(p[:,2]-12.3)<.3)]
        self.assertGreater(len(flat),7)
        table=h.mesh("native_environment/pilgrim_rest")[0].points/32.
        gap=table[:,1].min()+2.01935-flat[:,1]
        self.assertTrue(np.all((gap>0.)&(gap<.0006)))
        stone=h.mesh("native_environment/thunder_prop_waystone")[0].points
        self.assertLess(table[:,2].max()-.523,stone[:,2].min()-.02)

    def test_two_marching_cycles(self):
        field=h.mesh("native_environment/m446_thunder_exterior")[0].points
        path=field[(field[:,0]>28.)&(field[:,0]<42.)&(abs(field[:,2]-9.56)<.75)]
        self.assertGreater(len(path),500)
        np.testing.assert_allclose(path[:,1]+18.,20.019043)
        for ep,kind in (("EP110","goblin"),("EP118","ogre")):
            body=h.mesh("native_foe/"+ep)[0]
            parts=h.motion("native_environment/forest_"+kind)
            feet=art.sole(parts,body)
            self.assertEqual(len(parts[0]["keys"]),65)
            for f in range(65):
                y=sum(points@h.matrix(b["keys"][f])[:,1] for points,b in zip(feet,parts))
                self.assertTrue(.0005<.016*min(y)<.0015)
            for b in parts:
                if b["name"].startswith("leg"):
                    x=[k["p"][0] for k in b["keys"]]
                    self.assertGreater(max(x)-min(x),21.)
                    self.assertAlmostEqual(x[0],x[-1])


def run(tag,k):
    import playbot
    assert k in CASES and re.fullmatch("[a-z0-9]+",tag)
    name="mori_"+tag+"_"+k
    party=EIGHT[5:] if k in SHRINE or k=="modern" else "P132" if k=="guest" else ""
    flags="G060=12,G1800"
    if k in SHRINE or k=="modern":flags+=",G1801,G1363"
    if k in SHRINE:flags+=",G1162,G1172,G1170,G434,G1153,G1227=176"
    if k=="guest":flags+=",G608,G1678,G1669,G1660,G570,G1730,G963,G936"
    steps=["wait 6052",TRACE]
    if k in SHRINE:
        steps+=["warp M446 46 20.6","wait 7941",TRACE]
        for i in range(2 if k=="offer" else 1):
            steps+=["face 46 23","wait 885","hold z 240","wait 5818","untilmap M446 25318","wait 514",TRACE]
    else:
        steps+=["warp M444 31 19","untilmap M444 64110","until G1162 63900","wait 5871",TRACE]
    steps+=["shot "+name+"_end","wait 512"]
    _,late=playbot._launch(name,"M903",17,11,steps,vars_=flags,lead="P100",party=party,lv="58",
        hidden=True,laptop=True,quiet=True,fast=True,choice="2,1" if k=="offer" else "0",
        extra=[name,"encinc 0","clock 8.15","clockspeed 0"],secs=185)
    assert not late


def verify(tag,k):
    name="mori_"+tag+"_"+k
    folder=BOT/name
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and "NOT reached" not in log and "EventRunner ERROR" not in log
    data=[s.split()[1:] for s in log.splitlines() if s.startswith("[MORI-END]")]
    shots=[s.split()[1:] for s in log.splitlines() if s.startswith("[MORI]")]
    assert data and all(s[1:3]==["A1","L0"] and s[-1]=="T"+EIGHT for s in data),data
    assert all(s[-2]=="P0" for s in shots),shots
    if k in SHRINE:
        turns=2 if k=="offer" else 1
        assert len(data)==turns+1 and all(s[3:5]==["G110","O176"] for s in data),data
        assert all(s[4]=="R1" and s[-1]=="T"+EIGHT for s in shots),shots
        assert log.count("Someone left it a rice ball")==turns
        expected=[f"rice{i+1}_{ms}" for i in range(turns) for ms in (421,1254,1871,2395)]
        assert log.count("skip menu_save (test player)")==int(k=="rest")
        if k=="rest":
            assert data[0][-2]=="H0" and data[-1][-2]=="H8"
            assert "Rested. HP and MP restored." in log
        else:
            assert data[0]==data[1]==data[2]
            assert log.index("CHOICE 2: Leave it be.")<log.index("CHOICE 1: Review travelers.")
    else:
        assert len(data)==1 and data[0][3:5]==["G110" if k=="modern" else "G010","O174"],data
        expected=["march_575"] if k=="modern" else ["host1_546","host1_1497","host1_2701","host1_3417","meet_575"]
        if k=="guest":expected+=["ninth_575"]
        wheel=[s for s in log.splitlines() if s.startswith("[MORI-CART]")]
        want=["march W0/0 C0"] if k=="modern" else ["meet W2/2 C1"]
        if k=="guest":want.append("ninth W2/2 C1")
        if k=="cut":
            assert "[MORI-CUT] U0 P1" in log
            want.append("cut W0/2 C0")
        want.append("end W0/0 C0" if k=="modern" else "end W0/2 C0")
        assert wheel==["[MORI-CART] "+line for line in want],wheel
        if k!="modern":
            assert all(s[1]=="C10" for s in shots[:4]) and shots[4][1]=="C0"
            assert float(shots[0][2][1:])-float(shots[3][2][1:])>2.4
            # The animation phase advances at the precise length of a stride.
            # A neutral layer can keep reporting tiny nonzero frame values.
            for _,_,x,f,*_ in shots[:4]:
                real=float(f[1:])/64.
                expected_phase=(32.84-float(x[1:]))/.734
                assert abs((real-expected_phase+.5)%1.-.5)<.001
            assert all(s[-1]==("TP100,P132" if k=="guest" else "TP100") for s in shots[:5])
        assert log.count("A Shadowlands host marches")==int(k!="modern")
    assert [s[0] for s in shots]==expected,shots
    for shot in [*expected,"end"]:assert (folder/f"{name}_{shot}.png").stat().st_size>4096
    print(name,len(shots),data,flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--verify"],["--engine"]):
        for k in sys.argv[3:]:
            if sys.argv[1]=="--engine":run(sys.argv[2],k)
            verify(sys.argv[2],k)
    else:unittest.main()
