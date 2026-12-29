"""Approach the Lion envoy, leave before the cry and come back from the port."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


BASE=("G060=12,G300,G301,G302,G303,G305,G310,G312,G313,G315,G316,G319=3,G320,G321,"
      "G322,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G346,G1227=23")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"sound":"cup","leave":"cup","again":"leave","lady":"again","later":"sound",
      "port":"marked","back":"port","spot":"back","walk":"welcome","press":"walk",
      "both":"team","rearcry":"behind"}
TOAST={"cup","walk","marked","team","behind"}
CRY={"sound","lady","witness","press","both","rearcry","older"}
OTHER={"marked","port","back","spot"}
ASK=["face 70 31","wait 910",TRACE,"shot @name_lion","hold z 70",
     "until G1632 28400","wait 2150",TRACE]
LADY=["face 43 23","wait 860",TRACE,"shot @name_sanae"]
WITNESS=["hold z 72","untilmap M210 37800","wait 2310",TRACE]
WEST=["goto 67 24.68 6100","goto 49.2 24.68 8290","goto 48.8 21.5 4550",
      "goto 43 20.94 4600","wait 550"]
BORDER=["face 77 37","wait 915",TRACE,"hold z 71","untilmap M211 33500","wait 2150",TRACE]


def engine(k):
    name="dinner_"+k
    who,members,flags,answer="P101","",BASE+",G371",""
    mid,x,z="M211",70,29
    slot=None
    path=Path("tmp")/("toast_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    if k in LOAD:
        raw=(OUT/("dinner_"+LOAD[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,flags="M903",17,11,"G000"
        with slot.open("xb")as f:f.write(raw)
        where="M210" if k in ("again","back","later") else "M211"
        command=["untilmap "+where+" 37200","wait 4470",TRACE,"shot @name_resume"]
    else:
        if k=="marked":flags+=",G1256,G1257,G1244=102"
        if k=="team":flags+=",G349,G350"
        if k in ("behind","nobody","reserve","guest","alone"):
            who="P104"
            if k=="behind":members="P107,P105,P103,P106,P102,P100,P101"
            if k in ("reserve","guest"):flags+=",G1160=2"
        args+=["clock 20.1","money 406"]
        if k in ("arrival","welcome","empty"):
            if k=="empty":who="P104"
            mid,x,z="M903",17,11
            flags=BASE
            command=["wait 1510",TRACE,"warp M211 61 6.15","wait 19150",TRACE]
        elif k=="late":
            flags=BASE+",G347,G348,G1227=24"
            mid,x,z="M903",17,11
            command=["wait 1510",TRACE,"warp M211 61 6.15","wait 5070",TRACE]
        else:
            if k in ("guest","alone","witness","older"):
                x,z=43,20.98
                flags+=(",G1632=1")
                if k=="older":flags=flags.replace(",G371","")
            if k=="behind":x,z=70,25.3
            if k=="yumi":x,z,answer=38,28,"2"
            if k=="eriko":x,z,answer=82,27,"2"
            command=["wait 6710",TRACE]
    if k in TOAST:
        if k=="walk":
            command+=["goto 69.8 9.7 6100","wait 468","goto 69.8 27.13 9130",
                      "goto 70 28.91 5010","wait 630"]
        if k=="behind":command+=["face 70 31","hold up 499","wait 870"]
        command+=ASK
    if k in ("nobody","reserve"):command+=ASK[:-3]+["wait 5120",TRACE]
    if k in ("guest","alone"):command+=LADY+["hold z 70","wait 4320",TRACE]
    if k in ("yumi","eriko"):
        command+=["face "+str(x)+" "+str(z+2),"wait 1110",TRACE,"hold z 77","wait 5110",TRACE]
    if k=="rearcry":command+=["face 70 24","hold down 430","wait 510"]+WEST
    if k in ("sound","press","leave","port","both"):command+=WEST
    if k in ("leave","port"):
        command+=LADY+["goto 39.5 18.7 5020","goto 39.5 6.84 8210","face 39.5 2",
                       "hold down 1350","untilmap M210 31880","wait 2310",TRACE]
    if k in ("again","back","later"):
        command+=["warp M210 76.5 34.5","wait 2390"]+BORDER
    if k in ("lady","spot"):
        command+=["goto 45.5 9.86 8880","wait 480","goto 45.5 20.86 7860","wait 408",
                  "goto 43 20.95 5400","wait 620"]
    if k in CRY or k=="spot":command+=LADY
    if k in CRY:command+=WITNESS
    command+=["wait 1400",TRACE,"shot @name_end",SAVE,"wait 810"]

    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name)for s in command],
                vars_=flags,choice=answer,lead=who,party=members,lv="65",
                hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=196)
        assert not late
        p=Path(playbot.TOOL)/path
        assert p.is_file()
        b=p.read_bytes()
        assert len(b)>1024
        (OUT/name/"state.bin").write_bytes(b)
        p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


ORIGINAL={5: '593e5a70edcec1613d83cda27bd728c35fef645c1775cbae3ee45141e54a65c2', 6: '59eb5b4590aa4b151fe963a728669ce2a77ed833590a0fb93b20ad8180c48ff3', 7: 'e2ad6e951aaa037c5bfd2a299be888ef138287a1265104905ea2d80370362f2c', 8: 'dd0eb39ad99ee08c4ba80f638259d1f61aae4d0c4011d97eea5ee15b71e9899a', 9: '5f8e58c7d60f678b01c3baa709c716ccc823ea548a177557997d240c5837b1c5', 10: '368f6931a28c7bfa3eeaefc8ff1a11ca028720fe898ef72f92e5e4529d6a6ae6', 11: '703c49918a6becc32b206c7c6d941f14f2c99f531d3f61d8a5fefc729a38163e'}

def verify(k):
    s=(OUT/("dinner_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[TOAST\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>1 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 M1 U0 "in r for r in rows)
    def end(*fields):
        for f in fields:assert f in rows[-1],(f,rows[-1])
    if k in LOAD:assert "LOADSAVE done" in s
    intro=k in ("arrival","welcome")
    assert s.count("A dinner in a garden of a thousand lanterns.")==intro
    assert s.count("A jealous painter with ink-stained sleeves")==intro
    assert s.count("A Lion envoy at a side table")==int(k in TOAST)
    assert s.count("Join Lady Sanae by the lanterns west of the pond.")==int(k in TOAST)
    assert s.count("Minutes later: a cry from the dark end")==int(k in CRY)
    assert s.count("Say nothing yet, Rensei-san. Remember everything.")==int(k in CRY)
    assert s.count("Next day. Objective: the land-bridge")==int(k in CRY)
    if intro:
        end("M211 "," G1100 K0 "," O23 "," F211 35.00 15.50 ")
        for tag in ("gaze840","border548","generals535","painter718"):
            assert s.count("[TOAST-ACT] "+tag+" trav_rensei ")==1,tag
    if k in TOAST:
        end("M211 "," G1100 K1 "," O23 ")
        assert any(" D10 " in r for r in rows)
        for tag in ("raise437","raise1010","defend392","fever507","silence789"):
            assert s.count("[TOAST-ACT] "+tag+" trav_rensei ")==1,tag
        if k not in ("marked","behind"):end(" F211 21.50 11.50 ")
    if k in CRY:
        end("M210 "," K0 "," O24 "," G1011 " if k=="older"else" G1111 ")
        assert any(" D85 "in r for r in rows)
        for tag in ("cry818","cut309","cut531","cut739","cut1344","steps253",
                    "steps703","steps1189","witness617"):
            assert s.count("[TOAST-ACT] "+tag+" trav_rensei ")==1,tag
    if k in ("team","both"):end(" Y11 ")
    if k in ("behind","rearcry"):end(" C0P1041P1072P1053P1034P1065P1026P1007P101 ")
    if k in ("yumi","eriko"):
        end("M211 "," G1100 K0 "," Y00 ")
        assert s.count("CHOICE 2: Leave")==1
        assert any((" D8 "if k=="yumi"else" D9 ")in r for r in rows)
    if k in ("nobody","reserve","guest","alone"):
        alarm=k in ("guest","alone")
        end("M211 "," G1100 K1 " if alarm else " G1100 K0 "," C0P104 ")
        assert s.count("Bring Kakita Rensei" if alarm else"The Lion envoy is expecting Kakita Rensei.")==1
    if k=="empty":end(" G1000 K0 "," C0P104 ")
    if k=="late":end(" G1011 K0 "," O24 ")
    if k in ("leave","port"):end("M210 "," G1100 K1 "," O23 ")
    if k in ("again","back","spot"):end("M211 "," G1100 K1 "," O23 ")
    if k in OTHER:
        end(" T102"," F210 28.00 10.00 ")
        if k!="port":
            # mkPoint chooses the edge nearest the player, at the same X.
            px=float(rows[-1].split()[1])
            end(" X%.2f 1.50 V"%px)
    if k in ("leave","again"):end(" F211 21.50 11.50 ")
    if k=="spot":end(" D85 ")
    if k=="later":end("M211 "," G1111 K0 "," O24 ")
class Dinner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms=json.loads((PROJ/"data/map.json").read_bytes())
        cls.events=cls.ms["M211"]["event"]

    def test_old_dialogue(self):
        import garden_toast as q
        import hashlib
        old=q.original(self.events)
        # Only these actor, intro and toast pages participate in the split.
        for n,digest in ORIGINAL.items():
            row=deepcopy(old[f"#{n}#"])
            self.assertEqual(hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest(),digest)
        local={"M211":{"event":old}}
        vs={}
        q.stage(local,vs)
        q.stage(local,vs)
        self.assertEqual(old,self.events)
        self.assertEqual(vs,{"G1632":q.DESC})
        gv=json.loads((PROJ/"data/gvar.json").read_bytes())
        self.assertEqual(gv["G1632"],q.DESC)
        self.assertEqual(gv["G1632"]["type"],2)

    def test_seating(self):
        import garden_toast as q
        for seen in (False,True):
            for step in (0,1):
                for departed in (False,True):
                    for active in (False,True):
                        flags=dict(G346=True,G371=seen,G1632=step,G347=departed,G1321=active,G349=False,G350=False)
                        def ok(reqs):
                            return all(flags[r["lvar"]]==r["rvar"] for r in reqs)
                        before=not step and not departed
                        for n in (5,6,8,9,10):
                            one=self.events[f"#{n}#"]
                            self.assertEqual(ok(one["reqs0"]),before)
                            self.assertEqual(ok(one["page"][0]["reqs"]),before)
                        self.assertEqual(ok(self.events["#7#"]["page"][1]["reqs"]),before and active and not seen)
                        west=self.events["#85#"]
                        self.assertEqual(ok(west["reqs0"]),step==1 and not departed)
                        self.assertEqual(west["page"][0]["reqs"],q.AFTER)
                        self.assertEqual(ok(self.events["#11#"]["reqs0"]),departed)
                        self.assertEqual(self.events["#84#"]["dest"],{"mapid":"M210","evid":5})

    def test_witness(self):
        import garden_toast as q
        w=self.events["#85#"]
        self.assertEqual(w["pos"][:3],[43,4,23])
        self.assertEqual(w["mdlid"],"EP305")
        body=w["page"][0]["cmdblock"]
        self.assertEqual(body[:3],[*q.access(q.LADY),q.CLEAR])
        self.assertEqual(sum(c["cmd"]=="cmd_hpmp" for c in body),2)
        self.assertEqual(body[-2]["rvar"],24)
        self.assertEqual(body[-1]["dest"]["mapid"],"M210")
        path=PROJ/"plugin/rokugan/RokuganMarkerData.sk"
        marks=path.read_text(encoding="utf8")
        import ast
        exits,=(l for l in marks.splitlines()if l.startswith("\tM211 = [["))
        self.assertEqual([x[0]for x in ast.literal_eval(exits.split(" = ")[1].rstrip(","))],["M217","M210"])
        self.assertIn('["M211", 21.5, 11.5, [["G347", "==", false], ["G1632", "==", 1]]]',marks)

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
