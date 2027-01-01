"""Two real send-backs, the fork instead and an interrupted descent at M411."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import shahai_steps as steps
from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
OUT = ROOT / "_art/preview/bot"
TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
VISITS = ("send", "alone", "keep", "stop")


class StairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        room = json.loads((PROJECT/"data/map.json").read_bytes())["M411"]
        cls.before = steps.original(room)
        cls.rooms = {"M411":deepcopy(cls.before)}
        steps.stage(cls.rooms)

    def test_ownership_and_inverse(self):
        new = deepcopy(self.rooms)
        steps.stage(new)
        self.assertEqual(new,self.rooms)
        self.assertEqual(steps.original(new["M411"]),self.before)
        script = (PROJECT/"plugin/rokugan/RokuganShahaiSteps.sk").read_text(encoding="utf8")
        self.assertRegex(script,r'(?m)^r\.shahaiSteps<-function\(k\)')
        self.assertIn('st.mainevent!=st.getEvent(9)',script)
        self.assertIn('r.holdRoadVisit(st,9,down,k,holds,k=="down")',script)
        self.assertNotIn("::rpgvar",script)

    def test_alternatives(self):
        old=steps.arms(self.before)
        back,alone,keep=steps.arms(self.rooms["M411"])
        for i,b in enumerate((back,alone)):
            self.assertEqual(b,old[i][:3]+[steps.DOWN,old[i][3],steps.CLEAR])
            self.assertEqual([key(c["name"],c["text"]) for c in b if c.get("text")],
                             ["326325568","-734652343","1179378331","688479110"])
        self.assertEqual(keep,old[2][:4]+[steps.SHOW,steps.TAKE,old[2][4],steps.END]+old[2][5:])
        self.assertEqual(key(keep[6]["name"],keep[6]["text"]),"-389461716")
        self.assertEqual(keep[8]["itemid"],"I416")

    def test_shared_source(self):
        old=deepcopy(self.before)
        menu=old["event"]["#9#"]["page"][1]["cmdblock"][0]["cmdblocks"][0][6]["cmdblocks"]
        menu[1][0]["cmdblocks"][0]=menu[0][0]["cmdblocks"][0]
        steps.stage({"M411":old})
        self.assertEqual(old,self.rooms["M411"])

    def test_fitted_descent(self):
        # Check actual packed poses and the live tailored boots on both rigs.
        import numpy as np
        import human_fit as h
        import shahai_steps_motion as walk
        path="native_environment/shahai_steps"
        self.assertTrue(all(len(p["keys"])==290 for p in h.motion(path)))
        hands=[]
        # Opposing vertices on Shahai's inside palm and the runner's ring finger.
        for i,(role,point) in enumerate(zip(walk.ROLES,(9634,8556))):
            size=walk.scale(role)
            costume=h.person(role,runtime=True)
            body=h.mesh(costume[0]["path"])[0]
            gloves=body.weights()[[point]]
            boots=h.mesh(costume[1]["path"])[0]
            lower=boots.points[:,1]<29.
            v=boots.points[lower]
            w=boots.weights()[lower]
            hand=[]
            for f in range(walk.END+1):
                pose=h.frame(path,i*(walk.END+1)+f)
                palm=h.skin(body.points[[point]],gloves,body.bones,pose)[0]*size
                hand.append(palm+walk.Z*(2*i-1)*walk.GAP)
                shoe=h.skin(v,w,boots.bones,pose)*size
                u=f/walk.STEP
                depth=np.clip(np.floor(shoe[:,0]+u+10.5-walk.ROOT),0.,3.)
                clearance=np.min(shoe[:,1]+.5*(depth-u))
                self.assertGreaterEqual(clearance,0.,(role,f))
                # The drop itself is airborne. Else at least one sole bears weight.
                if f%walk.STEP not in range(14,25):
                    self.assertLess(clearance,.0018,(role,f))
            hands.append(np.array(hand))
        gap=np.linalg.norm(hands[0]-hands[1],axis=1)
        self.assertGreater(gap.min(),0.)
        self.assertLess(gap.max(),.0015)


def verify(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    marks=re.findall(r"^\[STEPS\] (\d+) ms\d+ side_shahai side_mirumotosentry V2 L1 H0 I0$",log,re.M)
    keep=case=="keep"
    count=0 if keep else 3 if case=="stop" else 6
    assert marks==list(map(str,range(count))),marks
    images=[f"step{i}"for i in range(count)]
    if keep:
        assert re.findall(r"\[STAIR-FORK\] (\w+) F1 I0 G1",log)==["show","take"]
        images+=["show","take"]
    if case=="stop":
        assert "[STEPS-STOP] release1 actors0 party1 hero1" in log
    for fragment in images+["field"]:
        assert (folder/f"{tag}_{fragment}.png").stat().st_size>4096
    assert log.count(steps.DEPART)==int(not keep)
    assert log.count(steps.HANDOFF)==int(keep)
    assert log.count("Got Karasu's Tuning Fork.")==int(keep)
    assert log.count("CHOICE 1: Not yet.")==1
    team=8 if case=="stop" else 1 if case=="alone" else 4
    flags=f"{int(case!='alone')}1{int(keep)}"
    end=f"[STEPS-END] M411 free1 actors0 hero1 team{team} G{flags} I{int(keep)} R0 O146"
    assert log.count(end)==2,end
    print(tag,images,end,flush=True)


def visit(case,label,recheck):
    import playbot
    assert case in VISITS and re.fullmatch(r"[a-z0-9]+",label)
    tag="stair_"+label+"_"+case
    if not recheck:
        flags="G1026,G060=12"+("" if case=="alone" else ",G1000")
        actions=["wait 3134",TRACE,"warp M411 8 13","until G1027 19800","untilmap M411 65000",
                 "wait 979",TRACE,"shot "+tag+"_field","warp M903 27.5 22.5","wait 2076",
                 "warp M411 8 13","wait 3180",TRACE,"wait 525"]
        _,late=playbot._launch(tag,"M903",27.5,22.5,actions,vars_=flags,
            choice="1,1" if case=="keep" else "0,1",lead="P106",lv="54",
            party="P101,P102,P103" if case in ("send","keep") else "",
            hidden=True,laptop=True,quiet=True,fast=True,secs=133,
            extra=[tag,"clock 11.","encinc 0"])
        assert not late
    verify(tag,case)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:] or VISITS:
            visit(case,sys.argv[2],sys.argv[1]=="--verify")
    else:
        unittest.main()
