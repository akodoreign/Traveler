"""The same night and challenge, then two decisions made at their actual sites."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE=("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,"
      "G316,G332,G333,G334,G335,G338,G339,G341,G343,G344,G607,G1855,G232=5,G1227=22")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
DOOR=["face 36 14","wait 830",TRACE,"shot @name_at_door","hold z 72"]
MAIN={"eastcell":1,"cell":1,"law":2,"band":3,"champion":4,"open":3,"kiku":2,"rear":4}
PICKS={"cellar":"cell","justice":"law","break":"band","free":"champion",
       "gate":"open","lion":"kiku","chosen":"rear"}
ROAD={"home":"cellar","under":"justice","hidden":"break","live":"free","turn":"gate",
      "lionhome":"lion","backrow":"chosen"}
DECISIONS={"cells":1,"stand":4,"loss":1,"fall":4}
CROSS={"leave":"cell","run":"champion","lodging":"cell","court":"champion"}


def move(x,z,time=9800):
    return ["goto %s %s %s"%(x,z,time),"wait 501"]


def spec(k):
    party,lead="","P101"
    flags=BASE
    initial=1
    start=("M207",34,14)
    choice=""
    dwell=["wait 2890",TRACE]
    if k in MAIN:
        n=MAIN[k]
        if k=="eastcell":
            start=("M207",31,11)
            plan=move(34,11.5)+move(34.5,14.5)
        if k=="open":flags+=",G317"
        if k=="kiku":flags+=",G232=6"
        if k=="rear":party,lead="P101","P104"
        choice=str(n-1)
        plan=(plan if k=="eastcell"else[])+DOOR+["until G345 144000",*dwell]
    elif k in DECISIONS:
        n=DECISIONS[k]
        start=("M903",17,11)
        flags+=",G329,G319="+str(n)
        dest="M208" if n==1 else"M209"
        destination=["warp "+dest+(" 23 14" if n==1 else" 66 14")]
        # The defeat macro returns directly to the title, which has no free field step.
        plan=destination+(["wait 9830",TRACE]if k in ("loss","fall")else["untilmap "+dest+" 155000",*dwell])
    elif k in PICKS or k in ("released","back"):
        source=PICKS.get(k,"out" if k=="back"else"return")
        cell=k in ("cellar","back")
        start=("M208" if cell else"M209",source)
        if k=="back":plan=["warp M208 18 10","wait 2270"]
        elif cell:plan=move(18,10.4)
        elif k=="released":plan=move(66,19.9)
        else:plan=move(66,19.9)
        plan+=["face 18 12.5" if cell else"face 66 22","wait 791",TRACE,
               "shot @name_prisoner","hold z 72","untilmap M201 60200",*dwell]
    elif k in ROAD or k=="walked":
        start=("M201",ROAD.get(k,"roads"))
        plan=(["warp M201 130 17","wait 1690"]if k=="walked"else move(130,17))
        plan+=["face 130 19","wait 851",TRACE,"shot @name_road","hold z 72","until G321 62200",*dwell]
    elif k in CROSS:
        cell=k in ("leave","lodging")
        start=("M208" if cell else"M209",CROSS[k])
        plan=move(11,12.1)+["pos","face 7.5 12.1","hold left 440","pos","face 7.5 10","hold down 480","wait 2400"] if cell else move(121,14,23200)+["face 130 14","hold right 2450"]
        plan+=["untilmap M207 36500",*dwell]
        if k in ("lodging","court"):
            choice="1,1"
            plan+=move(41.7,14.5)+move(34.5,14.5)+DOOR+["wait 3800",TRACE]
    elif k in ("out","return"):
        start=("M207","leave"if k=="out"else"run")
        choice="0"
        plan=move(41.7,14.5)+move(34.5,14.5)+DOOR+["untilmap "+("M208"if k=="out"else"M209")+" 45200",*dwell]
    elif k in ("village","roads"):
        if k=="village":
            start=("M201","free")
            plan=["warp M201 158 28",*move(165,28),"face 170 28","hold right 1320","untilmap M202 41100",*dwell]
        else:
            start=("M202","village")
            plan=["face 1 20","hold left 1650","untilmap M201 42100",*dwell]
    elif k in ("after","sword"):
        start=("M201","home"if k=="after"else"live")
        plan=["warp M201 130 17","wait 1950","face 130 19","wait 589",TRACE,"hold z 72",*dwell]
    elif k in ("before","interrupted","buried","missing","oldcell","oldwin","completed"):
        n=1 if k in ("interrupted","oldcell")else 4
        start=("M208",18,10)if n==1 else("M209",66,20)
        flags+=",G329,G319="+str(n)
        if k!="before":flags+=",G345"
        if k in ("oldcell","oldwin","completed"):flags+=",G320"
        if k=="oldcell":initial=0
        if k=="completed":flags+=",G321,G1242,G232=0,G1227=213"
        if k=="missing":flags+=",G1634=2"
        if k in ("before","missing"):lead="P104";flags+=",G1160=2"
        plan=["face 18 12.5"if n==1 else"face 66 22","wait 650",TRACE,"hold z 72",*dwell]
    elif k in ("mat","east","corridor"):
        flags+=",G342=0"
        choice="1"
        start=("M207",41.5,14.5)if k=="east"else("M207",33,10)
        plan=([] if k=="east"else move(40,10)+move(40,15.85 if k=="mat"else 11.25))
        plan+=["face 40 14","wait 880",TRACE,"shot @name_face","hold z 72",*dwell]
    elif k=="priorroom":
        start=("M207","crane_tea_offer")
        choice="1"
        plan=["face 40 14","wait 1470",TRACE,"shot @name_earlier","hold z 72","wait 3290",TRACE]
        plan+=move(34.5,14.5)+["face 36 14","wait 975",TRACE,"shot @name_meet",*dwell]
    elif k=="oldhold":
        flags+=",G329,G345,G319=2"
        choice="1"
        plan=[*DOOR,*dwell]
    elif k=="tray":
        flags+=",G342=0"
        start=("M207",40,11.5)
        choice="2,1"
        touch=["face 40 14","wait 732",TRACE,"shot @name_mat","hold z 71","wait 3800",TRACE]
        plan=touch+["face 40 14","wait 674",TRACE,"hold z 71",*dwell]
    elif k in ("visitor","room"):
        lead="P104";flags+=",G1160=2"
        if k=="room":flags+=",G329,G319=2,G345,G1634=2"
        choice=""if k=="visitor"else"1"
        plan=[*DOOR,*dwell]
    else:raise ValueError(k)
    return start,lead,party,choice,flags,initial,plan


def engine(k):
    name="dawn_"+k
    start,lead,party,choice,flags,initial,plan=spec(k)
    path=Path("tmp")/("goroso_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    slot=None
    steps=["wait 6460",TRACE,"shot @name_entry",*plan,"wait 1480",TRACE,"shot @name_end",SAVE,"wait 790"]
    if k in ("loss","fall"):
        steps=steps[:-2]
    if len(start)==2:
        dest,source=start
        raw=(OUT/(source if k=="priorroom"else"dawn_"+source)/"state.bin").read_bytes()
        assert len(raw)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin"for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,flags,lead,party="M903",17,11,"G000","P101",""
        steps[:0]=["untilmap "+dest+" 41300","wait 1470"]
        with slot.open("xb")as f:f.write(raw)
    else:
        mid,x,z=start
        args+=["clock 19.0","money 70"]
        if initial:args+=["item I140x1"]
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name)for s in steps],
            vars_=flags,choice=choice,lead=lead,party=party,lv="1" if k in ("loss","fall")else"58",
            hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=225,mini="lose" if k in ("loss","fall") else None)
        assert not late
        p=Path(playbot.TOOL)/path
        if p.is_file():
            b=p.read_bytes()
            assert len(b)>1024
            (OUT/name/"state.bin").write_bytes(b)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("dawn_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[GOROSO\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    if k in ("loss","fall"):
        assert "LOSS actorP101"in s and "Kakita Yasurugi: ...Better." not in s
        assert "victory bonus" not in s and "BOT finished"in s
        assert s.count("[DAWN-RESULT] lose")==1
        assert s.index("LOSS actorP101")<s.index("[DAWN-RESULT] lose")<s.index("BOT MAP M000")
        assert "[DAWN-RESULT] lose G10000 K0 H"+("1"if k=="loss"else"4")+" I1 Z70"in s
        assert " F208 "in rows[0] if k=="loss"else" F209 "in rows[0]
        assert " G10000 K0 "in rows[0] and " I1 "in rows[0]
        assert rows[-1].startswith("M000 ") and all(" K0 "in row for row in rows)
        return
    assert len(rows)>=3 and s.count("BOT finished")==1
    assert all(" E0 M1 U0 "in row for row in rows)
    def end(*expected):
        for word in expected:assert word in rows[-1],(word,rows[-1])
    assert s.count("There are four ways this ends")==int(k in MAIN)
    assert s.count("...Better.")==int(k in MAIN or k in DECISIONS)
    assert s.count("Akodo Seoko will leave the side gate unbarred.")==int(k=="open")
    if k in MAIN or k in DECISIONS or k in ("out","return"):
        n=MAIN.get(k,DECISIONS.get(k,1 if k=="out"else 4))
        end(" G11000 K"+str(1 if n==1 else 2)+" H"+str(n)+" O22 ",
            "M208 " if n==1 else"M209 "," F208 9.00 6.25 "if n==1 else" F209 33.00 11.00 "," V10 "," I1 ")
        if k in MAIN:assert " D8 " in rows[1]
    if k in PICKS or k in ("released","back"):
        n=MAIN[PICKS[k]]if k in PICKS else 1 if k=="back"else 4
        assert " D"+("84" if n==1 else"89")+" " in rows[1]
        end("M201 "," G11100 K3 H"+str(n)+" O22 "," I"+str(int(n==4))+" "," R1 "," F201 65.00 9.50 ")
        assert "LOADSAVE done" in s
    if k in ROAD or k=="walked":
        n=MAIN[PICKS[ROAD[k]]]if k in ROAD else 4
        assert " D88 "in rows[1]
        end("M201 "," G11111 K0 H"+str(n)+" O213 P0 "," I"+str(int(n==4))+" "," R0 ")
    assert s.count("I told you they teach no")==int(k in ROAD or k=="walked")
    if k in CROSS:end("M207 "," G11000 "," F207 18.00 7.00 "," I1 ")
    if k in ("village","roads"):
        end("M202 "if k=="village"else"M201 "," G11100 K3 H4 O22 "," I1 "," F201 65.00 9.50 ")
    if k in ("after","sword"):end(" G11111 K0 "," O213 P0 "," I0 "if k=="after"else" I1 ")
    if k in ("mat","east","corridor"):
        end(" G00000 "," K0 "," I1 "," Z70")
        assert " D9 "in rows[1]
        assert s.count("The guest room: a futon")==1
        assert re.findall(r"^\[RT\] CHOICE (\d+)",s,re.M)==["1"]
        assert "[TRAY] 1 standing0 F0 Z70" in s
    if k=="priorroom":
        assert "LOADSAVE done" in s and " D9 "in rows[1]
        assert s.count("The guest room: a futon")==1
        assert " D8 "in rows[3]
        assert "[TRAY] 0 standing3 F0 Z0" in s
        end(" G00000 "," K0 "," Z0")
    if k=="oldhold":
        assert " D8 "in rows[1] and s.count("The guest room: a futon")==1
        end(" G11000 K0 H2 "," I1 ")
    if k=="tray":
        end(" G00000 "," K0 "," I1 "," Z20")
        assert all(" D9 "in rows[i] for i in (1,3))
        assert "[TRAY] 1 standing0 F0 Z70" in s
        assert "[TRAY] 0 standing3 F0 Z20" in s
        assert re.findall(r"^\[RT\] CHOICE (\d+)",s,re.M)==["2","1"]
    if k=="visitor":end(" G00000 "," K0 "," I1 ")
    if k=="room":end(" G11000 K2 H2 "," I1 ")
    if k=="before":end(" G10000 K0 "," I1 ")
    if k in ("interrupted","buried"):end(" G11000 K0 "," I1 ")
    if k=="missing":end(" G11000 K2 "," I1 ")
    if k in ("oldcell","oldwin"):end(" G11100 K0 "," I0 "if k=="oldcell"else" I1 ")
    if k=="completed":end(" G11111 K0 "," O213 P0 "," I1 ")

class MorishuDawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import morishu_dawn
        cls.d=morishu_dawn
        ms=json.loads((PROJ/"data/map.json").read_bytes())
        cls.rooms={k:ms[k]for k in ("M201","M207","M208","M209")}

    def event(self,m,n):
        return self.rooms[m]["event"][f"#{n}#"]

    def test_identities(self):
        from copy import deepcopy
        r=deepcopy(self.rooms);v={}
        self.d.stage(r,v)
        self.assertEqual(v,{"G1634":self.d.DESC})
        self.assertEqual(r,self.rooms)
        self.d.stage(r,v)
        self.assertEqual(r,self.rooms)
        for mid,n in (("M201",88),("M208",84),("M209",89)):
            copy=deepcopy(r)
            copy[mid]["event"][f"#{n}#"]["pos"][0]+=1
            self.assertRaises(ValueError,self.d.stage,copy,v)
        self.assertRaises(ValueError,self.d.stage,r,{"G1634":{}})

    def test_one_dawn(self):
        p=self.event("M207",8)["page"]
        self.assertEqual(len(p),6)
        c=p[1]["cmdblock"]
        self.assertEqual(c[-2],self.d.setv("G329"))
        self.assertEqual(c[-1]["cmd"],"cmd_choices")
        for i,r in enumerate(c[-1]["cmdblocks"],1):
            self.assertEqual(r[-10],self.d.setv("G319",i))
            self.assertEqual(r[-2]["text"],"Dawn.")
            self.assertEqual([h.get("pid") for h in r[-4:-2]],["HP","MP"])
            self.assertEqual(r[-1]["dest"]["mapid"],"M208" if i==1 else "M209")
        for i,row in enumerate(p[3]["cmdblock"][1]["cmdblocks"]):
            v=row[0]["cmdblocks"]
            self.assertEqual(v[0],[c[-1]["cmdblocks"][i][-1]])
            self.assertEqual(v[1],p[2]["cmdblock"])
        self.assertEqual(p[-1]["cmdblock"],p[2]["cmdblock"])

    def test_victories(self):
        d=self.d
        for idx,(m,(fight,n,who,rival,pos)) in enumerate(d.PLACES.items(),1):
            f=self.event(m,fight)["page"][1]
            c=f["cmdblock"][0]["cmdblocks"][0]
            self.assertEqual(c[-2]["cmd"],"cmd_battle1")
            self.assertEqual(c[-2]["gid"],33-idx)
            self.assertEqual(c[-2]["losefunc"],0)
            self.assertEqual(c[-1]["reqs"],[d.flag("RESULT",1)])
            good,bad=c[-1]["cmdblocks"]
            self.assertEqual(bad[0]["dest"],dict(mapid="M207",evid=2))
            self.assertEqual(len(bad),1)
            self.assertNotIn(d.setv("G345"),c)
            self.assertEqual(good[-3:-1],[d.setv("G345"),d.setv(d.STATE,idx)])
            self.assertIn("...Better.",[x.get("text")for x in good])
            self.assertIn(d.flag("G345",False),self.event(m,rival)["page"][0]["reqs"])
            self.assertEqual(self.event(m,who)["page"][0]["reqs"],[d.flag("G320",False)])
            self.assertEqual(self.event(m,n)["page"][0]["reqs"],d.meets(idx))

    def test_actions(self):
        from itertools import product
        d=self.d
        ops={"==":lambda a,b:a==b,">=":lambda a,b:a>=b,"<=":lambda a,b:a<=b}
        def can(guard):
            return all(ops[c["op"]](keys.get(c["lvar"],False),c["rvar"])for c in guard)
        for branch,score,won,judged,road,late,active in product(range(1,5),range(4),*([[0,1]]*5)):
            keys=dict(G319=branch,G1634=score,G345=won,G329=True,G320=judged,
                      G321=road,G1321=active,G1207=late)
            done=road or late
            for idx,(m,(fight,n,who,rival,pos)) in enumerate(d.PLACES.items(),1):
                right=idx==(1 if branch==1 else 2)
                stage=right and not judged and not done
                self.assertEqual(can(self.event(m,fight)["page"][1]["reqs"]),bool(stage and active and not won))
                self.assertEqual(can(self.event(m,n)["page"][0]["reqs"]),bool(stage and won and score==idx))
            self.assertEqual(can(self.event("M201",88)["page"][0]["reqs"]),bool(judged and not done and score==3))

    def test_sword(self):
        d=self.d
        for m,(_,n,*rest) in d.PLACES.items():
            action=self.event(m,n)["page"][0]["cmdblock"][0]
            self.assertEqual(action["reqs"],[d.flag("G1321")])
            path=action["cmdblocks"][0]
            fate=path[1]
            grant,fail=fate["cmdblocks"]
            self.assertEqual(fate["reqs"],[d.flag("G319",4)])
            self.assertEqual(fail[0]["reqs"],[d.flag("G319",3)])
            self.assertNotIn("cmd_itemop",str(grant))
            for scripted in fail[0]["cmdblocks"]:
                take,=[c for c in scripted if c["cmd"]=="cmd_itemop"]
                self.assertEqual((take["itemid"],take["num"],take["op"]),("I140",1,1))
            self.assertLess(path.index(fate),path.index(d.setv("G320")))
            self.assertEqual(path[-1]["dest"],dict(mapid="M201",pos=[63.,None,9.5,0.]))
            self.assertIn(d.setv(d.STATE,3),path)

    def test_end(self):
        d=self.d
        q=self.event("M201",88)["page"][0]["cmdblock"][0]
        self.assertEqual(q["reqs"],[d.flag("G1321")])
        v=q["cmdblocks"][0]
        self.assertEqual(v[-1],d.setv("G1634",0))
        self.assertEqual(v[-2],d.setv("G1242"))
        self.assertEqual(v[-4]["rvar"],213)
        self.assertEqual(v[-4]["lvar"],"G1227")
        self.assertLess(v.index(d.setv("G232",0)),v.index(d.setv("G321")))
        self.assertNotIn('G1637',str(q))
        for n in (86,87):
            self.assertIn('G1637',str(self.event("M201",n)))
        self.assertIn("G2532",str(self.event("M201",85)))

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
