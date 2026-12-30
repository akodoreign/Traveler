"""Measure the last exchange, the rest plane under the mask and the empty glade."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
from collections import Counter

import numpy as np
import playbot
import falling_glaze as cue
from human_fit import Mesh
from test_pearl_road import CAMP,FULL,OUT,PROJ,check
import test_last_orbit as choice

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
PANELS={"masklit":True,"maskstop":False}
FULL_VISITS={"flaw":("all",True),"still":("old",False)}
SHOTS="shifting406 shifting1330 shifting2293 shifting3274 shifting4210 admit677 reply793 pause612 filed927 voided1013 impact287 impact634 impact920 impact1788 soulsup487 soulsup1209 soulsup2651 sunrise874".split()
FIRST=cue.FIRST
END=FIRST+27
def rehearsal(room,k):
    assert k in PANELS
    sample=deepcopy(room)
    source=cue.route(room)
    cue.route(sample)[:]=[deepcopy(source[0])]+deepcopy(source[FIRST:END])
    return sample

def engine(k):
    if k in PANELS:
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        assert len(cue.route(room))==1+END-FIRST,"Select the isolated final dialogue before running this case"
        name="orbit_"+k
        flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1192,G1193,G1194,G1227=179,G1189=8"
        if PANELS[k]:flags+=",G434"
        steps=["wait 6722",TRACE,"warp M453 46 13","wait 9578",TRACE,"wait 1000","shot "+name+"_end"]
        _,late=playbot._launch(name,"M452",50,19,steps,vars_=flags,lead="P100",party=FULL,lv="69",
                               hidden=True,laptop=True,quiet=True,fast=True,
                               extra=[name,"clock 13.0","encinc 0"],secs=195)
        assert not late
    else:
        mode,scar=FULL_VISITS[k]
        choice.engine(mode,(k,",G434"if scar else "",TRACE))
    verify(k)

def verify(k):
    name="orbit_"+k
    body=check(name)
    scar=PANELS.get(k)
    if k in FULL_VISITS:
        mode,scar=FULL_VISITS[k]
        choice.verify(mode,k)
    else:assert "VICTORY!"not in body and "Starving."not in body
    tags=[q[0]for q in cue.CUES]
    tags.insert(5,"voided")
    ordered=["before"]+tags+["end","final"]
    rows=re.findall(r"^\[GLAZE\] (\w+) G1(\d)(\d) B(\d+) O179 A(\d+) J(\d+) P(\d+) W(\d+) F(\d+) D(\d+) H(\d+) L(\d+) U(\d+) E0$",body,re.M)
    assert [v[0]for v in rows if not v[0][-1].isdigit()and v[0]!="interrupted"]==ordered,rows
    snapshots=SHOTS.copy()
    if k=="maskstop":snapshots.remove("soulsup2651")
    assert [v[0] for v in rows if v[0][-1].isdigit()]==snapshots
    for shot in snapshots:assert body.count(f"bot_{name}_{shot}.raw")==1
    assert body.count("[GLAZE] interrupted ")==int(k=="maskstop")
    for label,*numbers in rows:
        ended,cut,reserve,actors,party,props,weapons,marks,decals,parts,batches,owner=map(int,numbers)
        assert ended==int(k in FULL_VISITS and label=="final")
        assert reserve==(15 if k=="still"else 0)
        assert cut==int(scar)and weapons==0
        if label in ("before","end","final","interrupted"):
            assert not any((actors,party,props,marks,decals,parts,batches,owner)),label
            continue
        assert owner and party==8,label
        key=label.rstrip("0123456789")
        if key in ("impact","soulsup","sunrise"):
            assert actors==8 and marks==decals==0,label
            if key=="impact":assert parts==2
            if label=="soulsup1209":assert parts==0 and batches==25
            if key=="sunrise":assert props==0
        else:
            assert actors==9 and not parts
            face={"shifting1330":"bride","shifting2293":"servant","shifting3274":"scorpion"}.get(label,"empress")
            assert f"[GLAZE-FACE] {label} {face} "in body,label
            assert marks==(2 if face=="empress"else 0)and decals==(1+int(scar)if face=="empress"else 0)
    drop={s:tuple(map(float,nums))for s,*nums in re.findall(r"^\[GLAZE-DROP\] (\w+) (\S+) (\S+) (\S+) (\S+) (\S+)$",body,re.M)}
    assert drop["impact287"][1]==0.<drop["impact634"][1]<1.
    assert drop["impact920"][1:]==(1.,0.,0.,1.)
    assert drop["impact1788"][1:]==(1.,1.,0.,1.)
    for when,gap in [("impact920",0.),("impact1788",.09)]:
        halves=[tuple(map(float,p))for p in re.findall(r"^\[GLAZE-MASK\] "+when+r" \w+ (\S+) (\S+) (\S+)$",body,re.M)]
        assert len(halves)==2 and abs(abs(halves[0][0]-halves[1][0])-gap)<.0001
        for x,y,z in halves:assert abs(y-(2.0132+.027819*(x-23)+.006370*(z-8.83)))<.0001
    window=body[body.index("[GLAZE] before"):body.index("[GLAZE] end ")]
    messages=[l for l in window.splitlines()if l.startswith("[RT] MSG ")]
    for _,_,who,words in cue.CUES:
        assert sum(l.endswith(": "+words)for l in messages)==(2 if k=="still"else 1),words
    print(k,len(snapshots),"poses",len(messages),"messages")

class Glaze(unittest.TestCase):
    def test_reconstruction(self):
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        import morning_root
        room=morning_root.original(maps["M453"])
        before=cue.original(room)
        current=cue.route(room)
        old=cue.route(before)
        self.assertEqual(current[:92],old[:92])
        self.assertEqual(current[END:],old[100:])
        self.assertEqual([c for c in current[FIRST:END]if c["cmd"]=="cmd_showmsg"],old[92:100])
        self.assertEqual(current[END+6]["lvar"],"G1197")
        replay={"M453":before}
        for _ in range(2):
            cue.stage(replay)
            self.assertEqual(replay["M453"],room)
        for k in PANELS:self.assertEqual(cue.route(rehearsal(room,k))[1:],current[FIRST:END])
    def test_shell(self):
        root=PROJ/"resource/native_environment"
        pieces=[]
        for side in ("L","R"):
            g=Mesh((root/f"court_jade_porcelain{side}.mdl").read_bytes())
            p=g.points/32.
            tri=g.faces[0]
            self.assertEqual(p[:,1].min(),0.)
            a,b,c=p[tri].transpose((1,0,2))
            self.assertGreater(np.linalg.norm(np.cross(b-a,c-a),axis=1).min(),1e-8)
            edges=Counter(tuple(v) for i in range(3) for v in tri[:,[i,(i+1)%3]])
            self.assertTrue(all(k==edges[b,a]==1 for (a,b),k in edges.items()))
            pieces.append(set(map(tuple,p)))
        self.assertEqual(len(pieces[0]&pieces[1]),122)
        lights=Mesh((root/"court_jade_orison.mdl").read_bytes())
        self.assertEqual(25*len(lights.faces[0])//2,1000)
if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
