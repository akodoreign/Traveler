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
import valley_road as road

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FULL_VISITS={"twohouses":("all",31),"masklight":("swapped",21)}
PANELS={f"passes{k}":range(k*8,k*8+8)for k in range(4)}
ACTORS={"souls":set(),"banners":{"naohida","iuchiBearer","soshiBearer"},"eyes":{"karasu"},
        "sacks":{"elder","cook","child"},"cakon":{"hiro","neighbor","youth"}}
PROPS=dict(souls=160,banners=2,eyes=6,sacks=2,cakon=1)
FOCUS={"souls":[569,1821],"banners":[514,1666],"eyes":[412,1593],"sacks":[618,1574],"cakon":[489,1687]}
GRIP={"banners":{"iuchiBearer","soshiBearer"},"sacks":{"elder","cook"},"cakon":{"hiro"}}

def rehearsal(room,k):
    # Reuse each real guard body byte-for-byte, without its adjacent fights.
    from kudo_staging import code
    source=road.route(room)
    result=deepcopy(room)
    pane=road.route(result)
    pane[:]=[deepcopy(source[0])]
    for mask in PANELS[k]:
        pane.append(code(f"::Rokugan.rtValleyPanel({mask});"))
        pane.extend(deepcopy(source[81:86]))
        pane.append(code("::Rokugan.rtValleyPanel(-1);"))
    return result

def selected(bits):
    return [v[1]for i,v in enumerate(road.CUES)if bits&(16>>i)]

def engine(k):
    if k in PANELS:
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        assert len(road.route(room))==57,"Panel requires the private test projection"
        name="orbit_"+k
        flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1192,G1193,G1194,G1227=179,G1189=8"
        steps=["wait 6722",TRACE,"warp M453 46 13","wait 9578",TRACE,"wait 1000","shot "+name+"_end"]
        _,late=playbot._launch(name,"M452",50,19,steps,vars_=flags,lead="P100",party=FULL,lv="69",
                               hidden=True,laptop=True,quiet=True,fast=True,
                               extra=[name,"clock 13.0","encinc 0"],secs=550)
        assert not late
    else:
        mode,bits=FULL_VISITS[k]
        flags="".join(f",G{v[0]:03}"for i,v in enumerate(road.CUES)if bits&(16>>i))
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
    rows=re.findall(r"^\[VALLEY-READ\] (\d+) (\w+) M453 G10 A(\d+) P(\d+) W(\d+) M(\d+) U(\d+) E(\d+)$",s,re.M)
    expected=[(str(n),key)for n in histories for key in ["before"]+[v for g in selected(n)for v in(g,"end")]+["checked"]]
    assert [(n,key)for n,key,*_ in rows if not key[-1].isdigit()]==expected,rows
    assert f"[VALLEY] finish {len(histories)} {sum(len(selected(n))for n in histories)}"in s
    for n,key,a,p,w,face,u,e in rows:
        assert e=="0" and int(face)==int(key.startswith("eyes")),(n,key,e,face)
        if key in ("before","end","checked"):
            assert a==p==w==u=="0",(n,key,a,p,w,u)
        else:
            tag=key.rstrip("0123456789")
            assert tag in selected(int(n)) and u=="1"
            cast=set(re.findall(r"^\[VALLEY-ACT\] "+n+" "+key+r" (\S+) ",s,re.M))
            assert cast==ACTORS[tag] and len(cast)==int(a),(n,key,cast)
            if tag in GRIP:
                contacts=re.findall(r"^\[GRIP\] "+n+" "+key+r" (\w+) (\w) ([\d.]+) ([\d.]+)$",s,re.M)
                assert {(man,side)for man,side,*_ in contacts}=={(man,side)for man in GRIP[tag]for side in "FN"}
                for man,side,delta,rise in contacts:
                    assert float(delta)<.041 and float(rise)<(.118 if tag=="sacks" else .177),(key,man,side,delta,rise)
            if tag=="banners":
                assert f"[STANDARDS] {n} {key} 1 1"in s
            assert int(p)==PROPS[tag]
    for i,(_,g,_,phrase)in enumerate(road.CUES):
        count=sum(g in selected(n)for n in histories)
        assert sum(phrase in line for line in s.splitlines() if line.startswith("[RT] MSG "))==count
        for t in FOCUS[g]:assert s.count(f"bot_{name}_{g}{t}.raw")==int(count>0),(k,g,t)
    print(k,len(histories),"passed",sum(len(selected(n))for n in histories),"appearances")

class Valley(unittest.TestCase):
    def test_arms(self):
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        import last_roads,falling_glaze,morning_root
        current=last_roads.original(falling_glaze.original(morning_root.original(maps["M453"])))
        prior=road.original(current)
        rows=road.route(current)
        self.assertEqual(rows[:81],road.route(prior)[:81])
        self.assertEqual(rows[86:],road.route(prior)[86:])
        for n in range(32):
            flags={f"G{v[0]:03}":bool(n&(16>>i))for i,v in enumerate(road.CUES)}
            active=[]
            for j,(g,tag,ms,start)in enumerate(road.CUES,81):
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
        import last_roads,falling_glaze,morning_root
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        room=last_roads.original(falling_glaze.original(morning_root.original(room)))
        for key in PANELS:
            pane=road.route(rehearsal(room,key))
            self.assertEqual(len(pane),57)
            for i in range(8):
                self.assertEqual(pane[2+7*i:7+7*i],road.route(room)[81:86])

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
