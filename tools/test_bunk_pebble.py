"""M245 barracks. Separate readings before custody and after the binding."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import bunk_pebble as bunk
import hojiki_watch
import guest_wing
from test_second_report import OUT,MAP

SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())


class Barracks(unittest.TestCase):
    def test_reversible(self):
        maps=json.loads(MAP.read_bytes())
        live={mid:maps[mid] for mid in ("M245","M246")}
        old={mid:bunk.original(hojiki_watch.original(room,mid),mid) for mid,room in live.items()}
        now=deepcopy(old)
        bunk.stage(now)
        self.assertEqual(now["M246"],old["M246"])
        self.assertEqual(bunk.original(now["M245"],"M245"),old["M245"])
        count=str(now)
        self.assertEqual((count.count(bunk.VISIT),count.count(bunk.CUSTODY)),(28,9))
        hojiki_watch.stage(now)
        again=deepcopy(now)
        guest_wing.stage(again)
        bunk.stage(again)
        hojiki_watch.stage(again)
        self.assertEqual(now,again)
        if bunk.VISIT in str(live):self.assertEqual(now,live)
        pages=now["M245"]["event"]["#4#"]["page"]
        self.assertEqual(pages[3]["cmdblock"][-1]["lvar"],"G1668")
        self.assertIn("Both eyes.",pages[4]["cmdblock"][0]["text"])
        arm,other=next(c["cmdblocks"] for c in pages[3]["cmdblock"] if c["cmd"]=="cmd_if")
        self.assertEqual([c["num"] for c in arm if c.get("itemid")=="I150"],[1])
        self.assertNotIn("I150",str(other))
        self.assertEqual(arm[0]["code"],bunk.VISIT+'"swap");')
        self.assertEqual(other[0]["code"],bunk.VISIT+'"keep");')

    def test_bedding(self):
        import numpy as np
        import bunk_pebble_assets as a
        parts=a.motion("native_chara/town")
        coat=a.mesh("native_tailoring/L_ward")[0]
        for f in (76,90,133,154,188):
            _,w=a.hojiki(parts,f)
            body=a.skin(coat.points,coat.weights(),coat.bones,w)*a.H
            pos=[4.614,1.538,9.331]+body[:,[2,1,0]]*[1.,1.,-1.]
            fold=pos[(pos[:,2]<9.41)&(pos[:,2]>8.55)]
            self.assertTrue(all(y<a.blanket(x,z)-.013*(z>9.326) for x,y,z in fold))
        for x,y,z in (a.PLAIN,a.GO):
            self.assertAlmostEqual(a.blanket(x,z),1.781,places=4)
        parts=a.motion("native_environment/chapel_rite")
        for f in (0,19,23,35,50,55,76,100,107,128,138,155,167,188,216):
            _,w=a.shizue(parts,f)
            lift=.0196+.00598*(a.smooth(f,55,76)-a.smooth(f,112,135))-.0022*a.smooth(f,135,155)
            hold=w["handN"][3,:3]*a.S+[.078375,-lift,-.003135]
            self.assertLess(np.linalg.norm(a.HOME+hold*[-1.,1.,-1.]-a.target(f)),.0006)


BEFORE="bunk591 bunk2039 dream1090 give1582 no531 hands769 wound1089 wound1890 back906".split()
AFTER="morning715 morning2258 open496 open2382 fear713 gone961 hear1179 since738 cut1341 green612 green2144".split()
GIVE="swap1000 swap2231 swap3453 swap4629 swap5472 yours974 cold714 jade1127".split()
LAST="knife831 spear991 go1213 go1968 go2641 go3328 bowl1139 play796 always862".split()


def launch(label,case):
    import playbot
    assert case in ("real","plain","cut","eight","before")
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"bunk_{label}_{case}"
    flags=["G442","G443","G444","G446","G454","G455","G456","G457","G464","G462",
           "G463","G453=5","G1162=1","G232=9"]
    intro=case=="before"
    if not intro:
        flags.extend(["G467","G468","G481","G484","G485","G486"])
        if case in ("real","cut"):flags.extend(["G449","G469"])
    spot=["warp M245 11 14.85","wait 3655"]
    if case=="eight":spot=["warp M245 11 12.5","wait 3655","goto 11 14.85 4218"]
    spot.extend(["face 11 17","wait 774",SCRIPT])
    goal="G467" if intro else "G1668"
    trip=["wait 3085",SCRIPT,*spot,"hold z 103",f"until {goal} 161000","untilmap M245 41800",
          "wait 2600",SCRIPT,"warp M903 27 22","wait 2354",*spot,"hold z 103","wait 4035",SCRIPT]
    _,late=playbot._launch(tag,"M903",27,22,trip,lead="P103",lv="70",vars_=",".join(flags),choice="1",
        hidden=True,laptop=True,fast=True,quiet=True,secs=246,extra=[tag,"clock 9","clockspeed 0","encinc 0"])
    assert not late


def read(tag,shots):
    root=OUT/tag
    log=(root/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"Exception in thread|ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    states=re.findall(r"^\[BUNK\] (M\d+) D(-?\d+) G(\d+) I(\d+) F(\d) T(\S+)$",log,re.M)
    team=states[0][-1]
    assert states[1][:2]==("M245","4") and all(s[-2:]==("1",team) for s in states),states
    assert re.findall(r"^\[BUNK-OUT\] V0 P0 T(\S+)$",log,re.M)==[team]
    actual=re.findall(r"^\[BUNK-SHOT\] (\w+) A(\d) R(\d) J(\d) B(\d) Q(\d) M(\d) H(\d) E(-?\d+) I(\d+) T(\S+)$",log,re.M)
    assert [s[0] for s in actual]==shots,actual
    for s in actual:
        k=s[0]
        assert s[-1]==team and s[7]=="1",(k,s)
        assert (root/(tag+"_"+k+".png")).stat().st_size>4096
    assert log.count("[BUNK-CUT] C1 H1")==int(tag.endswith(("_before","_cut")))
    return log,states,actual,team


def verify_intro(tag):
    shots=BEFORE[:7] if tag.endswith("_before") else BEFORE
    log,states,actual,team=read(tag,shots)
    assert states[1][2]=="000" and states[2][2][0]=="1"
    assert all(s[1:7]==("3","1","0","0","0","0") for s in actual),actual
    assert log.count("sits on his bunk")==1
    print(tag,len(shots),team,"p1",flush=True)


def check(label,case):
    tag=f"bunk_{label}_{case}"
    if case=="before":return verify_intro(tag)
    n={"real":2,"cut":1}.get(case,0)
    shots=AFTER+(GIVE if n else ["keep914","keep1831"])+LAST
    if case=="cut":shots=shots[:14]
    log,states,actual,team=read(tag,shots)
    if case=="eight":
        assert set(team.split(","))=={f"P{i}" for i in range(100,108)} and len(team.split(","))==8
    else:assert team=="P103"
    assert len(states)==5 and states[3][:2]==("M245","4"),states
    for i,s in enumerate(states):
        assert s[2:4]==("1"+str(int(n!=0))+str(int(i>=2)),str(n-int(n>0 and i>=2))),states
    for k,a,r,j,b,q,m,h,e,i,t in actual:
        assert (a,r,q,m)==("2","1","1","1"),k
        assert int(j)==int(n>0 and shots.index(k)>=shots.index("swap3453")),k
        assert int(b)==int(k in LAST[2:]),k
        assert int(i)==n-int(n>0 and (k in LAST or k=="jade1127")),k
        if k in AFTER[:3]:assert e=="2",(k,e)
        if k=="open2382":assert e not in ("2","-1"),(k,e)
    assert log.count("On the wall at dawn")==1
    assert log.count("He opens his hand.")==1
    assert log.count("goes back to Hojiki")==int(n>0)
    assert log.count("Keep the pebble.")==int(n==0)
    print(tag,len(actual),team,states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--verify"],["--engine"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            check(sys.argv[2],case)
    else:unittest.main()
