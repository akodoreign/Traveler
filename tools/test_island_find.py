"""All town and island near Checks, including the items villagers receive."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import tempfile
import unittest

import island_find as scene
import playbot
from test_garden_night import OUT,PROJ


TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CASES=("net","incense","chart","seal","bell","notes","tube","feather","wicks","hook","flute")
TOWNS=("salt","lantern","sickle","dispatch","pattern","muster","pilgrim","treaty","tapers","ledger",
       "foxglove","festival","persimmons","clapper","rosewater","mountain","bridle","pigment","gauze",
       "lye","winter","cedarbox","lunch")
EXTRA={"cut":3,"eight":5,"prior":6,"closed":7}
MARKS=("reach574","reach1812","reach2688","reach3673","lift486","lift1114","lift1717","lift2077")


def number(case):
    kind=case.removeprefix("town")
    if kind in TOWNS:return TOWNS.index(kind)
    if case.startswith("town"):return EXTRA[kind]
    return 23+(CASES.index(kind) if kind in CASES else EXTRA[kind])


def site(case):
    n=number(case)
    return f"M{630+n if n<23 else 750+n-23}"


def leader(case):
    n=number(case)
    return 7 if case.endswith("eight") else (n if n<23 else n-23)%8


def launch(tag,case):
    n=number(case)
    mid=site(case)
    i=leader(case)
    case=case.removeprefix("town")
    party="P101,P106,P105,P104,P100,P102,P103" if case=="eight" else ""
    g=1508+n*3
    flags="G000" if case=="closed" else f"G{g}"+(f",G{g+1}" if case=="prior" else "")
    plan=["wait 7301"]
    if party:plan+=["goto 89 44.58 6600"]
    plan+=["face 89 47","wait 865",TRACE,"shot "+tag+"_start","hold z 117","wait 1401",
           "untilmap "+mid+" 29000","wait 902",TRACE,"hold z 119","wait 1691",TRACE,"shot "+tag+"_after"]
    _,late=playbot._launch(tag,mid,89,41.75 if party else 44.58,plan,lv="38",
        lead="P"+str(100+i),party=party,vars_=flags,hidden=True,quiet=True,laptop=True,fast=True,
        extra=[tag,"clock 13.5","encinc 0"],secs=103)
    assert not late


def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|field unavailable|cast unavailable",s)
    n=number(case)
    i=leader(case)
    hero=f"P{100+i}"
    mid=site(case)
    case=case.removeprefix("town")
    trace=re.findall(r'^\[FIND-SITE\] '+mid+r' D(-?\d+) V(\d) B0 C1 I(\d+) G(\d\d) P(\S+) T(\S+)$',s,re.M)
    assert len(trace)==3,trace
    team=trace[0][-1]
    assert all(t[-1]==team for t in trace) and team.split(",")[0]==hero,team
    if case=="eight":assert sorted(team.split(","))==[f"P{100+j}" for j in range(8)]
    else:assert team==hero
    live=case not in ("prior","closed")
    first,done,back=trace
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
    for k,row in vals:
        f,*coords=map(float,row.split())
        assert 0.<=f-i*COUNT<COUNT
        if not k.startswith("lift"):continue
        target,n,b=np.array(coords).reshape(3,3)
        # m.joint reports before the native skin width is applied about
        # the actor's body, even on the field. Compare rendered wrists.
        pivot=np.array([44.5,0.,22.678-(.116 if i==6 else 0.)])
        for side,p in ((1,n),(-1,b)):
            p=pivot+(p-pivot)*[WIDTH[i],1.,WIDTH[i]]
            want=target+[side*.102,-PALM[i],-.084]
            assert np.linalg.norm(want-p)<.0014,(k,want,p)


class PickupTests(unittest.TestCase):
    def test_preserve_marker_and_migration(self):
        import gen_maps as gm
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        markers=gm.quest_item_records(maps)
        current={mid:deepcopy(maps[mid]) for mid in scene.SITES}
        original={mid:scene.original(room,mid) for mid,room in current.items()}
        for mid,(e,item,take,found) in scene.SITES.items():
            self.assertIn([44.5,2.,23.5,take,found],markers[mid])
            self.assertEqual(original[mid]["event"][e]["page"][0]["cmdblock"][1]["itemid"],item)
        for legacy,first in ((False,False),(True,False),(True,True)):
            for mid,(e,*_) in scene.SITES.items():
                maps[mid]=deepcopy(original[mid])
                if legacy:
                    del maps[mid]["event"][e]["page"][0]["cmdblock"][1:3]
            if first:scene.stage(maps)
            gm.migrate_fetch_quest_items(maps)
            scene.stage(maps)
            scene.stage(maps)
            self.assertEqual(gm.quest_item_records(maps),markers)
            for mid in scene.SITES:
                self.assertEqual(maps[mid],current[mid])
                self.assertEqual(scene.original(maps[mid],mid),original[mid])

    def test_shared_models(self):
        from human_fit import mesh,read
        import island_find_assets as art
        with tempfile.TemporaryDirectory() as folder:
            art.build(Path(folder))
            files=list(Path(folder).iterdir())
            self.assertEqual(len(files),73)
            for file in files:
                self.assertTrue(file.read_bytes()==read("resource/native_environment/"+file.name),file.name)
        for _,item,_,_ in scene.SITES.values():
            geom=mesh("native_environment/island_"+item.lower())[0].points*.03125
            self.assertAlmostEqual(geom[:,1].min(),0.,delta=.0005)
            self.assertLess(abs(geom[:,0]).max(),.149)
            self.assertLess(abs(geom[:,2]).max(),.079)
            self.assertLess(geom[:,1].max(),.147)

    def test_contact_at_both_heights(self):
        import numpy as np
        from human_fit import frame,mesh,person,skin
        from island_find_assets import COUNT,FINGERS,TRAVELERS,SCALE,WIDTH,parcel
        for i,name in enumerate(TRAVELERS):
            body=mesh(person("trav_"+name,runtime=True)[0]["path"])[0]
            weights=body.weights()
            labels=np.array(body.bones)[weights.argmax(axis=1)]
            for f in (115,131,156,187):
                w=frame("native_environment/island_lift",COUNT*i+f)
                for side in "NF":
                    use=[j for j,k in enumerate(labels) if k.startswith(("hand",)+FINGERS) and side in k]
                    pts=skin(body.points[use],weights[use],body.bones,w,WIDTH[i])*SCALE[i]
                    pts[:,1]-=.0015 if i==0 else 0.
                    pts[:,0]-=.116 if i==6 else 0.
                    rel=pts-parcel(f)
                    below=rel[(abs(rel[:,0])<.079)&(abs(rel[:,2])<.149)]
                    self.assertAlmostEqual(below[:,1].max(),-.010,delta=.001,msg=(name,f,side))
                    self.assertGreater(abs(pts[:,2]).min(),.068)

    def test_face_clearance(self):
        import numpy as np
        from human_fit import frame,mesh,person,skin
        from island_find_assets import COUNT,TRAVELERS,SCALE,WIDTH,parcel
        # Conservative hulls include the gilt lion and the bell on every
        # route, even if the current Traveler usually brings a flatter item.
        for i,name in enumerate(TRAVELERS):
            for pr in person("trav_"+name,runtime=True):
                if pr["role"] not in ("hat","mask","face"):continue
                model=mesh(pr["path"])[0]
                fit=pr.get("fit") or (1,1,1,0,0,0)
                for f in (80,115,123,145,149,175,187):
                    w=frame("native_environment/island_lift",COUNT*i+f)
                    pts=skin(model.points*fit[:3]+fit[3:],model.weights(),model.bones,w,WIDTH[i],True)*SCALE[i]
                    pts[:,1]-=.0015 if i==0 else 0.
                    pts[:,0]-=.116 if i==6 else 0.
                    for x,y,z in ((.048,.073,.051),(.079,.029,.149)):
                        d=np.maximum(abs(pts-parcel(f)-[0.,y,0.])-[x,y,z],0.)
                        self.assertGreater(np.linalg.norm(d,axis=1).min(),.06,(name,pr["path"],f))


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="find_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
