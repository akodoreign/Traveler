"""Three mounted Daidoji and the surviving men on the ridge after X035."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import crane_camp as camp
import playbot
import ridge_farewell as farewell
import ridge_riders as riders
from test_ridge_farewell import BASE, ORDER, OUT, PROJ


TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
CASES={"eight","all","two","one","loss","retry","cut"}
IN=["ride535","ride1598","ride2854","ride3350","watch807","watch1582",
    "plea504","plea1552","answer722","answer1744"]
OUTCOME=["free604","free1118","free2276","free3013","gone589","gone1518"]


class Riders(unittest.TestCase):
    def test_preserve_ridge(self):
        import gen_maps as gm
        live=json.loads((PROJ/"data/map.json").read_bytes())["M215"]
        for source in (live,{"event":gm.border_ridge()[1].ev}):
            room=riders.original(source,"M215") if source is live else deepcopy(source)
            stage={"M215":room}
            camp.stage(stage)
            farewell.stage(stage)
            old=deepcopy(room)
            before=camp.touch(old["event"],7)
            for _ in range(2):
                camp.stage(stage)
                farewell.stage(stage)
                riders.stage(stage)
                self.assertEqual(riders.original(room,"M215"),old)
                new=camp.touch(room["event"],7)
                self.assertEqual(new[:3],before[:3])
                self.assertEqual(len(new),len(before)+8)
                self.assertEqual(new[11:18],before[6:13])
                self.assertEqual(new[-5:],before[-5:])
            if source is live:self.assertEqual(room,live)

    def test_stance(self):
        from human_fit import frame,mesh,skin
        coat=mesh("native_tailoring/L_daidoji_crane2")[0]
        for f in range(171):
            pose=frame("native_environment/ridge_iron",f)
            if f<78:
                # The mounted near arm inherits a mirrored collar. A
                # reflected rotation converted to a quaternion here
                # makes the blade point back through his shoulder.
                axis=pose["handN"][2,:3]
                self.assertGreater(axis[1],.855)
                self.assertLess(axis[2],-.19)
                self.assertGreater(pose["handN"][3,1],76.)
            else:
                y=skin(coat.points,coat.weights(),coat.bones,pose)[:,1].min()
                self.assertLess(abs(y*.01125*1.022+.005),.0003)


def launch(tag,case):
    assert case in CASES
    flags=BASE+",G352,G379,G1363,G353=1,G380,G354,G355,G356=1,G357,G1227=26"
    steps=["wait 7551",TRACE,"hold right 935"]
    if case=="retry":
        steps+=["wait 28012","untilmap M215 39000","wait 1740",TRACE,"hold right 947"]
    if case=="loss":steps+=["wait 53480"]
    else:steps+=["until G358 148000","wait 11453",TRACE]
    _,late=playbot._launch(tag,"M215",51,20,steps,lead="P101",party=ORDER.split(",",1)[1],
        lv="1" if case=="loss" else "25" if case=="eight" else "82",vars_=flags,
        hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"clock 5.75","encinc 0"],secs=245)
    assert not late


def grip(s,marks):
    from human_fit import frame
    from math import sin,cos
    import numpy as np
    rows=re.findall(r"^\[RIDE-GRIP\] (\w+) (\d) (.+)$",s,re.M)
    assert [(name,int(i)) for name,i,_ in rows]==[(m,i) for m in marks for i in range(3)]
    for name,i,row in rows:
        f,x,y,z,h,a,b,c=map(float,row.split())
        assert 0.<=f<=77.
        rot=np.array([[sin(h),0.,cos(h)],[0.,1.,0.],[-cos(h),0.,sin(h)]])
        scale=np.array([.955,1.022,.955])*.01125
        def center(n):
            bone=frame("native_environment/ridge_iron",n)["handN"]
            return (np.array([-1.21,3.74,.05,1.])@bone)[:3]*scale@rot
        u=f%1.
        want=[x,y,z]+(1.-u)*center(int(f))+u*center(min(77,int(f)+1))
        error=np.linalg.norm(np.array([a,b,c])-want)
        assert error<.001,(name,i,f,error)


def verify(tag,case):
    s=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in s and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|field unavailable|cast unavailable",s)
    retry=case=="retry"
    won=case!="loss"
    fights=2 if retry else 1
    assert s.count("[RIDGE-LOCK] E0")==fights
    assert s.count("[RIDGE] fight M825 G100000 T"+ORDER)==fights
    assert s.count("[RIDGE-INTERRUPT] 0")==int(retry)
    for text in ("Dawn. Three Daidoji generals","She said the Crab would come at dawn.",
                 "She says that to everyone, general.","Miyako's charm holds them"):
        assert s.count(text)==fights,text
    assert s.count("[RIDGE-OUT] V0 P0 H1 MM215")==fights+int(won)
    assert s.count("On the ridge, the woman in white is gone.")==int(won)
    assert s.count("Doji Miyako leaves the ridge")==int(won)
    # A queued strike can finish while the interrupted attempt winds down.
    # Its casualties do not belong to the new battle.
    attempts=s.split("[RIDGE] fight M825 G100000 T"+ORDER)[1:]
    if retry:
        assert "[RIDGE-INTERRUPT] 0" in attempts[0]
        assert "[RIDGE] check M215 G100000 " in attempts[0]
        assert "[RIDE] free" not in attempts[0] and "[RIDE] gone" not in attempts[0]
    saved=attempts[-1].count("Daidoji General is freed")
    assert attempts[-1].count("Daidoji General was killed (not freed)")==3*int(won)-saved
    if case in {"one","two","all"}:
        need={"all":3,"one":1,"two":2}[case]
        assert f"[RIDGE-BREAKS] {need}" in s and saved==need
    if won:
        assert s.count("All three generals stand blinking")==int(saved==3)
        assert s.count("Not every general walks away")==int(saved<3)
        assert f"[RIDGE] check M218 G1011{int(saved<3)}{saved} T{ORDER}" in s
    else:
        assert "[RIDGE] fallen M825 G100000" in s and "ARRIVE M218" not in s
        assert "DEFEATED..." in s
    marks=IN[:2] if case=="cut" else IN[:]
    if retry:marks+=["again_"+m for m in IN]
    grip(s,marks)
    if won:marks+=OUTCOME
    rows=re.findall(r"^\[RIDE\] (\w+) O1 R(\d) H(\d) S(\d) T(\d+) L(\d) M(\d) A(\d) G(\d) P(\S+)$",s,re.M)
    assert [row[0] for row in rows]==marks,rows
    for name,*numbers,team in rows:
        assert team==ORDER
        expected=(3,3,3,21,6,1,0,0)
        if name.startswith("free"):expected=(0,0,3-saved,0,0,0,saved,saved)
        if name.startswith("gone"):expected=(0,0,0,0,0,0,0,saved)
        assert tuple(map(int,numbers))==expected,(name,numbers)
        assert (OUT/tag/f"{tag}_{name}.png").stat().st_size>4096
    print(tag,len(rows),"shots,",fights,"battle(s),",saved,"freed",flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag="riders_"+sys.argv[2]+"_"+case
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
