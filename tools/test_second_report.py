"""Second-clue riders, both sides of the gate and the original clue counter."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import second_report as gate

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
INDOOR="evalf "+str(Path(__file__).resolve().with_name("test_hear_scouts.sk"))
SHOTS="ride530 ride1302 ride2288 ride3091 ride3982 ride4511 report613 report1632 report2477".split()
# room, Check, bot location, target, clue, previous clues
SITES={"bath":("M242",13,35,12,35,14,449,(451,)),
       "well":("M242",16,60,15,60,17,448,(451,)),
       "altar":("M243",6,16,16,16,19,447,(451,)),
       "wound":("M245",5,17,15.7,17,18,451,(450,)),
       "duel":("M245",7,30,12.9,30,15,450,(451,)),
       "dinner":("M245",7,30,12.9,30,15,450,(451,)),
       # The sleeve normally follows at least three clues. Check a legacy
       # count of one without pretending the normal fourth clue fires G454.
       "legacy":("M246",3,9.24,17.84,12,18,452,(447,448,449))}
for name in ("cut","first","past"):SITES[name]=SITES["dinner"]
SITES["eight"]=SITES["bath"]
for name in ("hallcut","hallmute"):SITES[name]=SITES["wound"]


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=json.loads(MAP.read_bytes())
        cls.live={k:data[k] for k in gate.SITES}
        cls.raw={k:gate.original(room,k) for k,room in cls.live.items()}

    def test_orders(self):
        rooms=deepcopy(self.raw)
        gate.stage(rooms)
        first=deepcopy(rooms)
        gate.stage(rooms)
        self.assertEqual(rooms,first)
        if gate.OUTSIDE in str(self.live["M242"]):self.assertEqual(rooms,self.live)
        calls=0
        for mid,room in rooms.items():
            self.assertEqual(gate.original(room,mid),self.raw[mid])
            for n,group in enumerate(gate.reports(room,mid)):
                self.assertEqual(group[0]["lvar"],"G454")
                dinner=mid=="M245" and n==2
                self.assertEqual(group[1].get("code")==gate.OUTSIDE+'"dinner");',dinner)
                if mid!="M242":
                    self.assertEqual([c["code"] for c in group[-8:-5]],
                        [gate.INSIDE+f'"{k}");' for k in ("wake","steps","end")])
                self.assertEqual([c["code"] for c in group[-5::2]],
                    [gate.OUTSIDE+f'"{k}");' for k in ("ride","report","end")])
                self.assertEqual(group[-2]["name"],"Akodo Ukita")
                calls+=1
        self.assertEqual(calls,7)

    def test_shared_source(self):
        rooms=deepcopy(self.raw)
        source=next(gate.reports(rooms["M242"],"M242"))
        for mid,room in rooms.items():
            for c in gate.conditions(room,mid):c["cmdblocks"]=[source]
        gate.stage(rooms)
        groups=[g for mid,room in rooms.items() for g in gate.reports(room,mid)]
        self.assertEqual(len(source),3)
        self.assertEqual(len(set(map(id,groups))),7)
        self.assertEqual(list(map(len,groups)),[6,6,9,9,9,10,9])

    def test_guard(self):
        visits=0
        for mid,room in self.raw.items():
            for c in gate.conditions(room,mid):
                for n in range(7):
                    for prior in (False,True):
                        flags={"G453":n+1,"G454":prior}
                        live=all(flags[v["lvar"]]==v["rvar"] for v in c["reqs"])
                        self.assertEqual(live,n==1 and not prior)
                        visits+=int(live)
        self.assertEqual(visits,7)


    def test_hooves(self):
        """Use the horses' own inverse binds, not the travelers' skeleton."""
        import numpy as np
        from human_fit import Mesh,frame,motion,read
        path=MAP.parents[1]/"plugin/rokugan/RokuganRidingIn.sk"
        support=[float(k) for k in re.search(r"local support=\[([^\]]+)\]",path.read_text()).group(1).split(",")]
        bones={b["name"]:b["bind"] for b in motion("native_steed/horse")}
        for key in ("bay","dun"):
            a=Mesh(read(f"resource/native_steed/horse_{key}.mdl"))
            select=a.points[:,1]<30.
            points=np.column_stack((a.points[select],np.ones(select.sum())))
            weights=a.weights()[select]
            for n in range(18):
                pose=frame("native_steed/horse",90+n)
                mat=np.stack([np.linalg.inv(bones[k])@pose[k] for k in a.bones])
                low=np.einsum("nb,nj,bj->n",weights,points,mat[:,:,1],optimize=True).min()*.0155
                self.assertGreaterEqual(low+support[n],-.0001)
                if support[n]:self.assertLess(low+support[n],.004)


def launch(label,case,indoor=False):
    import playbot
    room,eid,x,z,a,b,clue,old=SITES[case]
    tag="scouts_"+label+"_"+case
    assert re.fullmatch(r"[a-z0-9]+",label)
    flags=["G442","G443","G444","G446","G1162=1"]
    if case!="first":
        flags.append("G453=1")
        flags.extend("G"+str(num) for num in old)
    if case=="past":flags.append("G454")
    if case=="well":flags.append("G458")
    if case not in ("wound","hallcut","hallmute","dinner","cut","first","past","duel"):
        flags.extend(["G456","G464","G232=8"])
    popup="1" if eid==7 and case!="duel" else "0"
    party="P104" if case in ("altar","wound","legacy","hallcut","hallmute") else ""
    witness=[INDOOR] if indoor and room!="M242" else []
    warp=f"warp {room} {x} {z}"
    check=[f"face {a} {b}","wait 692",TRACE,"hold z 119"]
    route=["wait 3381",TRACE,*witness,warp,"wait 3755",*check,
           f"until G{clue} 98000","wait 5639" if case in ("first","past") else "wait 2174"]
    if case not in ("first","past"):
        route+=["until G454 9000","untilmap "+room+" 52000","wait 1793"]
    route+=[TRACE,*witness,"warp M903 27 22","wait 1947",warp,"wait 3334",*check,"wait 3106",TRACE]
    _,late=playbot._launch(tag,"M903",27,22,route,lead="P103",lv="70" if case=="duel" else "37",
        party=party,vars_=",".join(flags),choice=popup,hidden=True,laptop=True,fast=True,
        quiet=True,secs=225,extra=[tag,"clock "+("2" if case=="well" else "13"),"clockspeed 0","encinc 0"])
    assert not late


def check(label,case):
    tag="scouts_"+label+"_"+case
    room,eid,x,z,a,b,clue,old=SITES[case]
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|Exception in thread|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    team=re.search(r"^\[SCOUTS-START\] T(\S+)",log,re.M)[1]
    if case=="eight":assert len(set(team.split(",")))==8
    states=re.findall(r"^\[SCOUTS\] "+room+r" D(-?\d+) G(\d+) N(\d+) I(\d+) B(\d) C(\d) F(\d) U(\d) T(\S+)$",log,re.M)
    assert len(states)==4 and all(s[4:6]==("0","1") and s[-1]==team for s in states),states
    prev=() if case=="first" else old
    bits=lambda values:"".join(str(int(i in values)) for i in range(447,453))
    assert states[0][:4]==(str(eid),bits(prev),str(int(case!="first")),"0"),states
    assert states[0][6]==str(int(case=="past"))
    expect=(bits((*prev,clue)),str(1 if case=="first" else 2),str(int(eid==13)),"0","1",
            str(int(case!="first")),str(int(case=="duel")),team)
    assert all(s[1:]==expect for s in states[1:]),states
    arrived=case not in ("first","past")
    assert log.count("Scouts ride in through the gate.")==int(arrived)
    assert log.count("Crane banners. Three ri.")==int(arrived)
    assert log.count("[SCOUTS-RELEASE] V0 T"+team)==int(arrived)
    if eid==7 and case!="duel":
        assert "[SCOUTS-DINNER] B1" in log
        assert log.count("Dinner. Ozaki's room stands empty")==1
    if case=="cut":assert "[SCOUTS-CUT] C1 H1 B0" in log
    shots=re.findall(r"^\[SCOUTS-SHOT\] (\w+) (\w+) D(\d+) C(\d+) P(\d+) L(\d) B(\d) G(\d) N(\d) A([^ ]+) Z(\S+)",log,re.M)
    assert [s[0] for s in shots]==(SHOTS[:3] if case=="cut" else SHOTS if arrived else []),shots
    assert re.findall(r"^\[SCOUTS-SPEAR\] (\w+) V1$",log,re.M)==[s[0] for s in shots]
    for s in shots:
        assert s[1:9]==(room,str(eid),"6","8","1","0","1","2"),s
        assert (folder/(tag+"_"+s[0]+".png")).stat().st_size>4096
    for i in (9,10):
        path=[tuple(map(float,s[i].split(","))) for s in shots]
        if arrived and case!="cut":
            assert path[0][1]<4.136<path[-1][1]
            assert min(q[1]-p[1] for p,q in zip(path,path[1:]))>=0
            assert path[-1]==path[-2]
    print(tag,len(shots),states[-1],flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        indoor="--indoor" in sys.argv[3:]
        for case in sys.argv[3:]:
            if case=="--indoor":continue
            if sys.argv[1]=="--engine":
                launch(sys.argv[2],case,indoor)
            check(sys.argv[2],case)
    else:
        unittest.main()
