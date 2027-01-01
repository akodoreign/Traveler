"""Walk up to EP305 with an active escort, a reserve, or an out-of-date roster flag."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import tempfile
import unittest

import playbot
import sanae_recall as scene
from test_border_report import BASE, OUT, PROJ
from crane_camp import access
from port_dispatch import BRING


TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CASES={"named","eight","stale","absent","cut","repeat","away","prior","conference"}
MARKS=["answer548","answer1391"]+["gather"+str(t) for t in (512,1498,1964,2279,2696,3212,3688,3901,4492,5186)]


class Invitation(unittest.TestCase):
    def setUp(self):
        self.room=json.loads((PROJ/"data/map.json").read_bytes())["M217"]

    def test_stage_and_raw(self):
        raw=scene.original(self.room,"M217")
        candidate={"M217":deepcopy(raw)}
        scene.stage(candidate)
        self.assertEqual(candidate["M217"],self.room)
        fresh=deepcopy(raw)
        fresh["event"]["#6#"]["page"].pop()
        scene.stage({"M217":fresh})
        scene.stage({"M217":fresh})
        self.assertEqual(fresh,self.room)
        self.assertEqual(scene.original(fresh,"M217"),raw)
        self.assertEqual(scene.original(fresh,"M220"),fresh)

    def test_escort_and_guest(self):
        c=self.room["event"]["#6#"]["page"][2]["cmdblock"]
        old=scene.plain(c)
        self.assertEqual(c[:2],access(BRING))
        self.assertEqual([x for x in c if x.get("lvar")=="G1649"],[old[1]])
        self.assertEqual([x for x in c if x["cmd"]=="cmd_showmsg"],[old[0],old[2]])
        self.assertEqual([c[i] for i in (2,5,7)],list(map(scene.cue,("answer","gather","end"))))
        self.assertEqual(c[-1],old[-1])

    def test_equipped_sleeves_and_dispatches(self):
        import numpy as np
        from human_fit import mesh,person,read,skin,frame
        from sanae_recall_assets import SCALE,FLOOR,END,TOP,build
        with tempfile.TemporaryDirectory() as folder:
            build(Path(folder))
            files=list(Path(folder).iterdir())
            self.assertEqual(len(files),7)
            for f in files:
                self.assertEqual(f.read_bytes(),read("resource/native_environment/"+f.name),f.name)
        woman=person("side_sanae",runtime=True)
        outfit=mesh(woman[1]["path"])[0]
        w=outfit.weights()
        for f in range(0,END+1,4):
            pose=frame("native_environment/sanae_reach",f)
            pts=skin(outfit.points,w,outfit.bones,pose)*SCALE+[0.,FLOOR,0.]
            self.assertLess(abs(min(pts[:,1])),.0006,f)
            # The robe can hang under the tabletop between the four legs.
            table=pts[(pts[:,0]>.148)&(abs(pts[:,2])<.403)&(pts[:,1]>.5)]
            self.assertGreater(table[:,1].min(initial=1.),TOP+.004,f)
            self.assertFalse(((pts[:,0]>.17)&(abs(pts[:,2])>.317)&(pts[:,1]<TOP)).any(),f)


def launch(tag,case):
    flags=BASE.replace("G351,","").replace("G1227=28","G1227=25")
    if case=="prior":flags=flags.replace(",G1649","")
    if case=="away":flags+=",G385"
    if case=="conference":flags+=",G352,G379,G353=2,G380"
    absent=case in ("absent","stale")
    lead="P104" if absent or case=="eight" else "P101"
    crew="P100,P102,P103,P105,P106,P107,P101" if case=="eight" else ""
    # Walk the full formation in from the courtyard, leaving all followers
    # trailing the lead before checking the right speaker.
    plan=["wait 8181",TRACE]
    if case=="eight":plan+=["goto 19 14 7400","wait 550"]
    plan+=["face 19 16","wait 1321",TRACE]
    if case not in ("away","absent"):
        plan+=["hold z 122","wait 1497","untilmap M217 26000","wait 1082",TRACE]
        if case=="repeat":
            plan+=["face 19 16","wait 1130",TRACE,"hold z 122","wait 1398",
                   "untilmap M217 18000","wait 767",TRACE]
    plan+=["shot "+tag+"_after"]
    _,late=playbot._launch(tag,"M217",19,11.5 if case=="eight" else 13.91,plan,lead=lead,party=crew,vars_=flags,lv="29",
        hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"clock 11.1","encinc 0"],secs=105)
    assert not late


def grips(folder,s,marks):
    from human_fit import frame
    from sanae_recall_assets import SCALE,grasp
    import numpy as np
    readings=re.findall(r'^\[FETCH-GRIP\] (\w+) (.+)$',s,re.M)
    assert [k for k,_ in readings]==marks
    live=dict(re.findall(r'^\[FETCH-HANDS\] (\w+) (.+)$',s,re.M))
    assert list(live)==marks
    for key,row in readings:
        f,*coords=map(float,row.split())
        assert 0.<=f<=166.
        for i,side in enumerate(("N","F")):
            sign=2*i-1
            a=np.array(coords[3*i:3*i+3])
            if f<(61 if i==0 else 100):
                want=[9.787,1.738,8.+sign*.167]
            else:
                def sample(t):
                    wrist=frame("native_environment/sanae_reach",t)["hand"+side][3,:3]*SCALE
                    return [9.5,1.00464,8.]+wrist+np.array([0.,-.0356,-sign*.0259])@grasp(sign)
                u=f%1.
                want=sample(int(f))*(1.-u)+sample(min(166,int(f)+1))*u
                pos=np.array(list(map(float,live[key].split()))[3*i:3*i+3])
                at=pos+np.array([0.,-.0356,-sign*.0259])@grasp(sign)
                assert np.linalg.norm(a-at)<.001,(key,a,at)
            assert np.linalg.norm(a-want)<.001,(key,a,want)
        assert (folder/f"{folder.name}_{key}.png").stat().st_size>4096


def verify(tag,case):
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|BOT STUCK|NOT reached|field unavailable|cast unavailable",s)
    fetch=case in {"named","eight","repeat","cut","conference"}
    rows=re.findall(r'^\[FETCH-ROOM\] M217 D(-?\d+) F1 V(\d) C(\d) W(\d) S(\d) T(\S+)$',s,re.M)
    assert len(rows)==(5 if case=="repeat" else 2 if case in {"absent","away"} else 3),rows
    team=rows[0][-1]
    if case=="eight":
        assert sorted(team.split(","))==[f"P{i}" for i in range(100,108)] and team.split(",").index("P101")>=4
    else:assert team==("P104" if case in ("stale","absent") else "P101")
    assert all(t[-1]==team for t in rows)
    if case in {"absent","away"}:
        assert all(t[1]=="0" and t[0]!="6" for t in rows)
    else:
        assert rows[1][:3]==("6","1","1"),rows
        assert rows[-1][1:3]==("1","1"),rows
    assert rows[1][3:5]==(("0","1") if case=="prior" else ("1","0"))
    assert rows[-1][3:5]==(("0","1") if fetch or case=="prior" else ("1","0"))
    assert s.count("MSG Doji Sanae: So. You need me after all, Rensei-san.")==int(fetch)
    assert s.count("MSG : Lady Sanae gathers her fan and her scrolls.")==int(fetch)
    assert s.count("MSG : "+BRING)==int(case=="stale")
    assert s.count("MSG Doji Sanae: Say nothing yet, Rensei-san.")==int(case in ("repeat","prior"))
    assert s.count("[FETCH-OUT] V0 P0 H1")==int(fetch)
    samples=re.findall(r'^\[FETCH\] (\w+) O1 G(\d) S(\d) T(\S+)$',s,re.M)
    marks=MARKS[:6] if case=="cut" else MARKS if fetch else []
    assert [k for k,*_ in samples]==marks,samples
    # A rapid advance may clear G1649 before the first hold ends. The
    # guest transition is one-way, and complete by the first pickup.
    assert all(t==team and w!=u and (k.startswith("answer") or u=="1") for k,w,u,t in samples)
    assert [u for _,_,u,_ in samples]==sorted(u for _,_,u,_ in samples)
    grips(folder,s,marks)
    print(tag,len(marks),"contacts and scene frames",rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            assert case in CASES
            tag="fetch_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
