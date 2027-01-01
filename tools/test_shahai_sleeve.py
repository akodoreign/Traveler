"""Play both endings of Shahai's promise, including old and repeated visits."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import shahai_sleeve as meal

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"_art/preview/bot"
TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
ROUTES = {"keep":(1,1), "send":(1,0), "whole":(0,0), "legacy":(0,1), "stop":(1,0)}
CUES = "tug831 tug1554 palm839 promise542 flourish1283 flourish1806 share394 share1039".split()
FORK = "show1390 take580 take1606".split()


class Sleeve(unittest.TestCase):
    def setUp(self):
        loaded = json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())["M413"]
        self.before = meal.original(loaded,"M413")
        maps = {"M413":deepcopy(self.before)}
        meal.stage(maps)
        self.after = deepcopy(maps["M413"])
        meal.stage(maps)
        self.assertEqual(maps["M413"],self.after)
        if meal.PREFIX in str(loaded):
            self.assertEqual(loaded,self.after)

    def test_only_return(self):
        self.assertEqual(meal.original(self.after,"M413"),self.before)
        self.assertEqual(str(self.after).count(meal.PREFIX),7)
        self.assertEqual(str(self.after).count("::Rokugan.ironFork("),3)
        self.assertEqual(self.after["event"]["#10#"],self.before["event"]["#10#"])
        b = meal.block(self.after)
        self.assertEqual(b[9],meal.cue("end"))
        self.assertEqual(b[14]["cmdblocks"][0][4]["itemid"],"I416")

    def test_histories(self):
        for known in (False,True):
            for keep in (False,True):
                for arrived in (False,True):
                    for done in (False,True):
                        flags={"G1000":known,"G1028":keep,"G1029":arrived,
                               "G1031":done,"G1037":False,"G1227":False}
                        seen=[]
                        def commands(b):
                            for c in b:
                                if c["cmd"]=="cmd_if":
                                    if all(flags[t["lvar"]]==t["rvar"] for t in c["reqs"]):
                                        commands(c["cmdblocks"][0])
                                elif c.get("lvar")=="G1031":
                                    flags["G1031"]=True
                                else:
                                    seen.append(c)
                        for _ in range(3):
                            commands(self.after["event"]["#2#"]["page"][1]["cmdblock"])
                        go=arrived and not done
                        self.assertEqual(seen.count(meal.cue("tug")),int(go and known))
                        self.assertEqual(seen.count(meal.cue("bite")),int(go and keep))
                        self.assertEqual(sum(c.get("itemid")=="I416" for c in seen),int(go and not keep))
                        self.assertEqual(flags["G1031"],arrived or done)

    def test_paid_once(self):
        # Count the original grant, even if a player consumed the first
        # fork between the stair and the valley instead of keeping it.
        data=json.loads((ROOT/"_tools/rpgcobo-tool/project/data/map.json").read_bytes())
        hall=data["M411"]["event"]["#9#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        branch=hall[6]["cmdblocks"][0][0]["cmdblocks"][1]
        self.assertEqual([c["num"] for c in branch if c.get("itemid")=="I416"],[1])
        road=meal.block(self.after)[14]
        for keep in (False,True):
            first=branch if keep else []
            returned=road["cmdblocks"][0] if road["reqs"][0]["rvar"]==keep else []
            self.assertEqual(sum(c["num"] for c in first+returned if c.get("itemid")=="I416"),1)

    def test_skin(self):
        import numpy as np
        from human_fit import frame,mesh,person,skin
        from shahai_sleeve_assets import cake,tuning,SCALE,WIDTH,CENTRE,FORWARD

        def points(j,f,coat=False):
            key=("trav_tamotsu","side_shahai","trav_tamotsu","side_karasu")[j]
            body=mesh(person(key,runtime=True)[int(coat)]["path"])[0]
            weights=body.weights()
            order=(0,236,472,568)[j]
            pose=frame("native_environment/shahai_sleeve",order+f)
            names=["hand","fore"] if coat else ["hand","thumb","index","middle","ring","little"]
            joints=tuple(name+("F" if j==1 else "N") for name in names)
            bones=[i for i,name in enumerate(body.bones) if name.startswith(joints)]
            ids=weights[:,bones].sum(1)>.4
            a=skin(body.points[ids],weights[ids],body.bones,pose,WIDTH[j,0])*SCALE[j]
            return a[:,[2,1,0]]*[-1,1,1]*FORWARD[j]+CENTRE[j]

        for f in (15,23,31,39,47):
            sleeve=points(0,f,True)
            hand=points(1,f)[::4]
            gap=np.linalg.norm(sleeve[:,None,:]-hand[None,:,:],axis=2).min()
            self.assertLess(gap,.005,(f,gap))
        for j,frames in enumerate(((116,131,149),(149,174,199),(47,59,93),(0,31,47))):
            for f in frames:
                p=points(j,f)-(cake(f) if j<2 else tuning(f))
                if j<2:
                    r=np.linalg.norm(p[:,[0,2]],axis=1)
                    inside=p[r<=.044]
                    if j:
                        height=np.interp(r[r<=.044],[0,.035,.043,.045],[-.019,-.019,-.016,-.011])
                        gap=height-inside[:,1]
                    else:
                        height=np.interp(r[r<=.044],[0,.032,.042,.045],[.021,.019,.012,.003])
                        gap=inside[:,1]-height
                elif j==2:
                    t=p[(p[:,0]>.033)&(p[:,0]<.155)]
                    gap=np.hypot(t[:,1],abs(t[:,2])-.029)-.009
                else:
                    t=p[(p[:,0]>-.161)&(p[:,0]<-.028)]
                    gap=np.hypot(t[:,1],t[:,2])-.012
                self.assertLess(abs(gap.min()),.001,(j,f,gap.min()))


def verify(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached",log)
    known,keep=ROUTES[case]
    cue=CUES[:6] if case=="stop" else CUES.copy() if known else []
    if known and keep:cue+=["bite1017","bite1966"]
    if not keep:cue+=FORK
    seen=re.findall(r"^\[MEAL\] (\w+) A2 P(\d+) O(\w*) B1 I0$",log,re.M)
    assert [k for k,p,o in seen]==cue,(tag,seen)
    for k,p,o in seen:
        assert (folder/f"{tag}_{k}.png").stat().st_size>4096,k
        target="fork" if k in FORK else "leaf" if k=="bite1966" else (
            "cake" if k.startswith(("flourish","share","bite")) else "")
        assert o==target and int(p)==int(bool(o)),(k,o,p)
    if case=="stop":assert "[MEAL-STOP] clear1" in log
    for line,count in (("You promised a rice cake.",known),("I always keep rice-cake promises.",known),
                       ("A different tune now",keep),("Got Karasu's Tuning Fork.",1-keep)):
        assert log.count(line)==count,line
    team=8 if case=="whole" else 1
    end=f"[MEAL-END] M413 clear1 objects0 hero1 team{team} G{known}{keep}11 I{1-keep}"
    assert log.count(end)==2,end
    print(tag,len(seen),end,flush=True)


def main(case,label,review):
    import playbot
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag="meal_"+label+"_"+case
    known,keep=ROUTES[case]
    if not review:
        flags="G1026,G1027,G1029,G1162=1"
        if known:flags+=",G1000"
        if keep:flags+=",G1028"
        steps=["wait 3693",TRACE,"warp M413 36 18","until G1227 39100","wait 7326",TRACE,
               "warp M903 27.5 22.5","wait 2351","warp M413 36 18","wait 3453",TRACE,
               "shot "+tag+"_field","wait 539"]
        _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P106",lv="44",
                               hidden=True,laptop=True,quiet=True,fast=True,secs=140,
                               extra=[tag,"clock 11.","encinc 0"])
        assert not late
    verify(tag,case)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            main(case,sys.argv[2],sys.argv[1]=="--verify")
    else:
        unittest.main()
