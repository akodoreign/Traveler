"""Castle pickups, their paired markers and the unobstructed character at each old site."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import tempfile
import unittest

import castle_find as scene
import playbot
from test_garden_night import OUT,PROJ
from test_island_find import MARKS


TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())

FAMILY=("crab","crane","lion","phoenix","scorpion","dragon","unicorn","monk")
FIND=("seal","incense","supply","record")
CASES=tuple(group+"_"+kind for group in FAMILY for kind in FIND)
EXTRA={"eight":6,"prior":29,"closed":10,"cut":31}


def number(case):
    return CASES.index(case) if case in CASES else EXTRA[case]


def site(case):
    return f"M{scene.MAPS[number(case)]}"


def leader(case):
    return 7 if case=="eight" else (number(case)//4+number(case)%4)%8


def launch(tag,case):
    mid=site(case)
    i=leader(case)
    party="P101,P106,P105,P104,P100,P102,P103" if case=="eight" else ""
    _,_,take,found=scene.SITES[mid]
    flags="G000" if case=="closed" else take+(","+found if case=="prior" else "")
    x,_,z=scene.position(mid)
    lead=z-2.42
    old=mid in scene.MOVED and case!="prior"
    plan=["wait 7301"]
    if old:
        # Open the original minigame at its existing position, decline it,
        # then try the moved item on a fresh approach.
        plan+=["face 56.5 22.5","wait 851",TRACE,"hold z 121","wait 1593",
               f"untilmap {mid} 29000","wait 930",f"warp {mid} {x} {lead}","wait 7960"]
    if party:plan+=[f"goto {x} {lead} 6600"]
    if mid=="M586":
        plan+=["shot "+tag+"_corridor","goto 56 23.52 4100","wait 810","shot "+tag+"_walk"]
    plan+=[f"face {x} {z}","wait 865",TRACE,"shot "+tag+"_start","hold z 117","wait 1401",
           "untilmap "+mid+" 29000","wait 902",TRACE,"hold z 119","wait 1691",TRACE,"shot "+tag+"_after"]
    start=(60,23.52) if mid=="M586" else (56.5,20.12) if old else (x,lead-(2.83 if party else 0.))
    _,late=playbot._launch(tag,mid,*start,
        plan,lv="38",choice="1",lead="P"+str(100+i),party=party,vars_=flags,
        hidden=True,quiet=True,laptop=True,fast=True,extra=[tag,"clock 13.5","encinc 0"],secs=132)
    assert not late

def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|field unavailable|cast unavailable",s)
    i=leader(case)
    hero=f"P{100+i}"
    mid=site(case)
    trace=re.findall(r'^\[FIND-SITE\] '+mid+r' D(-?\d+) V(\d) B0 C1 I(\d+) G(\d\d) P(\S+) T(\S+)$',s,re.M)
    if mid in scene.MOVED and case!="prior":
        assert len(trace)==4 and trace[0][:4]==("8","3","0","10"),trace
        assert s.count("CHOICE 1: Not now.")==1
        assert trace[0][-1]==trace[1][-1]
        trace=trace[1:]
    assert len(trace)==3,trace
    team=trace[0][-1]
    assert all(t[-1]==team for t in trace) and team.split(",")[0]==hero,team
    if case=="eight":assert sorted(team.split(","))==[f"P{100+j}" for j in range(8)]
    else:assert team==hero
    live=case not in ("prior","closed")
    first,done,back=trace
    if mid=="M586":
        for name in ("corridor","walk"):
            assert (folder/f"{tag}_{name}.png").stat().st_size>4096
        x,z=map(float,first[4].split(","))
        assert abs(x-28)<.48 and abs(z-11.76)<.4,(x,z)
    if live:
        assert first[:4]==(scene.SITES[mid][0].strip("#"),"3","0","10"),first
        assert done[1:4]==back[1:4]==("0","1","11"),trace
        assert done[0]!=first[0] and back[0]!=first[0]
    else:
        assert all(t[0]!=scene.SITES[mid][0].strip("#") and t[1:4]==("0","0","11" if case=="prior" else "00") for t in trace)
    assert s.count("[FIND-OUT] A0 H1 P0")==int(live)
    rows=re.findall(r'^\[FIND\] (\w+) O1 C(\w+) I(\d+) F(\d) T(\S+)$',s,re.M)
    marks=list(MARKS[:5] if case=="cut" else MARKS if live else ())
    assert [row[0] for row in rows]==marks,rows
    assert all(t[-1]==team and t[1]==hero for t in rows)
    assert all(t[2:4]==("0","0") for t in rows[:4])
    for name in marks:
        assert (folder/f"{tag}_{name}.png").stat().st_size>4096
    order=[]
    e=scene.SITES[mid][0]
    for c in json.loads((PROJ/"data/map.json").read_bytes())[mid]["event"][e]["page"][0]["cmdblock"]:
        if c["cmd"]=="cmd_showmsg":
            needle="MSG : "+c["text"]
            assert s.count(needle)==int(live),needle
            order.append(s.find(needle))
    assert order==sorted(order)
    if live:
        assert order[0]<s.index("[FIND] reach3673")<order[1]<order[2]
        hands(s,i,marks)
    print(tag,mid,team,len(marks),"shots",first[:4],back[:4],flush=True)


def hands(s,i,marks):
    from island_find_assets import COUNT,PALM,WIDTH
    import numpy as np
    vals=re.findall(r'^\[FIND-GRIP\] (\w+) (.+)$',s,re.M)
    assert [k for k,_ in vals]==marks
    mid=re.search(r"\[FIND-SITE\] (M\d+)",s).group(1)
    x,_,z=scene.position(mid)
    for k,row in vals:
        f,*coords=map(float,row.split())
        assert 0.<=f-i*COUNT<COUNT
        if not k.startswith("lift"):continue
        target,n,b=np.array(coords).reshape(3,3)
        # m.joint reports before the native skin width is applied about
        # the actor's body, even on the field. Compare rendered wrists.
        pivot=np.array([x/2.,0.,z/2.-.822-(.116 if i==6 else 0.)])
        for side,p in ((1,n),(-1,b)):
            p=pivot+(p-pivot)*[WIDTH[i],1.,WIDTH[i]]
            want=target+[side*.102,-PALM[i],-.084]
            assert np.linalg.norm(want-p)<.0014,(k,want,p)


class CastlePickupTests(unittest.TestCase):
    def test_approach_collision(self):
        """A flat floor may still lie inside a building or behind an unbroken hedge."""
        from types import SimpleNamespace
        import gen_maps as gm
        from test_castles import walkable,flood
        rooms=json.loads((PROJ/"data/map.json").read_bytes())
        for mid in scene.SITES:
            terrain,_=gm.make(mid)
            events=rooms[mid]["event"]
            # walkable indexes whole blocks. Assign each actor to its containing cell.
            for e in events.values():
                if "pos" in e:e["pos"]=list(map(int,e["pos"]))
            h,w=walkable(terrain,SimpleNamespace(ev=events))
            entry=next(e for e in events.values()
                       if any(p.get("memo")=="landing" for p in e.get("page",[]))
                       or (e.get("role")=="portal" and e.get("memo")!="stairwell"
                           and max(e.get("mdl",{}).get("r",[0]*6)[3:6:2])<=1.5))
            a,_,c,d=entry["pos"]
            dx,dz=((0,-2),(-2,0),(0,2),(2,0))[d]
            reached=flood(h,w,(a+dx,c+dz))
            x,_,z=scene.position(mid)
            for i in (x-1,x):
                for j in range(z-3,z):
                    self.assertIn((i,j),reached,(mid,i,j))

    def test_support_and_approach(self):
        """Check the object's footprint and the kneeling space against the visible ground."""
        import numpy as np
        from human_fit import Mesh,read
        env="resource/native_environment/"
        rooms=json.loads(read(env+"index.json"))
        for mid,(_,item,_,_) in scene.SITES.items():
            x,y,z=np.array(scene.position(mid))/2
            pm=read(env+rooms[mid]["terrain"]+".pm").decode()
            model=re.search(r'modeldata = "([^"]+)\.mdl"',pm)[1]
            terrain=Mesh(read(env+model+".mdl"))
            triangles=terrain.points[np.concatenate(terrain.faces).astype(int).reshape(-1,3)]
            lo,hi=triangles.min(axis=1),triangles.max(axis=1)
            triangles=triangles[(hi[:,0]>x-.6)&(lo[:,0]<x+.6)&(hi[:,2]>z-1.78)&(lo[:,2]<z+.55)]
            a=triangles[:,0]
            b,c=triangles[:,1]-a,triangles[:,2]-a
            det=b[:,0]*c[:,2]-b[:,2]*c[:,0]
            det[abs(det)<1e-10]=np.nan
            kind=(int(item[1:])-505)%4
            half=(.462,.368,.346,.462)[kind]
            rear=(.363,.287,.284,.363)[kind]
            # The M586 approach runs west along the corridor. The building
            # ends at z11.10. Leave over 20 cm behind the furthest coat
            # point at z11.392 and verify that limit on every frame below.
            lead_min=-1.32 if mid=="M586" else -1.55
            for w,front,back in ((half,-.46,rear),(.345,lead_min,-.46)):
                for px in np.linspace(x-w,x+w,10):
                    for pz in np.linspace(z+front,z+back,14):
                        dx,dz=px-a[:,0],pz-a[:,2]
                        u=(dx*c[:,2]-dz*c[:,0])/det
                        v=(dz*b[:,0]-dx*b[:,2])/det
                        hit=(u>=0)&(v>=0)&(u+v<=1)
                        h=(a[:,1]+u*b[:,1]+v*c[:,1])[hit]
                        self.assertTrue(len(h) and abs(max(h)-y)<.04,(mid,px,pz,h))

    def test_west_approach_clearance(self):
        """Project each fitted vertex onto the corridor axis through every pickup frame."""
        import numpy as np
        from human_fit import STRETCH,bind,frame,mesh,person
        from island_find_assets import COUNT,TRAVELERS,WIDTH,SCALE
        rest=bind()
        for i,name in enumerate(TRAVELERS):
            frames=[frame("native_environment/island_lift",i*COUNT+f) for f in range(COUNT)]
            for part in person("trav_"+name,runtime=True):
                model=mesh(part["path"])[0]
                fit=part.get("fit") or (1,1,1,0,0,0)
                p=model.points*fit[:3]+fit[3:]
                points=np.column_stack((p,np.ones(len(p))))
                weights=model.weights()
                # Native +X points down field +Z. As in human_fit.skin,
                # rigid parts follow widened roots without stretching.
                depth=np.zeros((len(points),COUNT))
                for b,bone in enumerate(model.bones):
                    use=weights[:,b]>0
                    if not use.any() or bone not in rest:continue
                    col=np.array([pose.get(bone,rest[bone])[:,0] for pose in frames])
                    if bone in STRETCH and part["role"] in ("body","outfit"):
                        col[:,:3]*=WIDTH[i]
                    col[:,3]*=WIDTH[i]
                    axis=np.linalg.inv(rest[bone])@col.T
                    depth[use]+=np.einsum("ab,bc->ac",points[use]*weights[use,b,None],axis)
                rear=depth.min()*SCALE[i,0]-.822-(.116 if i==6 else 0.)
                self.assertGreater(rear,-1.32+.20,(name,part["path"],rear))

    def test_runtime_slots(self):
        script=(PROJ/"plugin/rokugan/RokuganCastleFind.sk").read_text(encoding="utf8")
        rows=re.findall(r'^    (M\d+)=\[(\d+),(\d+),(\d+),([.\d]+),([.\d]+),([.\d]+)\]',script,re.M)
        self.assertEqual(len(rows),32)
        for mid,e,item,flag,x,y,z in rows:
            self.assertEqual(scene.SITES[mid],(f"#{e}#",f"I{item}",f"G{flag}",f"G{int(flag)+1}"))
            a,b,c=scene.position(mid)
            self.assertEqual((float(x),float(z)),(a/2,c/2))
            self.assertAlmostEqual(float(y),b/2,delta=.020)

    def test_slots(self):
        import gen_maps as gm
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        markers=gm.quest_item_records(maps)
        active={mid:deepcopy(maps[mid]) for mid in scene.SITES}
        for mid,(k,item,take,found) in scene.SITES.items():
            p=scene.position(mid)
            self.assertIn([v/2 for v in p]+[take,found],markers[mid])
            raw=scene.original(active[mid],mid)
            if mid in scene.HEDGES:
                self.assertEqual(raw["event"][k]["pos"][:3],[56,4,22])
                self.assertEqual(p,[56,4,25 if mid=="M586" else 20])
            if mid in scene.MOVED:
                self.assertEqual(raw["event"]["#8#"],active[mid]["event"]["#8#"])
                self.assertEqual(raw["event"][k]["pos"][:3],[56,4,22])
                self.assertEqual(raw["event"][k]["mdl"]["r"][3:],[1.5,3.,1.])
                self.assertEqual(active[mid]["event"][k]["mdl"]["r"][3:],[.68,3.,1.])
                self.assertEqual(p,[60,4,22])
            maps[mid]=raw
        for legacy in (False,True):
            if legacy:
                for mid,(k,*_) in scene.SITES.items():
                    maps[mid]=scene.original(active[mid],mid)
                    row=maps[mid]["event"][k]["page"][0]["cmdblock"]
                    del row[2:4]
                    del row[0]
                scene.stage(maps)
            gm.migrate_fetch_quest_items(maps)
            scene.stage(maps)
            scene.stage(maps)
            self.assertEqual(gm.quest_item_records(maps),markers)
            for mid in scene.SITES:self.assertEqual(maps[mid],active[mid])

    def test_assets(self):
        from human_fit import mesh,read
        import castle_find_assets
        with tempfile.TemporaryDirectory() as folder:
            castle_find_assets.build(Path(folder))
            files=list(Path(folder).iterdir())
            self.assertEqual(len(files),68)
            for f in files:
                self.assertTrue(f.read_bytes()==read("resource/native_environment/"+f.name),f.name)
        for _,item,_,_ in scene.SITES.values():
            pts=mesh("native_environment/castle_"+item.lower())[0].points*.03125
            self.assertAlmostEqual(pts[:,1].min(),0.,delta=.0005)
            self.assertLess(abs(pts[:,0]).max(),.146)
            self.assertLess(abs(pts[:,2]).max(),.076)
            high=pts[pts[:,1]>.0581]
            if len(high):
                self.assertLessEqual(abs(high[:,0]).max(),.051)
                self.assertLessEqual(abs(high[:,2]).max(),.048)
                self.assertLessEqual(high[:,1].max(),.146)

if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="fort_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
