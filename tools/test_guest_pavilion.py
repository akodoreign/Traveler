"""Two nights at Kyuden Doji. Use only a private test save directory."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE=("G060=12,G300,G301,G302,G303,G332,G333,G334,G335,G321,G346,G347,G352,"
      "G358,G361,G362,G385,G403,G417,G418,G419,G420,G422,G423,G425,G426,G607")
EVE=",G1646,G428,G437,G440"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def route(k):
    second=k in ("oil","take","ready","dawn","iron","eve","keep","challenge","stays","bare","young")
    start=("M550",78,15)
    flags=BASE+(EVE+",G1227=237" if second else ",G1227=239")
    who,team=("P104","P101") if k in ("rear","iron") else ("P104","") if k in ("empty","bare") else ("P101","")
    choice=""
    wake=["hold right 1230","wait 11840",TRACE,"shot @name_room"]
    def ask(blade):
        x,z,f=(85.2,12.42,14.6) if blade else (81.40,13.55,15.44)
        return [f"goto {x} {z} 6700","wait 670",f"face {x} {f}","wait 780",TRACE,
                "shot @name_near","hold z 92","wait 8200",TRACE,"shot @name_gone"]
    if k in ("night","oil","rear","iron","empty","bare","tracked"):
        if k=="tracked":flags+=",G1244=18"
        if k in ("rear","iron"):flags+=",G424"
        if k in ("empty","bare"):flags+=",G1160=2"
        cmd=wake
    elif k in ("take","open","speak","ready"):
        start=("M550",{"take":"oil","open":"night","speak":"rear","ready":"iron"}[k])
        cmd=ask(second)
    elif k in ("cross","return","waits","comes"):
        blade=k in ("waits","comes")
        if k in ("cross","waits"):
            start=("M550","oil" if blade else "night")
            cmd=["goto 74 15 10500","wait 615","goto 74 7 7800","wait 875","hold down 1120",
                 "untilmap M547 26000","wait 1970",TRACE]
        else:
            start=("M547","waits" if blade else "cross")
            cmd=["hold up 1660","untilmap M550 26000","wait 2330",TRACE,
                 "goto 74 15 9500","wait 640",*ask(blade)]
    elif k in ("paid","dawn","keep","challenge"):
        start=("M550",{"paid":"open","dawn":"take","keep":"ready","challenge":"iron"}[k])
        cmd=["warp M550 78 15","wait 1670","hold right 1230","wait 4310",TRACE]
    elif k in ("inn","eve"):
        start=("M917",18,13)
        choice="0"
        cmd=["face 18 15","wait 725",TRACE,"hold z 76","untilmap M550 44000","wait 8020",TRACE,"shot @name_room"]
    elif k in ("older","stays","cleared"):
        flags+=",G1647" if k=="stays" else ",G1646" if k=="older" else ",G428,G437,G440,G430,G434,G1207"
        cmd=wake
    else:raise ValueError(k)
    return start,cmd,choice,flags,who,team


def engine(k):
    name="fold_"+k
    start,cmd,choice,v,lead,crew=route(k)
    slot=None
    path=Path("tmp")/("fold_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    steps=["wait 7530",TRACE,"shot @name_entry",*cmd,"wait 1640",TRACE,"shot @name_end",SAVE,"wait 810"]
    if len(start)==2:
        dest,seed=start
        b=(OUT/("fold_"+seed)/"state.bin").read_bytes()
        assert len(b)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,v,lead,crew="M903",17,11,"G000","P101",""
        steps[:0]=["untilmap "+dest+" 40000","wait 2370"]
        with slot.open("xb") as f:f.write(b)
    else:
        mid,x,z=start
        args+=["clock 21.5","item I147x1","money 1"]
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps],
             vars_=v,choice=choice,lead=lead,lv="30",party=crew,
             hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=121)
        assert not late
        p=Path(playbot.TOOL)/path
        data=p.read_bytes()
        assert len(data)>1024
        p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==b
            slot.unlink()
    (OUT/name/"state.bin").write_bytes(data)
    verify(k)


def verify(k):
    s=(OUT/("fold_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[FOLD\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=3 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 " in row and " U0 V1 R1 " in row for row in rows)
    def final(*conditions):
        for tag in conditions:assert tag in rows[-1],(tag,rows[-1])
    if k in ("night","rear","tracked","inn"):
        final(" G1000 K1 O239 "," S1 W0 C1 ")
        assert "Take the sealed letter from the servant." in s and " F917 " not in rows[-1]
        if k=="tracked":final(" X18 ")
        if k=="inn":final(" Z1 ")
    if k=="challenge":
        final(" G1110 K2 O237 "," S0 W1 C0 ")
        assert "[FOLD-SHOT]" not in s
    if k in ("oil","iron","eve"):
        final(" G1110 K2 O237 "," S0 W1 C0 ")
        assert "Pick up the blade by the mat." in s and " F917 " not in rows[-1]
        if k=="eve":final(" Z1 ")
    if k in ("open","speak","paid"):final(" G1100 K0 O236 "," S0 W0 C0 ")
    if k in ("take","ready","keep","dawn"):final(" G1111 K0 O238 "," S0 W0 C0 ")
    if k in ("cross","waits"):
        assert rows[-1].startswith("M547 ") and "[FOLD-SHOT]" not in s
        final(" K1 O239 " if k=="cross" else " K2 O237 "," S0 W0 C0 ")
    if k in ("return","comes"):
        assert rows[0].startswith("M547 ") and rows[-1].startswith("M550 ")
        final(" G1100 K0 O236 " if k=="return" else " G1111 K0 O238 "," S0 W0 C0 ")
    if k in ("empty","bare"):
        assert s.count("Bring Rensei back to the guest pavilion.")==1
        final(" K0 "," S0 W0 C0 ")
    if k in ("older","stays","cleared","dawn","keep","paid"):
        assert "[FOLD-SHOT]" not in s

class GuestPavilion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import guest_pavilion as g
        cls.g=g
        cls.events=json.loads((PROJ/"data/map.json").read_bytes())["M550"]["event"]

    def test_repeat(self):
        from copy import deepcopy
        sample={"M550":{"event":deepcopy(self.events)}}
        vs={}
        self.g.stage(sample,vs)
        self.g.stage(sample,vs)
        self.assertEqual(self.events,sample["M550"]["event"])
        self.assertEqual(vs,{"G1636":self.g.DESC})
        with self.assertRaises(ValueError):self.g.stage(sample,{"G1636":{}})
        sample["M550"]["event"]["#85#"]["mdlid"]="EP379"
        with self.assertRaises(ValueError):self.g.stage(sample,{})

    def test_goals(self):
        from itertools import product
        g=self.g
        for bits in product((True,False),repeat=9):
            tags=dict(zip(("G426","G1646","G428","G437","G440","G1647","G430","G434","G1207"),bits))
            first=bits[0] and not any(bits[1:])
            last=bits[3] and not any(bits[5:])
            for k in (0,1,2):
                tags["G1636"]=k
                for n in (8,9,85,86):
                    mid,x,z,guards=g.markers(n)
                    expected={8:first and not k,9:last and not k,85:first and k==1,86:last and k==2}[n]
                    self.assertEqual(all(tags[l]==r for l,_,r in guards),expected)
                    e=self.events[f"#{n}#"]
                    self.assertEqual([x,z],[e["pos"][0]/2,e["pos"][2]/2])
                    p=e["page"][0]
                    cond=p["reqs"]+(p["cmdblock"][0]["reqs"] if n in (8,9)else [])
                    self.assertEqual(all(tags[r["lvar"]]==r["rvar"] for r in cond),expected)

    def test_turns(self):
        import crane_camp
        for n,tag,phase,index in ((8,"G1646",1,236),(9,"G1647",2,238)):
            a=self.events[f"#{n}#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
            b=self.events[f"#{n+77}#"]["page"][0]["cmdblock"]
            self.assertEqual(a[:2],crane_camp.access(self.g.WAIT))
            self.assertEqual(b[:2],crane_camp.access(self.g.WAIT))
            self.assertEqual(a.count(self.g.setv("G1636",phase)),1)
            self.assertNotIn(self.g.setv(tag),a)
            self.assertEqual(b.count(self.g.setv(tag)),1)
            self.assertEqual(b[-4],self.g.setv("G1636",0))
            self.assertEqual(b[-2]["rvar"],index)
            self.assertEqual([x["val"]for x in a+b if x.get("cmdtgt")==11 and "val"in x and x["val"]==100],[100,100])
            self.assertEqual(sum(x["cmd"]=="cmd_screenfxoff" for x in a+b),1)

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
