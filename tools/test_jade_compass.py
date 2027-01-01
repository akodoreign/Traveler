"""Three shrine checks on each road and the independent west tower."""
from copy import deepcopy
import itertools
import json
from pathlib import Path
import re
import sys
import unittest

import jade_compass as compass
from test_second_report import OUT,MAP

SCRIPT="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
STATIONS=[("M251",4,109,24,"cool"),("M251",3,59,24,"colder"),("M250",3,69,25,"frost"),("M242",18,41,30,"ice")]
CASES={"lion":[0,1,2,3],"phoenix":[0,1,2],"eight":[3],"cut":[3],"bare":[0,1,2,3],"prior":[0,1,2,3]}


class Compass(unittest.TestCase):
    def setUp(self):
        data=json.loads(MAP.read_bytes())
        self.live={mid:data[mid] for mid,_,_,_ in compass.SITES}
        self.base={mid:compass.original(room,mid) for mid,room in self.live.items()}
        self.active=deepcopy(self.base)
        compass.stage(self.active)

    def test_order(self):
        second=deepcopy(self.active)
        compass.stage(second)
        self.assertEqual(self.active,second)
        if compass.VISIT in str(self.live):self.assertEqual(self.active,self.live)
        self.assertEqual(str(second).count(compass.VISIT),22)
        for mid,room in second.items():
            self.assertEqual(compass.original(room,mid),self.base[mid])
        for mid,id,flag,key in compass.SITES:
            pages=self.active[mid]["event"][f"#{id}#"]["page"]
            for i in ([1] if mid=="M242" else [1,2]):
                c=pages[i]["cmdblock"]
                self.assertEqual(c[4 if mid=="M242" else 5]["lvar"],flag)
                self.assertEqual(c[2]["code"],compass.VISIT+'"'+key+'");')
                if mid=="M242":
                    self.assertEqual(c[6]["name"],"Akodo Ijako")
                    self.assertEqual(c[-1]["cmd"],"cmd_choices")
                    self.assertEqual(c[-1]["cmdblocks"][0][-1]["key"],"menu_save")

    def test_reentry(self):
        flags=["G441","G470","G471","G472","G473","G474","G585","G597","G598","G1661","G1899"]
        for mid,id,flag,key in compass.SITES:
            pages=self.active[mid]["event"][f"#{id}#"]["page"]
            for values in itertools.product((False,True),repeat=len(flags)):
                v=dict(zip(flags,values))
                def selected():
                    return next(i for i in reversed(range(len(pages))) if all(
                        v[t["lvar"]]==t["rvar"] for t in pages[i]["reqs"] or []))
                n=selected()
                hooked=compass.VISIT in str(pages[n]["cmdblock"])
                self.assertEqual(hooked,n==1 or (n==2 and mid!="M242"))
                if hooked:
                    self.assertFalse(v[flag])
                    v[flag]=True
                    self.assertEqual(selected(),2 if mid=="M242" else 3)
                elif n==4:
                    self.assertTrue(v["G585"] and v["G597"] and not v["G598"] and v["G1899"])

    def test_grip(self):
        import numpy as np
        import jade_compass_assets as a
        parts=a.motion("native_chara/town")
        for size in (a.SHIZUE,a.HARUKI):
            for f in range(61):
                _,pose=a.posture(parts,f,size)
                delta=pose["handN"][3,:3]*size-a.handpoint(f)
                self.assertLess(np.linalg.norm(delta),.0006)
        coil=np.vstack(a.folded().parts["ink"][0])
        self.assertLess(abs(coil[:,1].min()),.0001)
        self.assertLess(coil[:,1].max(),.039)
        self.assertLess(np.abs(coil[:,0]).max(),.079)


def launch(label,case):
    import playbot
    assert re.fullmatch("[a-z0-9]+",label)
    tag=f"ice_{label}_{case}"
    flags=["G442","G444","G446","G456","G464","G468","G1162=1"]
    if case=="phoenix":flags+=["G585","G1661","G600"]
    elif case!="bare":flags+=["G441","G470"]
    if case=="lion":flags+=["G467","G479","G1227=41"]
    if case=="prior":flags+=["G471","G472","G473","G474"]
    trip=["wait 2802",SCRIPT]
    for index in CASES[case]:
        mid,id,x,z,_=STATIONS[index]
        if index!=CASES[case][0]:trip+=["warp M903 27 22","wait 2119"]
        reach=2.44 if mid!="M242" else 2.21
        spot=[f"warp {mid} {x} {z-reach:.2f}","wait 3992",f"face {x} {z}","wait 841",SCRIPT]
        trip+=spot+["hold z 119"]
        if case not in ("bare","prior"):
            trip+=[f"until G{471+index} 54000",f"untilmap {mid} 26500","wait 2443",SCRIPT]
        else:trip+=["wait 2637",SCRIPT]
    _,late=playbot._launch(tag,"M903",27,22,trip,lead="P104" if case=="phoenix" else "P103",
        party="P104" if case=="lion" else "",lv="52",vars_=",".join(flags),choice="0" if case=="eight" else "1",
        hidden=True,laptop=True,fast=True,quiet=True,secs=370,
        extra=[tag,"clock 11","clockspeed 0","encinc 0"])
    assert not late


def check(label,case):
    tag=f"ice_{label}_{case}"
    root=OUT/tag
    log=(root/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable|Script Compile Error",log)
    rows=re.findall(r"^\[COMPASS\] (M\d+) D(-?\d+) G(\d+) J(\d+) I(\d) F(\d) T(\S+)$",log,re.M)
    shots=re.findall(r"^\[COMPASS-SHOT\] (\w+) G(\d+) A(\d) L(\d) P(\d) H(\d) B(\d) C(\d+) I(\d) T(\S+)$",log,re.M)
    cases=CASES[case]
    assert len(rows)==1+2*len(cases),rows
    team=rows[0][-1]
    if case=="eight":assert set(team.split(","))=={f"P{i}" for i in range(100,108)} and len(team.split(","))==8
    else:assert team=={"lion":"P103,P104","phoenix":"P104"}.get(case,"P103")
    assert all(r[-3:]==(str(int(case!="bare")),"1",team) for r in rows)
    passives=case in ("prior","bare")
    expected=[]
    flags=list("1111" if case=="prior" else "0000")
    for n,i in enumerate(cases):
        mid,id,x,z,key=STATIONS[i]
        before,after=rows[n*2+1:n*2+3]
        assert before[:3]==(mid,str(id),"".join(flags)),before
        if not passives:
            flags[i]="1"
            hero="tower" if i==3 else "phoenix" if case=="phoenix" else "lion"
            marks={"tower":[501,1834,2806],"lion":[542,1661,2415],"phoenix":[542,1661,2415],
                   "cool":[1263],"colder":[1276],"frost":[425,1764],"ice":[429,1854],"tonight":[1175]}
            beats=[hero,key]+(["tonight"] if i==3 else [])
            snaps=[f"{mid}_{id}_{k}{t}" for k in beats for t in marks[k]]
            expected+=snaps[:2] if case=="cut" else snaps
            if i==3:assert after[3]=="38"
        assert after[0]==mid and after[2]=="".join(flags),after
    assert [s[0] for s in shots]==expected,shots
    assert log.count("Out come the Jade Chains.")==(0 if passives else sum(i!=3 for i in cases))
    assert log.count("He's impatient now.")==int(3 in cases and not passives)
    assert log.count("Rested. HP and MP restored.")==int(case=="eight")
    if case=="lion":
        readings=re.findall(r"^\[COMPASS-GUIDE\] J(\d+) (\w+) ([.\d]+) ([.\d]+) H(\d)",log,re.M)
        markers=[("41",mid,str(x/2),str(z/2),"1") for mid,_,x,z,_ in STATIONS]
        assert readings==[markers[0],markers[1],markers[1],markers[2],markers[2],
                          markers[3],markers[3],("38","none","0.0","0.0","1")],readings
    assert re.findall(r"^\[COMPASS-OUT\] V0 P0 T(\S+)$",log,re.M)==[team]*(0 if passives else len(cases))
    for shot,g,a,l,p,h,b,c,j,t in shots:
        assert (a,l,p,h,b,j,t)==("2" if "M242" in shot else "1",str(int(case!="phoenix")),
            str(int(case=="phoenix")),"1","1","1",team)
        key=re.sub(r"\d+$","",shot.rsplit("_",1)[1])
        idx={"cool":0,"colder":1,"frost":2,"ice":3,"tonight":3}.get(key,-1)
        if shot.endswith(("frost425","ice429")):idx=1
        assert c=="".join(str(int(i==idx)) for i in range(4)),(shot,c)
        assert (root/(tag+"_"+shot+".png")).stat().st_size>4096
    print(tag,len(shots),rows[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":launch(sys.argv[2],case)
            check(sys.argv[2],case)
    else:
        unittest.main()
