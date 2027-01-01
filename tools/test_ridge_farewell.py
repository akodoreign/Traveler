"""Observe the actual party owner, farewell motion, release and X035 on the ridge."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import playbot
import ridge_farewell as farewell
from test_crane_camp import BASE, OUT, PROJ


TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CASES={"full","goro","eight","space","cut","together","loss","retry"}
ORDER="P101,P100,P102,P103,P104,P105,P106,P107"
SHOTS=["company563","company1343","company2285","company2979",
       "road591","road1454","road1977","road2561","road3136","road3648"]


class Parting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room=json.loads((PROJ/"data/map.json").read_bytes())["M215"]

    def test_exact_scope(self):
        from gen_maps import border_ridge
        import crane_camp as camp
        for raw in (self.room,{"event":border_ridge()[1].ev}):
            m={"M215":deepcopy(raw)}
            camp.stage(m)
            orig=farewell.original(m["M215"],"M215")
            before=camp.touch(orig["event"],7)
            ref=deepcopy(before[2]["cmdblocks"][0][-2]["cmdblocks"][0])
            self.assertEqual([c["cmd"] for c in ref],
                ["cmd_memberop","cmd_compute","cmd_showmsg","cmd_showmsg"])
            for _ in range(2):
                camp.stage(m)
                farewell.stage(m)
                after=camp.touch(m["M215"]["event"],7)
                arm=after[2]["cmdblocks"][0][-2]["cmdblocks"][0]
                self.assertEqual(arm,[farewell.COMPANY,ref[2],farewell.ROAD,
                                      farewell.END,ref[0],ref[1],ref[3]])
                self.assertEqual(farewell.original(m["M215"],"M215"),orig)
                self.assertEqual(after[3:],before[3:])
                if raw is self.room:self.assertEqual(m["M215"],raw)

    def test_only_the_real_overflow(self):
        import crane_camp as camp
        entry=camp.touch(self.room["event"],7)
        self.assertEqual(entry[2]["reqs"],camp.SPLIT+[camp.flag("G380")])
        check,when,restore=entry[2]["cmdblocks"][0][-3:]
        self.assertEqual(check,camp.code("W = ::Rokugan.craneOverflow();"))
        self.assertEqual(when["reqs"],[camp.flag("W")])
        self.assertEqual(restore,camp.REJOIN)
        self.assertEqual(str(self.room).count("::Rokugan.ridgeFarewell("),3)
        battle=next(i for i,c in enumerate(entry) if c.get("gid")==35)
        self.assertEqual(entry[battle]["losefunc"],0)
        self.assertEqual(entry[battle+1]["cmdblocks"][1][0],camp.code("::Rokugan.craneRetry();"))

    def test_footwork(self):
        import ridge_farewell_assets as a
        from human_fit import frame,mesh,person,skin
        import numpy as np
        coat=mesh(person("side_yosai",runtime=True)[1]["path"])[0]
        weights=coat.weights()
        for f in range(a.END+1):
            m=frame("native_environment/ridge_parting",f)
            points=skin(coat.points,weights,coat.bones,m)
            self.assertLess(abs(points[:,1].min()*a.SIZE[1]-.0006),.0013,f)
            _,steps=a.feet(f)
            for side,bone in ((-1,"footN"),(1,"footF")):
                pt=m[bone][3,:3]*a.SIZE
                offset=pt-[a.stride(f)*-1.,a.SOLE*a.SIZE[1],0.]
                self.assertLess(np.linalg.norm(offset-steps[side][0]),.002,(f,bone))


def launch(tag,case):
    assert case in CASES
    flags=BASE+",G352,G379,G1363,G353="+("2" if case=="together" else "1")
    roster=ORDER.split(",")[1:]
    if case=="goro":roster[0]="P123"
    if case in ("space","together"):
        roster[-1]="P132"
        flags+=",G608"
    # Opening the road reloads the border camp. Let this finish before
    # moving to the last few metres of the approach on M215.
    steps=["wait 7394",TRACE,"hold right 842","until G380 41000","wait 1072",TRACE,
           "wait 6556","untilmap M214 16000","wait 860",TRACE,
           "warp M215 51 20","untilmap M215 26000","wait 3174",TRACE,"hold right 935"]
    start=("M214",25,20)
    if case in ("space","together","eight"):
        # The camp launch hook reconstructs the suspended member when
        # loading older saves that only carried the split flags.
        flags+=",G380,G354,G355,G356=1,G357,G1227=26"
        start=("M215",51,20)
        steps=["wait 7551",TRACE,"hold right 935"]
    if case=="retry":
        steps+=["wait 24466","untilmap M215 39000","wait 1740",TRACE,"hold right 947"]
    if case=="loss":
        steps+=["wait 49380"]
    else:
        steps+=["until G358 148000","wait 1606",TRACE]
    _,late=playbot._launch(tag,*start,steps,lead="P101",party=",".join(roster),
        lv="1" if case=="loss" else "82",vars_=flags,hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"clock 5.75","encinc 0"],secs=242)
    assert not late


def check_motion(s,marks):
    import numpy as np
    from math import cos,sin
    from human_fit import frame
    import ridge_farewell_assets as a
    # sceneJoint sees the source matrices. The renderer subsequently
    # widens Yosai's X/Z offsets, including the foot positions.
    scale=a.SIZE/[1.14,1.,1.14]
    path="native_environment/ridge_parting"
    rows=re.findall(r"^\[PARTING-FRAME\] (\w+) O1 F(\S+) X(\S+) Y(\S+) Z(\S+) H(\S+)",s,re.M)
    assert [row[0] for row in rows]==marks
    for shot,f,x,y,z,h in rows:
        f=float(f)
        h=float(h)
        place=np.array([x,y,z],float)
        forward=np.array([[sin(h),0.,cos(h)],[0.,1.,0.],[-cos(h),0.,sin(h)]])
        assert abs(a.feet(f)[0]-h)<.0001
        assert np.linalg.norm(place-[25.69,1.9994,9.73]-forward[0]*a.stride(f))<.0002
        joints=re.findall(rf"^\[PARTING-JOINT\] {shot} (\w+) (.+)$",s,re.M)
        assert [n for n,_ in joints]==["handN","head","footN","footF"]
        for n,xyz in joints:
            lo=frame(path,int(f))[n][3,:3]
            hi=frame(path,int(f)+1)[n][3,:3]
            want=(lo+(hi-lo)*(f%1.))*scale
            got=(np.fromstring(xyz,sep=" ")-place)@forward.T
            assert np.linalg.norm(got-want)<.0025,(shot,n,got,want)


def verify(tag,case):
    s=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|\(auto\):|field unavailable|cast unavailable",s)
    show=case in {"full","goro","cut","loss","retry"}
    assert s.count("Company! Then I'll wait")==int(show)
    marks=re.findall(r"^\[PARTING-FRAME\] (\w+) O1",s,re.M)
    assert marks==(SHOTS[:6] if case=="cut" else SHOTS if show else []),marks
    assert s.count("[PARTING-OUT] V0 P0 H1")==int(show)
    assert s.count("Togashi Yosai waits beside the inns.")==int(show)
    who="P123" if case=="goro" else "P100"
    expected=ORDER.replace("P100",who)
    if case in ("space","together"):expected=expected.replace("P107","P132")
    arrival=expected if case=="together" else expected.replace(who,"P132" if show else "-")
    c="C- A0" if case=="together" else f"C{who} A1"
    joins="G1100" if case in ("space","together") else "G1000"
    entry="G1000" if case=="eight" else "G1100"
    assert f"[PARTING] check M215 {entry} {c} R0 X{int(show)} T{arrival}" in s
    if show:
        check_motion(s,marks)
        for shot in marks:
            assert (OUT/tag/f"{tag}_{shot}.png").stat().st_size>4096
            assert re.search(rf"^\[PARTING-FRAME\] {shot} .* V{who} T{arrival}$",s,re.M)
        assert s.index("Company! Then I'll wait")<s.index("[PARTING-FRAME] road591")<s.index("Togashi Yosai waits")
    fight=re.findall(r"^\[PARTING\] fight M825 (.+)$",s,re.M)
    joined="C- A0 R0" if case=="together" else f"C{who} A0 R1"
    assert fight==[f"{joins} {joined} X0 T{expected}"]*(2 if case=="retry" else 1),fight
    if case=="retry":
        assert s.count("[PARTING-LOCK] E0")==2
        assert s.count("[PARTING-INTERRUPT] requested 0")==1 and re.search(r"FORCE END\.+ 0",s)
        assert f"[PARTING] check M215 G1000 C{who} A1 R0 X0 T{expected.replace(who,'-')}" in s
    if case=="loss":
        assert "[PARTING] fallen M825 G1000" in s and "BOT flag G358 set" not in s
        assert s.index("[PARTING] fallen") < s.index("ARRIVE M000")
        assert "DEFEATED..." in s
    else:
        assert "BOT flag G358 set" in s
        assert f"[PARTING] check M215 {joins[:3]}11 C- A0 R0 X0 T{expected}" in s
    print(tag,len(marks),flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="parting_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
