"""Keep the original gate roster through the ram."""
from copy import deepcopy
from pathlib import Path
import json
import uuid
from hashlib import sha256
import re
import sys
import unittest

import playbot
from test_garden_night import OUT,PROJ,SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
LOAD={"brands":"breach","charge":"brands","hold":"charge",
      "torches":"split","collar":"torches","disband":"collar","after":"ryozo"}
SAVE_AT=set(LOAD.values())
WAVE={"breach":2,"brands":3,"charge":4,"hold":5,"split":2,"torches":3,"collar":4,"disband":5,
      "ryozo":4,"after":5,"flare":4,"lost":2,"interrupt":2,"leave":2,"review":3,"wait":4}
IDLE={"hold","disband","after","leave","review","wait"}
OLD={"split","torches","collar","disband"}
BLOOD={"breach","brands","charge","hold","ryozo","after"}
RELIEF={"breach","brands","charge","hold","flare"}
PARTY="0P1001P1012P1023P1034P1045P1056P1067P107"


def engine(k):
    number=WAVE[k]
    tag="pressure_"+k
    flags="G060=12,G1800,G1801,G1363,G1162,G1172,G1173,G1079,G232=15,G1227=175,G570,G571,G600"
    for j in range(1,number):flags+=",G"+str(1162+j)
    if k in BLOOD:flags+=",G050"
    if k in RELIEF:flags+=",G217" if k=="flare" else ",G281"
    lead="P100"
    party="P101,P102,P103,P104,P105,P106,P107"
    if k in OLD:
        flags=flags.replace("G1801,","")+",G1160=15"
        lead="P104"
        party="P105,P106,P107"
    args=[tag,"encinc 0","clock 18.10"]
    if k=="ryozo":args+=["hear"]
    loc=("M445",115,21)
    paths=["wait 10140"]
    answer="1"if k=="review"else "2"if k in IDLE else "0"
    slot=None
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    if k in LOAD:
        verify(LOAD[k])
        raw=(OUT/("pressure_"+LOAD[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        party=""
        paths=["untilmap M445 57110","wait 9571"]
    paths+=["face 115 19","wait 1066",TRACE,"hold z 72","wait 3358"]
    if k=="lost":paths+=["evalf "+str(Path(__file__).resolve().with_name("test_gate_title.sk")),"wait 2982","shot "+tag+"_title"]
    else:
        if k not in IDLE:paths+=["until G"+str(1170 if number==7 else 1162+number) + " 453000","wait 6710"]
        paths+=[TRACE,"wait 1377",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:
        args+=["wicketsave "+file.as_posix()+" 1"]
        paths+=[SAVE,"wait 919"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,paths,vars_=flags,lead=lead,party=party,lv="1"if k=="lost"else"64",
                hidden=True,laptop=True,quiet=True,fast=k!="ryozo",choice=answer,extra=args,secs=590 if k=="ryozo" else 545)
        assert not late
        if k in SAVE_AT:
            p=Path(playbot.TOOL)/file
            save=p.read_bytes()
            assert len(save)>1024
            (OUT/tag/"state.bin").write_bytes(save)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("pressure_"+k)/"log.txt").read_text(errors="replace")
    def dialogue(phrase):
        echoes=sum(phrase in line for line in s.splitlines() if line.startswith("[RT] MSG "))
        if k!="ryozo":return echoes
        keys=re.findall(r"^\[RT\] HEAR SAY (-?\d+) .*?"+re.escape(phrase),s,re.M)
        assert echoes==2*len(keys),(phrase,echoes,keys)
        for key in keys:assert s.count("[RT] HEAR END "+key+" ")==1,key
        return len(keys)
    if k=="ryozo":assert "[RT] HEAR "in s and "-rtfast"not in s and "HEAR CUT"not in s
    data=re.findall(r"^\[PRESSURE\] read (.+)$",s,re.M)
    print(k,*data,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    number=WAVE[k]
    assert len(data)>=1 and data[0].startswith("M445 D17 ") and " E0 M1 U0 A0"in data[0],data
    assert "BOT finished"in s and "replaceTemplate failure"not in s
    def flags(row):return re.search(r" G(\d+) ",row)[1]
    def team(row,wave):
        if k in OLD:
            group=PARTY[:20]+" 0P1041P1052P1063P107 B240 "if wave%2 else "0P1041P1052P1063P107 0P1001P1012P1023P103 B15 "
            assert group in row,row
        else:assert PARTY+" - B0 "in row
    team(data[0],number)
    start=flags(data[0])
    assert start[:9]=="1"*number+"0"*(9-number)
    assert " O175 "in data[0]
    if k in LOAD:
        before=(OUT/("pressure_"+LOAD[k])/"log.txt").read_text(errors="replace")
        prev=re.findall(r"^\[PRESSURE\] read (.+)$",before,re.M)[-1]
        assert prev.split(" D17 ")[-1]==data[0].split(" D17 ")[-1]
    if k=="lost":
        assert "DEFEATED"in s and "ARRIVE M000"in s and "The parties change places"not in s
    else:
        assert len(data)==3 and all(" E0 M1 U0 A0"in row and " O175 "in row for row in data),data
        state=flags(data[-1])
        team(data[-1],number+int(k not in IDLE))
        assert state[:9]==("1"*(number+1)+"0"*(8-number)if k not in IDLE else start[:9])
        if number>=4 and k not in {"wait"}:
            assert state[12:15]==str(int(k in BLOOD))+str(int(k in RELIEF))*2,state
            assert (" J17 "in data[-1])==(k in RELIEF)
    assert s.count("Trade travelers at the gate before the next wave.")==int(k not in IDLE and k in OLD)
    assert s.count("ARRIVE M898")==int(k not in IDLE)
    if k in IDLE:
        assert "[PRESSURE-ACT]"not in s and "[PRESSURE-FOE]"not in s and "[PRESSURE-PROP]"not in s
        assert flags(data[0])==flags(data[-1])
        return
    observer=re.findall(r"^\[PRESSURE-PORTER\] (\w+) S(\d) V(\d) H(\d) P(\d+)$",s,re.M)
    assert observer
    for moment,scheduled,shown,tool,things in observer:
        if moment in ("read","interrupted","released"):
            assert scheduled==shown,(k,moment,scheduled,shown)
            if not int(shown):assert tool==things=="0"
        else:assert shown==tool==things=="0",(k,moment,shown,tool,things)
    if k=="interrupt":
        assert re.search(r"^\[PRESSURE\] interrupted .* M1 U0 A0$",s,re.M)
        assert any(t[0]=="interrupted" and t[1:3]==("1","1") for t in observer)
    def actor(tag,n):
        assert re.search(r"\[PRESSURE-(?:ACT|FOE|PROP)\] "+tag+" "+n+" ",s),(tag,n)
    if number==2:
        assert s.count("Stand behind me. Everyone.")==1
        actor("crack724","gate")
        actor("crack724","2")
        actor("guard512","scout")
    elif number==3:
        assert s.count("Rhubarb! Anything wet!")==1
        for i in (3,4,5):actor("brands611",str(i))
        actor("rhubarb721","pail")
        actor("rhubarb721","healer")
    else:
        actor("ram819","ram")
        for n in ("lf","rf","lb","rb"):actor("ram819",n)
        assert dialogue("a rider in polished Seppun armour")==int(k in BLOOD)
        assert dialogue("captain in an iron collar")==int(k not in BLOOD)
        if k in BLOOD:
            for n in ("7","8"):actor("ride1085",n)
            actor("razor391","sword")
            actor("armor716","armor")
            actor("rest717","scout")
            assert dialogue("You took a good man's name")==1
        else:
            actor("collar528","gorget")
            actor("collar528","6")
        assert dialogue("A blue star over the plains")==int(k in RELIEF)
        if k in RELIEF:
            actor("flare1062","flare")
            actor("horn770","captain")
        else:assert "PRESSURE-ACT] horn"not in s


class MiddleWave(unittest.TestCase):
    def test_roles(self):
        import ram_road as q
        e=json.loads((PROJ/"data/map.json").read_bytes())["M445"]["event"]
        before=q.original(e)
        self.assertEqual([k for k in e if e[k]!=before[k]],["#17#"])
        rows=[q.arm(before,i) for i in q.PAGES]
        self.assertEqual([rows[0][2]["gid"],rows[1][3]["gid"]],[155,156])
        rider,captain=rows[2][1]["cmdblocks"]
        self.assertEqual([rider[5]["gid"],captain[1]["gid"]],[158,157])
        self.assertEqual(rider[9]["lvar"],"G1174")
        self.assertEqual(rows[2][4]["cmdblocks"][0][3]["lvar"],"G1175")
        for i,seq in enumerate(rows,2):
            p=e["#17#"]["page"][i]
            old=before["#17#"]["page"][i]
            self.assertEqual(p["cmdblock"][1]["cmdblocks"][1:],old["cmdblock"][1]["cmdblocks"][1:])
            self.assertEqual(p["reqs"],old["reqs"])
            self.assertEqual(seq[-1]["reqs"],[q.flag("G1160",0)])
        room={"M445":{"event":deepcopy(before)}}
        for _ in range(2):
            q.stage(room)
            self.assertEqual(room["M445"]["event"],e)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
