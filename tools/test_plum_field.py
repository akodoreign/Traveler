"""Five later roads. Test each of three promise values beside each binary history."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import playbot
from test_pearl_road import CAMP,FULL,OUT,PROJ,check
import test_last_orbit as choice
import plum_field as road

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL_VISITS={"plumvoice":("old",46),"plumfalse":("all",47)}
PANELS={f"plums{k}":range(k*8,k*8+8)for k in range(6)}
ACTORS={"blades":{"nearBlade","midBlade","farBlade"},"counted":{"yosai"},"shout":{"yosai"},
        "orchard":{"momo","older","younger"},"names":{"lion","matsu"},"promise":{"atsuko","crane"}}
PROPS={"blades":{f"{n}{i}"for n in ("steel","left","right")for i in range(3)},
       "orchard":{"youngerFork","olderFork"}}
FOCUS={"blades":[471,1561],"counted":[644],"shout":[842],"orchard":[397,1642],"names":[1049],"promise":[1428]}

def rehearsal(room,k):
    from kudo_staging import code
    source=road.route(room)
    result=deepcopy(room)
    pane=road.route(result)
    pane[:]=[deepcopy(source[0])]
    for n in PANELS[k]:
        pane.append(code(f"::Rokugan.rtPlumPanel({n});"))
        pane.extend(deepcopy(source[71:76]))
        pane.append(code("::Rokugan.rtPlumPanel(-1);"))
    return result

def flags(n):
    return tuple(bool(n//3&i)for i in (8,4,2,1))+(n%3,)

def selected(n):
    return [v[1]for i,v in enumerate(road.CUES)if flags(n)[i]==1]

def engine(k):
    if k in PANELS:
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        assert len(road.route(room))==57,"Requires the disposable map"
        name="orbit_"+k
        variables=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1192,G1193,G1194,G1227=179,G1189=8"
        steps=["wait 6722",TRACE,"warp M453 46 13","wait 9578",TRACE,"wait 1000","shot "+name+"_end"]
        _,late=playbot._launch(name,"M452",50,19,steps,vars_=variables,lead="P100",party=FULL,lv="69",
                               hidden=True,laptop=True,quiet=True,fast=True,
                               extra=[name,"clock 13.0","encinc 0"],secs=550)
        assert not late
    else:
        mode,n=FULL_VISITS[k]
        variables="".join(f",G{v[0]:03}"for v,ok in zip(road.CUES[:4],flags(n))if ok)+f",G505={n%3}"
        choice.engine(mode,(k,variables,TRACE))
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
    def steps(n):
        return ["before"]+[v for g in selected(n)for v in((g,"shout","end")if g=="counted"else(g,"end"))]+["checked"]
    rows=re.findall(r"^\[PLUM-READ\] (\d+) (\w+) M453 G10 A(\d+) P(\d+) W(\d+) U(\d+) E(\d+)$",s,re.M)
    assert [(n,key)for n,key,*_ in rows if not key[-1].isdigit()]==[(str(n),key)for n in histories for key in steps(n)],rows
    assert f"[PLUM] finish {len(histories)} {sum(len(selected(n))for n in histories)}"in s
    for n,key,a,p,w,u,e in rows:
        assert e==w=="0",(n,key,e,w)
        if key in ("before","end","checked"):
            assert a==p==u=="0",(n,key,a,p,u)
        else:
            tag=key.rstrip("0123456789")
            assert tag in steps(int(n)) and u=="1"
            cast=set(re.findall(r"^\[PLUM-ACT\] "+n+" "+key+r" (\S+) ",s,re.M))
            props=set(re.findall(r"^\[PLUM-PROP\] "+n+" "+key+r" (\S+) ",s,re.M))
            expected=ACTORS[tag].copy()
            if tag=="promise"and "names"in steps(int(n)):expected.update(ACTORS["names"])
            assert cast==expected and len(cast)==int(a),(n,key,cast)
            assert props==PROPS.get(tag,set()) and len(props)==int(p),(n,key,props)
    for g,phrase in [(v[1],v[3])for v in road.CUES]+[("shout","Twenty-four!")]:
        count=sum(g in steps(n)for n in histories)
        printed=sum(phrase in line for line in s.splitlines()if line.startswith("[RT] MSG "))
        assert printed==count*(2 if k=="plumvoice"else 1),(name,g,count,printed)
        if k=="plumvoice":
            heard=re.findall(r"^\[RT\] HEAR SAY (-?\d+) .*?"+re.escape(phrase),s,re.M)
            assert len(heard)==count and all(f"[RT] HEAR END {x} "in s for x in heard)
        for ms in FOCUS[g]:assert s.count(f"bot_{name}_{g}{ms}.raw")==int(count>0),(name,g,ms)
    print(name,len(histories),"passed",sum(len(selected(n))for n in histories),"appearances")

class Plum(unittest.TestCase):
    def test_gates(self):
        import votive_road,valley_road,last_roads,falling_glaze,morning_root
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        room=votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room)))))
        prior=road.original(room)
        self.assertNotEqual(prior,room)
        rows=road.route(room)
        self.assertEqual(rows[:71],road.route(prior)[:71])
        self.assertEqual(rows[76:],road.route(prior)[76:])
        for n in range(48):
            active=[]
            for j,((g,tag,ms,_),value)in enumerate(zip(road.CUES,flags(n)),71):
                guard,=rows[j]["reqs"]
                self.assertEqual(guard,dict(lvar=f"G{g:03}",op="==",rvar=1 if g==505 else True))
                self.assertIs(type(guard["rvar"]),int if g==505 else bool)
                page=rows[j]["cmdblocks"][0]
                self.assertEqual([v for v in page if v["cmd"]=="cmd_showmsg"],road.route(prior)[j]["cmdblocks"][0])
                if value==guard["rvar"]:active.append(tag)
            self.assertEqual(active,selected(n))
        self.assertEqual(rows[72]["cmdblocks"][0][5]["text"],"Twenty-four!")
        copy={"M453":prior}
        for _ in range(2):
            road.stage(copy)
            self.assertEqual(copy["M453"],room)
    def test_rehearsal(self):
        import votive_road,valley_road,last_roads,falling_glaze,morning_root
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        room=votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room)))))
        self.assertEqual([n for span in PANELS.values()for n in span],list(range(48)))
        for k in PANELS:
            pane=road.route(rehearsal(room,k))
            self.assertEqual(len(pane),57)
            for i in range(8):
                self.assertEqual(pane[2+7*i:7+7*i],road.route(room)[71:76])

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
