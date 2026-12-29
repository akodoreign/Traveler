"""Follow Sanae's public and private visits using only an isolated game copy."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE=("G060=12,G300,G301,G302,G303,G332,G333,G334,G335,G321,G346,G347,G352,G358,"
      "G361,G362,G385,G403,G417,G418,G419,G420,G422,G423,G424,G425,G426,G1646,"
      "G440,G428,G437,G1647,G430,G1227=238,G607")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
TRIALS={
    # choice, copy surrendered, duel won, current inventory.
    "empire":("0",True,True,0),
    "house":("1",False,True,1),
    "loss":("1",True,False,0),
    "crew":("0",False,True,1),
    "spare":("0",True,True,99),
}
LINES={name+str(i):(name,i) for name in TRIALS for i in (1,2,3)}
DELIVER=("Join Sanae at the brazier.","Meet Sanae alone by the east screen.",
         "Go around the east screen to Rensei's sword stand.")
POINT=("24.50 24.25","31.00 19.50","35.25 24.25")
QUEST="Objective: the unsigned letter on the table, here at court"
FALLBACK="Objective: the letter on the table - the end of this road"


def route(k):
    lead,crew="P101",""
    v=BASE
    answer=""
    initial=0
    start=("M903",17,11)
    arrive=["warp M509 53 50","untilmap M509 35000","wait 2490",TRACE,"shot @name_throne"]
    step=[
        ["goto 49 46.5 9000","wait 445","face 49 48.5"],
        ["goto 53 41.5 9400","wait 470","goto 60 39 8900","wait 600","face 62 39"],
        ["goto 61 36 6000","wait 480","goto 68 36 9850","wait 480","goto 68 46.5 9600",
         "wait 540","goto 70.5 46.5 4500","wait 510","face 70.5 48.5"]]
    press=["wait 710",TRACE,"shot @name_check","hold z 71","wait 13500",TRACE]
    back=["warp M509 13 18","wait 1880",TRACE,"hold down 1670","untilmap M508 37000","wait 2030",TRACE]
    climb=["hold up 2440","untilmap M509 37000","wait 2230",TRACE]
    if k in TRIALS:
        answer,given,won,initial=TRIALS[k]
        v+=(",G429" if given else "")+(",G431" if won else "")
        if k=="crew":lead,crew="P104","P101"
        body=arrive
    elif k in LINES:
        seed,n=LINES[k]
        start=("M509",seed+str(n-1) if n>1 else seed)
        body=step[n-1]+press
    elif k in ("late","was","prior","oldmark"):
        v+=",G431,G439,G432,G434"
        if k=="late":lead="P103";v+=",G1235,G1227=64"
        elif k=="was":v+=",G1230,G1227=220"
        elif k=="oldmark":start=("M509","crane_letter_empire")
        elif k=="prior":start=("M228","crane_letter_legacy")
        body=arrive if k!="oldmark" else ["wait 2420",TRACE]
        initial=1
    elif k in ("absent","off","tracked"):
        if k!="tracked":lead="P104";v+=",G1160=2"
        else:v+=",G1244=18"
        v+=",G431"
        initial=1
        if k=="absent":body=arrive
        else:
            v+=",G439,G432,G1635=1"
            body=arrive+step[0]+(press if k=="off" else [TRACE])
    elif k in ("again","after"):
        start=("M509","house3" if k=="again"else"empire3")
        body=["warp M509 70.5 46.5","wait 1440",TRACE,"face 70.5 48.5",*press]
    elif k in ("left1","left2","left3"):
        n=int(k[-1])
        start=("M509","empire" if n==1 else "empire"+str(n-1))
        body=back
    elif k in ("back1","back2","back3"):
        n=int(k[-1])
        start=("M508","left"+str(n))
        body=climb
    elif k=="march":
        start=("M509","back3")
        body=["goto 13 36 13600","wait 620","goto 68 36 29500","wait 650",*step[2][4:],*press]
    elif k=="fitted":
        start=("M509","march")
        body=["face 70.5 48.5",*press]
    elif k in ("lit","pick","give"):
        n={"lit":1,"give":2,"pick":3}[k]
        start=("M509","back"+str(n))
        body=[["warp M509 49 46.5"],["warp M509 60 39"],["warp M509 68 36"]][n-1]
        body+=["wait 1770",*(step[2][4:] if n==3 else step[n-1][-1:]),*press]
    else:raise ValueError(k)
    return start,body,answer,v,lead,crew,initial


def engine(k):
    name="silk_"+k
    start,body,choice,v,lead,crew,initial=route(k)
    slot=None
    path=Path("tmp")/("court_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    steps=["wait 6480",TRACE,"shot @name_entry",*body,"wait 1610",TRACE,"shot @name_end",SAVE,"wait 810"]
    if len(start)==2:
        dest,seed=start
        if not seed.startswith("crane_"):seed="silk_"+seed
        b=(OUT/seed/"state.bin").read_bytes()
        assert len(b)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,v,lead,crew="M903",17,11,"G000","P101",""
        steps[:0]=["untilmap "+dest+" 40000","wait 1750"]
        with slot.open("xb") as f:f.write(b)
    else:
        mid,x,z=start
        args+=["clock 13.1","money 40"]
        if initial:args+=["item I147x"+str(initial)]
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps],
             vars_=v,choice=choice,lead=lead,lv="33",party=crew,
             hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=137)
        assert not late
        p=Path(playbot.TOOL)/path
        b2=p.read_bytes()
        assert len(b2)>1024
        (OUT/name/"state.bin").write_bytes(b2)
        p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==b
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("silk_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[WRAP\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=3 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 M1 " in x and " U0" in x for x in rows)
    def end(*expected):
        for word in expected:assert word in rows[-1],(word,rows[-1])
    intro=k in TRIALS
    action=k in LINES or k in ("lit","give","pick","march")
    if intro or action:
        seed,n=LINES.get(k,(k if intro else "empire",{"lit":1,"give":2,"pick":3,"march":3}.get(k,0)))
        choice,given,won,copies=TRIALS[seed]
        done=n==3
        flags="".join(map(str,(int(given),1,1,int(choice=="0"),int(done),int(done))))
        end(" G"+flags+" "," K"+str((n+1)%4)+" "," O220 " if done else " O238 ",
            " I"+str(max(int(n>=2),copies))+" "," A"+str(int(done))+" ",
            " C0P1041P101 " if seed=="crew"else" C0P101 ")
        if n:
            assert any(" D"+str(n+109)+" " in x for x in rows)
            assert "LOADSAVE done" in s
        if not done:
            assert s.count(DELIVER[n])==1
            end(" F509 "+POINT[n]+" ")
            if n==0:end(" B1 ")
            if n==2:end(" W1 ")
        else:end(" H22."," W1 ")
        assert s.count("slides the true copy")==int(n==2 and given)
        assert s.count("his own copy.")==int(n==2 and not given)
        assert s.count("Got The Empress of Nothing")==int(n==2 and not copies)
    assert s.count("in front of the whole court she burns")==int(k in LINES and LINES[k][1]==1 or k=="lit")
    assert s.count("After the duel. Lady Doji Sanae")==int(intro)
    assert s.count(QUEST)==s.count("Got Father's Hilt-wrap.")==int(k in LINES and LINES[k][1]==3 or k in ("pick","march"))
    assert s.count(FALLBACK)==int(k=="prior")
    if k in ("march","fitted"):
        assert "LOADSAVE done" in s and not re.search(r'^\[RT\] BOT step \d+: warp,',s,re.M)
        end(" G111111 K0 O220 "," I1 A1 ")
    if k in ("after","again","oldmark","fitted"):end(" I1 "," A1 "," O220 "," K0 "," W1 ")
    if k=="prior":end(" I1 "," O212 "," K0 ")
    if k=="late":end(" I1 "," O64 "," K0 ")
    if k=="was":end(" I1 "," O220 "," K0 ")
    if k=="absent":end(" G000000 "," I1 "," A0 "," C0P104 L2 ")
    if k in ("off","tracked"):
        end(" G011000 "," K1 "," I1 "," A0 ")
        if k=="tracked":end(" P18 ")
        else:assert s.count("Bring Rensei back to finish his visit at court.")==1
    if k.startswith(("left","back")):
        n=int(k[-1])
        end("M508 " if k.startswith("left")else"M509 "," G111100 "," K"+str(n)+" ",
            " O238 "," I"+str(int(n==3))+" A0 "," F509 "+POINT[n-1]+" ")

class CourtSilk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import white_silk
        cls.g=white_silk
        cls.room=json.loads((PROJ/"data/map.json").read_bytes())["M509"]["event"]

    def test_rebuild(self):
        from copy import deepcopy
        r=deepcopy(self.room)
        r["#16#"]=self.g.original(r)
        for n in range(12,16):
            e=r[f"#{n}#"]
            self.assertEqual(e["reqs0"],e["page"][0]["reqs"])
            self.assertEqual(e["reqs0"].pop(),self.g.flag("G1635",2,"<"))
            e["page"][0]["reqs"].pop()
        for n in self.g.SITES:del r[f"#{n}#"]
        variables={}
        m={"M509":{"event":r}}
        self.g.stage(m,variables)
        self.g.stage(m,variables)
        self.assertEqual(variables,{"G1635":self.g.DESC})
        self.assertEqual(r,self.room)
        self.assertRaises(ValueError,self.g.stage,m,{"G1635":{"name":"occupied"}})
        r["#111#"]["pos"][0]+=.5
        self.assertRaises(ValueError,self.g.stage,m,variables)

    def test_stations(self):
        from itertools import product
        names=("G430","G432","G439","G434","G1235","G1207","G1321","G429","G433")
        for bits in product((False,True),repeat=len(names)):
            for step in range(4):
                v=dict(zip(names,bits),G1635=step)
                ready=bits[0] and not any(bits[3:6])
                before=ready and not any(bits[1:3]) and step==0
                pending=ready and all(bits[1:3]) and step!=0
                for n in [16,110,111,112]:
                    mid,x,z,conditions=self.g.markers(n)
                    available=before if n==16 else pending and n==step+109
                    self.assertEqual(available,all(v[l]==r for l,op,r in conditions))
                    e=self.room[f"#{n}#"]
                    self.assertEqual((x,z),(e["pos"][0]/2,e["pos"][2]/2))
                    page=e["page"][int(n==16)]
                    self.assertEqual(available and (n!=16 or bits[6]),
                                     all(v[t["lvar"]]==t["rvar"] for t in page["reqs"]))

    def test_blank_and_copy(self):
        import crane_camp
        public,book,gift=(self.room[f"#{n}#"]["page"][0]["cmdblock"] for n in self.g.SITES)
        for block in [public,book,gift]:self.assertEqual(block[:2],crane_camp.access(self.g.BRING))
        self.assertNotIn("I147",str(public))
        self.assertNotIn("A126",str(book))
        self.assertIn("G429",str(book))
        self.assertIn("NUM_I147",str(book))
        self.assertEqual(str(book).count("cmd_itemop"),1)
        self.assertEqual([c["itemid"] for c in gift if "itemid"in c],["A126"])
        self.assertEqual(gift[-2]["rvar"],220)
        self.assertEqual(gift[-1],self.g.setv("G1230"))
        self.assertLess(gift.index(self.g.setv("G434")),gift.index(self.g.setv("G1635",0)))

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
