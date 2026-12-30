"""Exercise the guarded road appearances and the two full-battle responses.

The eight-history panels are mounted only on a private copy of M453. They never
run against a regular installation. Each panel is followed by one cleanup read
per mask, including the empty arm. Full visits keep all three fights intact.
"""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import playbot
from test_pearl_road import CAMP,FULL,OUT,PROJ,check
import test_last_orbit as choice
import last_roads as road

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL_VISITS={"peaks":("all",63),"nightpass":("swapped",29)}
PANELS={f"ridge{k}":range(k*8,k*8+8)for k in range(8)}
ACTORS={"bronze":{"pearlScout"},"climbers":{"hanae","ren","aoi","kei","sen"},"warrant":{"rui"},
        "listen":{"ashimita"},"summit":{"snakeElder","orderEast","orderWest","P107"},"embers":set()}
PROPS=dict(bronze=0,climbers=5,warrant=2,listen=0,summit=3,embers=90)
FOCUS={"bronze":[398,1037,1948],"climbers":[531,1734],"warrant":[536,1699],"listen":[624,1758],
       "summit":[389,1530,2167],"embers":[475,1727]}

def rehearsal(room,k):
    # Reuse each real guard body byte-for-byte, without its adjacent fights.
    from kudo_staging import code
    source=road.route(room)
    result=deepcopy(room)
    pane=road.route(result)
    pane[:]=[deepcopy(source[0])]
    for mask in PANELS[k]:
        pane.append(code(f"::Rokugan.rtRidgePanel({mask});"))
        pane.extend(deepcopy(source[86:92]))
        pane.append(code("::Rokugan.rtRidgePanel(-1);"))
    return result

def selected(bits):
    return [v[1]for i,v in enumerate(road.CUES)if bits&(32>>i)]

def engine(k):
    if k in PANELS:
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        assert len(road.route(room))==65,"Panel requires the private test projection"
        name="orbit_"+k
        flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1192,G1193,G1194,G1227=179,G1189=8"
        steps=["wait 6722",TRACE,"warp M453 46 13","wait 9578",TRACE,"wait 1000","shot "+name+"_end"]
        _,late=playbot._launch(name,"M452",50,19,steps,vars_=flags,lead="P100",party=FULL,lv="69",
                               hidden=True,laptop=True,quiet=True,fast=True,
                               extra=[name,"clock 13.0","encinc 0"],secs=550)
        assert not late
    else:
        mode,bits=FULL_VISITS[k]
        flags="".join(f",G{v[0]:03}"for i,v in enumerate(road.CUES)if bits&(32>>i))
        choice.engine(mode,(k,flags,TRACE))
    verify(k)

def verify(k):
    name="orbit_"+k
    s=check(name)
    if k in FULL_VISITS:
        mode,bits=FULL_VISITS[k]
        choice.verify(mode,k)
        histories=[bits]
    else:
        histories=PANELS[k]
        assert "VICTORY!"not in s and "wings of smoke"not in s
    rows=re.findall(r"^\[RIDGE-READ\] (\d+) (\w+) M453 G10 A(\d+) P(\d+) W(\d+) M(\d+) U(\d+) E(\d+)$",s,re.M)
    expected=[(str(n),key)for n in histories for key in ["before"]+[v for g in selected(n)for v in(g,"end")]+["checked"]]
    assert [(n,key)for n,key,*_ in rows if not key[-1].isdigit()]==expected,rows
    assert f"[RIDGE] finish {len(histories)} {sum(len(selected(n))for n in histories)}"in s
    for n,key,a,p,w,face,u,e in rows:
        assert e=="0" and int(face)==int(key.startswith("climbers"))+2*int(key.startswith("summit")),(n,key,e,face)
        assert f"[RIDGE-GRIP] {n} {key} {int(key.startswith('bronze'))}"in s
        if key in ("before","end","checked"):
            assert a==p==w==u=="0",(n,key,a,p,w,u)
        else:
            tag=key.rstrip("0123456789")
            assert tag in selected(int(n)) and u=="1"
            cast=set(re.findall(r"^\[RIDGE-ACT\] "+n+" "+key+r" (\S+) ",s,re.M))
            assert cast==ACTORS[tag] and len(cast)==int(a),(n,key,cast)
            if tag=="summit":
                assert f"[RIDGE-BOW] {n} {key} 1"in s
            assert w=="0"
            assert int(p)==PROPS[tag]
    for i,(_,g,_,phrase)in enumerate(road.CUES):
        count=sum(g in selected(n)for n in histories)
        assert sum(phrase in line for line in s.splitlines() if line.startswith("[RT] MSG "))==count
        for t in FOCUS[g]:assert s.count(f"bot_{name}_{g}{t}.raw")==int(count>0),(k,g,t)
    print(k,len(histories),"passed",sum(len(selected(n))for n in histories),"appearances")

class Ridge(unittest.TestCase):
    def test_spear(self):
        import naga_stand
        from tempfile import TemporaryDirectory
        from human_fit import read
        with TemporaryDirectory() as folder:
            for ext in ("mdl","mot"):
                name="court_jade_spear."+ext
                (Path(folder)/name).write_bytes(read("resource/native_environment/"+name))
            naga_stand.inspect(Path(folder))
    def test_arms(self):
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        import falling_glaze,morning_root
        current=falling_glaze.original(morning_root.original(maps["M453"]))
        prior=road.original(current)
        rows=road.route(current)
        self.assertEqual(rows[:86],road.route(prior)[:86])
        self.assertEqual(rows[92:],road.route(prior)[92:])
        for n in range(64):
            flags={f"G{v[0]:03}":bool(n&(32>>i))for i,v in enumerate(road.CUES)}
            active=[]
            for j,(g,tag,ms,start)in enumerate(road.CUES,86):
                self.assertEqual(rows[j]["reqs"],[dict(lvar=f"G{g:03}",op="==",rvar=True)])
                page=rows[j]["cmdblocks"][0]
                self.assertEqual(page[2],road.route(prior)[j]["cmdblocks"][0][0])
                if flags[rows[j]["reqs"][0]["lvar"]]:active.append(tag)
            self.assertEqual(active,selected(n))
        trial={"M453":prior}
        for _ in range(2):
            road.stage(trial)
            self.assertEqual(trial["M453"],current)
    def test_rehearsal_body(self):
        import falling_glaze,morning_root
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        room=falling_glaze.original(morning_root.original(room))
        for key in PANELS:
            pane=road.route(rehearsal(room,key))
            self.assertEqual(len(pane),65)
            for i in range(8):
                self.assertEqual(pane[2+8*i:8+8*i],road.route(room)[86:92])

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
