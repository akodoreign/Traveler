"""First meeting with Ijako, her Mask Rite and the real jade. Native and reversible checks."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest

import mask_rite as mask
import ox_watch

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
OUT=ROOT/"_art/preview/bot"
GREET="kneel782 kneel1940 home558 stranger787 morning663 cousin852 rise447 rise1776 rise2997 together1184".split()
RITE="lower409 lower1164 lower2192 master1211 bound1289 quiet860".split()
BATH="boards784 boards1718 boards2339 boards3400 boards4302 recovered642 clean968".split()



class ClueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        installed=json.loads(MAP.read_bytes())
        cls.live={i:installed[i] for i in mask.VISITS}
        cls.raw={i:mask.original(ox_watch.original(e,i),i) for i,e in cls.live.items()}
        cls.play=deepcopy(cls.raw)
        mask.stage(cls.play)
        ox_watch.stage(cls.play)

    def test_repeated_build(self):
        live=deepcopy(self.play)
        mask.stage(live)
        ox_watch.stage(live)
        self.assertEqual(live,self.play)
        if mask.BATH in str(self.live["M242"]):
            self.assertEqual(live,self.live)
        for mid,e in live.items():
            self.assertEqual(mask.original(ox_watch.original(e,mid),mid),self.raw[mid])

    def test_greeting(self):
        s=mask.page(self.play["M243"],5)[0]["cmdblocks"][0]
        self.assertEqual((s[0]["lvar"],s[0]["rvar"]),("G464",True))
        self.assertEqual(s[13]["code"],mask.ALTAR+'"together");')
        self.assertEqual(s[14]["code"],mask.ALTAR+'"end");')
        self.assertEqual([s[i]["lvar"] for i in (15,16)],["G456","G232"])
        self.assertEqual(s[16]["rvar"],8)
        self.assertEqual(s[20]["rvar"],40)
        self.assertEqual(self.live["M243"]["event"]["#3#"],self.play["M243"]["event"]["#3#"])

    def test_counters(self):
        for mid,i,v in (("M242",13,"G449"),("M242",16,"G448"),("M243",6,"G447")):
            before=mask.page(self.raw[mid],i)
            after=mask.page(self.play[mid],i)
            if i==13:
                self.assertEqual(before[1:3],after[3:5])
                self.assertEqual(after[2]["code"],mask.BATH+'"recovered");')
            if i==6:
                self.assertEqual(before[1]["cmdblocks"][1],after[1]["cmdblocks"][1])
                before,after=[b[1]["cmdblocks"][0] for b in (before,after)]
            if i==16:
                before,after=[b[-1]["cmdblocks"][0][0]["cmdblocks"][0] for b in (before,after)]
                self.assertEqual(after[-2],before[-2])
            self.assertEqual(before[-1],after[-1])
            flag,count=after[-1]["cmdblocks"][0][:2]
            self.assertEqual((flag["lvar"],flag["rvar"]),(v,True))
            self.assertEqual((count["lvar"],count["op"],count["rvar"]),("G453","+=",1))

    def test_contact(self):
        import numpy as np
        from human_fit import skin,mesh,frame
        from mask_rite_assets import SHIZUE,jade
        body=mesh("native_human/trav_shizue")[0]
        names=("handN","littleN","indexN","middleN","thumbN","ringN")
        ids=[i for i,n in enumerate(body.bones) if n.startswith(names)]
        w=body.weights()
        use=w[:,ids].sum(1)>.32
        pts=body.points[use]
        wt=w[use]
        for f in range(127):
            p=frame("native_environment/chapel_rite",127+f)
            hw=skin(pts,wt,body.bones,p,1.045)*SHIZUE/[1.045,1,1.045]
            # The slats begin .356 m forward and .095 above the stone floor.
            under=hw[hw[:,0]>=.3559]
            if len(under):self.assertLess(under[:,1].max(),.095)
            self.assertGreater(hw[:,1].min(),0.)
            distance=np.linalg.norm((hw-jade(f))/[.03,.016,.016],axis=1).min()
            self.assertGreater(distance,.973,f)
            if f>=44:self.assertLess(distance,1.022,f)


def launch(label,case):
    import playbot
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag="clue_"+label+"_"+case
    flags="G442,G443,G444,G446,G1162=1"
    steps=["wait 2980",TRACE]
    if case in ("stock","before","meet","full","cut"):
        room="warp M243 16 16"
        contact=["face 16 19","wait 670",TRACE,"hold z 112"]
        if case in ("stock","before"):
            flags="G1162=1"
        elif case=="meet":
            # Enter from the real courtyard portal. The reciprocal location
            # in the hall is the exit, so spawning there walks back out.
            steps+=["warp M242 35 26","until G456 54000","wait 4125",TRACE,
                    "warp M903 27 22","wait 1642"]
        else:flags+=",G464,G456,G232=8"
        steps+=[room,"wait 3103",*contact,"wait 3072"]
        if case not in ("stock","before"):
            steps+=[*contact,"until G447 36400","wait 2363",TRACE]
    else:
        assert case in ("stone","stop")
        room="warp M242 35 12"
        contact=["face 35 14","wait 689",TRACE,"hold z 113"]
        steps+=[room,"wait 3103",*contact,"until G449 34800","wait 2242",TRACE]
    if case not in ("stock","before"):
        steps+=["warp M903 27 22","wait 1788",room,"wait 3249",*contact,"wait 3114",TRACE]
    if case in ("stock","before","meet","cut"):
        steps+=["goto 20 15 4900","face 20 17","wait 786",TRACE,"hold z 112","wait 2508",TRACE]
    _,late=playbot._launch(tag,"M903",27,22,steps,lead="P103",lv="37",
        party="P104" if case=="meet" else "",vars_=flags,choice="1,0",hidden=True,
        laptop=True,fast=True,quiet=True,secs=164,extra=[tag,"clock 13","clockspeed 0","encinc 0"])
    assert not late


def check(label,case):
    tag="clue_"+label+"_"+case
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    if case in ("stock","before","meet","cut"):
        before,after=log.split("goto,20,15,4900\n")
        assert "[CLUE] M243 D7" in after and after.count("MSG Kitsu Togawa:")==1
        if case=="stock":assert before.count("MSG Kitsu Togawa:")==1
        else:assert not before.count("MSG Kitsu Togawa:")
        log=before
        if case in ("stock","before"):
            assert "[CLUE] M243 D6" in log and log.count("Cold, as if someone has just left.")==1
            assert "[CLUE-SHOT]" not in log
            return
    bath=case in ("stone","stop")
    expected=BATH[:3] if case=="stop" else BATH if bath else RITE[:2] if case=="cut" else RITE
    if case=="meet":expected=GREET+expected
    rows=re.findall(r"^\[CLUE-SHOT\] (\w+) D(\d+) A(\d) P(\d) L(\d) I(\d) N(\d) M([\d.-]+) J(\d)$",log,re.M)
    assert [row[0] for row in rows]==expected,rows
    for key,d,a,p,l,i,n,lift,j in rows:
        assert (d,a,p)==(("13","1","3") if bath else ("5","2","0") if key in GREET else
                         ("6","3" if key.startswith(("master","bound")) else "2","0")),(key,d,a,p)
        assert (l,i,n,j)==("1","1" if key.startswith(("recovered","clean")) else "0","0",str(int(key in RITE)))
        if key=="lower409":assert float(lift)>5.95
        if key=="lower2192":assert abs(float(lift))<.01
        assert (folder/(tag+"_"+key+".png")).stat().st_size>4096
    crew=re.search(r"\[CLUE-START\] (\S+)",log)[1]
    if case=="full":assert len(set(crew.split(",")))==8
    active="M242" if bath else "M243"
    states=re.findall(r"^\[CLUE\] "+active+r" D(-?\d+) G(\d+) R(\d+) I(\d+) N(\d+) C(\d) T(\S+)$",log,re.M)
    assert states and all(row[5:]==("1",crew) for row in states),states
    assert log.count("[CLUE-RELEASE] V0 L0 M0 T"+crew)==(2 if case=="meet" else 1)
    if case in ("cut","stop"):assert "[CLUE-CUT] C1 H1" in log
    assert log.count("[RT] MSG : (A clue:")==1
    if bath:
        assert states[0][0]=="13" and states[0][1:5]==("0000","0","0","0"),states
        assert all(row[1:5]==("0001","0","1","1") for row in states[1:]) and len(states)==4,states
        assert log.count("Got Hojiki's Jade Stone.")==1
        assert log.count("Cold water, and nothing on the floor.")==1
    else:
        assert len(states)==(6 if case=="meet" else 5),states
        assert all(row[0:5]==("6","1100","8","0","0") for row in states[-5:-3]),states
        assert all(row[1:5]==("1110","8","0","1") for row in states[-3:]),states
        assert log.count("Ijako? You're home.")==int(case=="meet")
        assert log.count("CHOICE 1: Leave it.")==log.count("CHOICE 0: Ijako: Mask Rite.")==1
        assert log.count("Hoju's ghost is quiet now.")==1
    print(tag,len(rows),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":
                launch(sys.argv[2],case)
            check(sys.argv[2],case)
    else:
        unittest.main()
