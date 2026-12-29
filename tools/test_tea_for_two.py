"""Meet Sanae upstairs with isolated saves for both generations of the audience."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


BASE=("G060=12,G300,G301,G302,G303,G305,G332,G333,G334,G335,G321,G346,G347,G352,G358,"
      "G361,G362,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,G396,G399,G400,G401,"
      "G402,G414,G415,G1399=5,G1227=219,G607")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ASK=["face 83 33","wait 1000",TRACE,"shot @name_guard","hold z 75"]
ROOM=["untilmap M507 39000","wait 3510",TRACE,"shot @name_desk"]
VISIT=["goto 74.35 45.34 8500","wait 790","face 76 45","wait 980",TRACE,
       "shot @name_lady","hold z 72"]
READ={"saved":"entry","pass":"invited","named":"pair","heard":"back","incense":"track"}
RETURN={"legacy":"old","resume":"saved"}
PROOFS={"old","saved","heard"}
INVITED={"entry","invited","pair","return","landfall"}
EARLY={"old","plain"}


def route(k):
    start=("M228",83,31)
    who,crew,flags,choice="P101","",BASE,""
    if k not in ("closed","early"):
        flags+=",G403"
    if k in ("pair","heard"):
        who,crew="P104","P101"
    if k in ("closed","guest","reserve","clerk","polite"):
        who="P104"
        if k!="guest":flags+=",G1160=2"
    if k in EARLY:
        choice="0,0" if k=="old"else"0,1"
        plan=ASK+ROOM
    elif k in INVITED:
        choice="0"
        plan=[]
        if k=="landfall":
            choice="0,0"
            start=("M494",100,74)
            plan=["hold up 1470","wait 1410","untilmap M228 30000","wait 5510",TRACE,
                  "shot @name_port","warp M228 83 31","wait 2300"]
        if k=="return":flags+=",G1633=1,G1227=186,G1228=41"
        plan=plan+ASK+ROOM
    elif k in READ:
        start=("M507",READ[k])
        choice="0" if k in PROOFS else "1"
        plan=VISIT+["until G417 42400","wait 4980",TRACE]
    elif k in RETURN:
        start=("M507",RETURN[k])
        plan=["wait 3100",TRACE]
    elif k in ("decline","closed","early","guest","reserve","up","polite"):
        if k in ("up","polite"):
            flags+=",G417"
        if k=="decline":choice="1"
        plan=ASK+["wait 4220",TRACE]
    elif k in ("clerk","track","poem"):
        start=("M507",74,45)
        flags+=",G1633=1,G1227=186,G1228=41"
        if k=="poem":
            flags+=",G1244=209,G1451,G1406,G1407"
        if k=="track":
            flags+=",G1244=210,G1451,G1409,G1410"
        plan=VISIT+["wait 3430",TRACE] if k=="clerk"else["wait 1390",TRACE]
    elif k in ("repeat","archive","outside","closedstair","scanned","expired"):
        start=("M507",{"repeat":"pass","archive":"saved","outside":"entry",
                       "closedstair":"invited","scanned":"legacy","expired":"resume"}[k])
        if k in ("repeat","scanned","expired"):
            plan=VISIT+["wait 2820",TRACE]
        elif k in ("archive","closedstair"):
            plan=["goto 88 41 10350","wait 850","goto 91 46 7800","wait 470",
                  "hold up 2110","wait 5410",TRACE]
        else:
            plan=["goto 70 34.5 7410","goto 13 34.5 18700","goto 13 20 9530","wait 1090","face 13 10","hold down 2110",
                  "untilmap M506 39000","wait 1880",TRACE]
    elif k=="back":
        start=("M506","outside")
        plan=["face 91 58","hold up 2350","untilmap M507 39000","wait 1710",
              "goto 13 34.5 8850","goto 70 34.5 18700","goto 74 40 7620","wait 755",TRACE]
    elif k=="neighbor":
        flags+=",G417"
        plan=ASK+["wait 3320","goto 86 30 6510","wait 513","face 86 33","wait 940",TRACE,
                  "shot @name_east","hold z 75","wait 4010",TRACE]
    elif k in ("east","west"):
        flags+=",G417"
        start=("M228",84.5 if k=="east"else 81.23,30)
        plan=["hold up 1560","untilmap M505 36720","wait 1810",TRACE]
    else:raise ValueError(k)
    return start,plan,choice,flags,who,crew


def engine(k):
    name="table_"+k
    start,body,choice,v,lead,crew=route(k)
    slot=None
    path=Path("tmp")/("red_"+uuid.uuid4().hex+".bin")
    pause=path.with_suffix(".pause")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    if k in PROOFS:args.append("teapause "+pause.as_posix())
    steps=["wait 6870",TRACE,"shot @name_entry",*body,"wait 1720",TRACE,"shot @name_end",SAVE,"wait 810"]
    if len(start)==2:
        dest,seed=start
        b=(OUT/("table_"+seed)/("pause.bin" if k in RETURN else "state.bin")).read_bytes()
        assert len(b)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,v,lead,crew="M903",17,11,"G000","P101",""
        steps[:0]=["untilmap "+dest+" 40000","wait 1810"]
        with slot.open("xb") as f:f.write(b)
    else:
        mid,x,z=start
        args+=["clock 13.1","money 40"]

    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps],
             vars_=v,choice=choice,lead=lead,lv="33",party=crew,
             hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=135)
        assert not late
        for file,target in [(path,"state.bin"),(pause,"pause.bin")][:2 if k in PROOFS else 1]:
            p=Path(playbot.TOOL)/file
            data=p.read_bytes()
            assert len(data)>1024
            (OUT/name/target).write_bytes(data)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==b
            slot.unlink()
    verify(k)




def verify(k):
    s=(OUT/("table_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[INVITE\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=3 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 M1 U0 Z40" in row for row in rows)
    def end(*items):
        for word in items:assert word in rows[-1],(word,rows[-1])
    title=k in EARLY or k in INVITED-{"return"} or k=="decline"
    met=k in EARLY or k in READ
    assert s.count("The Play No One Performs. (Recommended level 41)")==int(title)
    assert s.count("She asked for tea for two")==int(title)
    assert s.count("Doji Nashiko. Four centuries ago.")==int(met)
    assert s.count("She wants me to help bury it.")==int(met)
    assert s.count("Objective: the archives - the keep's third floor.")==int(met or k in RETURN)
    assert s.count("(Rested. HP and MP restored.)")==int(k in PROOFS)
    if k in EARLY or k in INVITED:
        assert " D3 "in rows[-3]
    if k in INVITED:
        end("M507 "," G1000 K1 S0 O186 R41 ")
        if k!="pair":end(" F507 38.00 22.50 ")
        assert s.count("Lady Sanae is still waiting for you.")==int(k=="return")
    if met or k in RETURN:
        end("M507 "," G1100 K0 S0 O234 R41 ")
        assert re.search(r"^M507 37\.0\d\d [\d.]+ 20\.0\d\d ",rows[-1])
    if k in PROOFS:
        assert s.count("[INVITE-SAVE] "+("M228"if k=="old"else"M507")+" O186 S3 K0")==1
    if k in READ:
        assert " D15 "in rows[1] and "LOADSAVE done" in s
        for tag in ("cups632","firstFace463","secondFace633","history664","edict544","obey475","bury530"):
            assert s.count("[INVITE-ACT] "+tag+" trav_rensei ")==1,tag
    if k in RETURN:
        m="M228"if k=="legacy"else"M507"
        assert s.count("Resume scene 3 on "+m+" after save")==1
        assert "LOADSAVE done" in s
    if k=="decline":end("M228 "," G1000 K0 S0 O186 R41 "," F228 41.50 16.50 ")
    if k in ("guest","reserve","closed","polite","early","up"):
        assert " D3 "in rows[1]
        end("M228 "," K0 S0 O219 ")
        cue={"guest":"Bring Kakita Rensei for the audience","reserve":"Bring Kakita Rensei for the audience",
             "closed":"The court is closed.","polite":"The way up to the keep is open.",
             "early":"Kyuden Doji receives no one today","up":"Go up, Kakita-sama."}[k]
        assert s.count(cue)==1
    if k=="up":
        assert s.count("A duel, Kakita-sama?")==0
    if k=="neighbor":
        end("M228 "," G1100 K0 S0 O219 ")
        assert " D3 "in rows[1] and " D17 "in rows[2]
        assert s.count("Go up, Kakita-sama.")==s.count("A duel, Kakita-sama?")==1
        first,second=re.finditer(r"^\[RT\] BOT step \d+: hold,z,75",s,re.M)
        assert first.start()<s.index("Go up, Kakita-sama.")<second.start()<s.index("A duel, Kakita-sama?")
    if k=="clerk":
        end("M507 "," G1000 K1 S0 O186 "," C0P104 L2 ")
        assert s.count("Bring Kakita Rensei to speak with Lady Sanae.")==1
    # The archive stair is unavailable until Sanae's story ends. An
    # accessible quest keeps the compass, and a locked one resumes after tea.
    if k=="track":end(" F507 38.00 22.50 "," P210 "," K1 ")
    if k=="poem":end(" F505 29.00 11.00 "," P209 "," K1 ")
    if k=="incense":
        assert " F507 38.00 22.50 "in rows[0] and " P210 "in rows[0]
        end(" F508 37.00 11.00 "," P210 "," K0 ")
    if k in ("repeat","scanned","expired"):
        end("M507 "," G1100 K0 S0 O234 R41 ")
        assert s.count("The archives, Rensei-san.")==1
    if k=="outside":end("M506 "," G1000 K1 S0 O186 "," F507 38.00 22.50 ")
    if k in ("back","closedstair"):end("M507 "," G1000 K1 S0 O186 "," F507 38.00 22.50 ")
    if k=="archive":end("M508 "," G1100 K0 S0 O234 ")
    if k in ("east","west"):end("M505 "," G1100 K0 S0 O219 ")

class Tea(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        worlds=json.loads((PROJ/"data/map.json").read_bytes())
        cls.maps={mid:worlds[mid]for mid in ("M228","M507")}
        cls.gate=worlds["M228"]["event"]["#3#"]
        cls.desk=worlds["M507"]["event"]["#15#"]
        cls.stair=worlds["M507"]["event"]["#2#"]

    def test_invitation_counter(self):
        import screen_tea as tea
        v=json.loads((PROJ/"data/gvar.json").read_bytes())["G1633"]
        self.assertEqual(v,tea.DESC)
        self.assertEqual((v["type"],v["defval"]),(2,0))

    def test_originals(self):
        import hashlib
        import screen_tea as tea
        gate,desk=tea.before_tea(self.maps)
        stair=deepcopy(self.stair)
        self.assertEqual(stair.pop("reqs0"),[tea.flag("G1633",0)])
        for source,digest in [(gate,"5f9a00cc6b3bd672fa1541dc7797b8c3d8aab6ee36dc00eb3e7993592a4f71c4"),
                              (desk,"dc512ff3af452137fe1cd9f86794c07181fe3700dd03eabeacb6bca336a306fe"),
                              (stair,"cf7b26b27cfeab590f85f48b8602b0c4af8a35fa017b6682e94a86586d2ff7ef")]:
            actual=json.dumps(source,ensure_ascii=False,sort_keys=True).encode()
            self.assertEqual(hashlib.sha256(actual).hexdigest(),digest)
        copy=deepcopy(self.maps)
        copy["M507"]["event"].update({"#15#":desk,"#2#":stair})
        copy["M228"]["event"]["#3#"]=gate
        gv={}
        for _ in range(2):
            tea.stage(copy,gv)
            self.assertEqual(copy,self.maps)
            self.assertEqual(gv,{"G1633":tea.DESC})
        for test in ("M507","M228"):
            self.assertRaises(ValueError,tea.stage,copy,{"G1633":dict(defval=0,name=test)})

    def test_saves(self):
        import screen_tea as tea
        tags=[]
        for mid in ("M228","M507"):
            events=self.maps[mid]["event"]
            staged=tea.save_order(self.maps,mid,events)
            for k,e in staged.items():
                if 'G1398\\"] = 3;' in json.dumps(e):
                    tags.append((mid,k))
        self.assertEqual(tags,[("M228","#3#")])
        body=self.desk["page"][4]["cmdblock"]
        self.assertEqual(body[-8],tea.setv("G1633",0))
        self.assertEqual(body[-7],tea.setv("G417"))
        self.assertEqual(body[-6],tea.code('::rpgvar["G1398"] = 3;'))
        self.assertEqual(body[-5]["text0"],"Rest and save.")
        self.assertEqual(body[-4],tea.code('::rpgvar["G1398"] = 0;'))
        self.assertEqual(body[-2]["rvar"],234)
        self.assertEqual(body[-1]["dest"],dict(mapid="M507",pos=[37.,None,20.,0.]))

    def test_visit(self):
        from itertools import product
        for arrived,done,active,spoken,late in product((False,True), repeat=5):
            values=dict(G403=arrived,G417=done,G1633=int(active),G1321=spoken,G434=late,
                        G425=False,G426=False)
            def valid(reqs):
                return all(values[r["lvar"]]==r["rvar"] for r in reqs or [])
            def select(e):
                if valid(e["reqs0"]):
                    return max((i for i,p in enumerate(e["page"]) if valid(p["reqs"])),default=-1)
                return -1
            gate=select(self.gate)
            if late:self.assertEqual(gate,-1)
            elif not spoken:self.assertEqual(gate,6 if done else 5 if arrived else 4)
            elif done:self.assertEqual(gate,2)
            else:self.assertEqual(gate,(3 if active else 1) if arrived else 0)
            desk=select(self.desk)
            if late:self.assertEqual(desk,-1)
            elif done:self.assertEqual(desk,0 if spoken else 2)
            else:self.assertEqual(desk,4 if arrived and active else -1)
            self.assertEqual(valid(self.stair["reqs0"]),not active)

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
