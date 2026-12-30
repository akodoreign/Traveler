"""Watch the last three attacks and leave after resting."""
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
LOAD={"wall":"protect","dark":"wall","interrupt":"wall","tarry":"dark","raise":"flank","aid":"raise","fresh":"aid",
      "resume":"aid","glade":"dark"}
SAVE_AT=set(LOAD.values())|{"glade","resume"}
WAVE={"protect":5,"wall":6,"dark":7,"tarry":8,"flank":5,"raise":6,"aid":7,"fresh":8,"resume":8,
      "glade":8,"lost":5,"retire":6,"quiet":7,"watch":5,"noon":6,"monks":5,"wounded":5,"interrupt":7,"carrier":7}
IDLE={"watch","retire","quiet","tarry","fresh","resume","glade"}
OLD={"flank","raise","aid","fresh","resume"}
RELIEF={"flank","raise","aid","fresh","resume","noon"}
OATH={"protect","wall","dark","tarry","glade","noon","interrupt"}
PARTY="0P1001P1012P1023P1034P1045P1056P1067P107"


def engine(k):
    number=WAVE[k]
    tag="relief_"+k
    flags="G060=12,G1800,G1801,G1363,G1162,G1172,G1173,G1079,G232=15,G1227=175"
    for j in range(1,number):flags+=",G"+str(1162+j)
    if k in OATH:flags+=",G570,G571,G600"
    if k in RELIEF:flags=flags.replace("G232=15","G232=17")+",G217,G1175,G1212"
    lead="P100"
    party="P101,P102,P103,P104,P105,P106,P107"
    if k in OLD:
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    args=[tag,"encinc 0","clock 20.10"]
    loc=("M445",115,21)
    paths=["wait 10211"]
    answer="0"if k=="glade"else "2"if k in IDLE else "0,0"if k=="aid"else "0,1"if k in ("dark","interrupt","carrier")else"0"
    slot=None
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    if k in LOAD:
        verify(LOAD[k])
        raw=(OUT/("relief_"+LOAD[k])/("pause.bin"if k=="resume"else"state.bin")).read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        party=""
        paths=["untilmap M445 57110","wait 23571"]
    paths+=["face 115 19","wait 1066",TRACE,"hold z 72","wait 3358"]
    if k=="glade":paths+=["untilmap M446 75230","wait 5652",TRACE,"wait 1350",TRACE,"shot "+tag+"_end"]
    elif k=="lost":paths+=["evalf "+str(Path(__file__).resolve().with_name("test_gate_title.sk")),"wait 2982","shot "+tag+"_title"]
    else:
        if k not in IDLE:paths+=["until G"+str(1170 if number==7 else 1162+number) + " 265000","wait 6710"]
        paths+=[TRACE,"wait 1377",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:
        args+=["wicketsave "+file.as_posix()+" 1"]
        paths+=[SAVE,"wait 919"]
    pause=file.with_suffix(".pause")
    if k=="aid":args.append("savepass "+pause.as_posix())
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,paths,vars_=flags,lead=lead,party=party,lv="1"if k=="lost"else"35"if k=="wounded"else"64",
                hidden=True,laptop=True,quiet=True,fast=True,choice=answer,extra=args,secs=623 if k=="carrier" else 412)
        assert not late
        if k in SAVE_AT:
            p=Path(playbot.TOOL)/file
            save=p.read_bytes()
            assert len(save)>1024
            (OUT/tag/"state.bin").write_bytes(save)
            p.unlink()
            if k=="aid":
                p=Path(playbot.TOOL)/pause
                save=p.read_bytes()
                assert len(save)>1024
                (OUT/tag/"pause.bin").write_bytes(save)
                p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("relief_"+k)/"log.txt").read_text(errors="replace")
    data=re.findall(r"^\[RELIEF\] read (.+)$",s,re.M)
    print(k,*data,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    number=WAVE[k]
    if k=="glade":
        assert data[0].startswith("M445 D17 ") and data[-1].startswith("M446 ")
        assert "ARRIVE M446"in s and " O176 "in data[-1] and "G011111111"in data[-1]
        assert len(data)==3 and "PRESSURE-"not in s and "RELIEF-ACT"not in s
        assert len(re.findall(r"^\[RELIEF-SET\] read I\d+ G0 R0$",s,re.M))==3
        return
    assert data and data[0].startswith("M445 D17 ") and " E0 M1 U0 A0"in data[0],data
    assert "BOT finished"in s and "replaceTemplate failure"not in s
    def flags(row):return re.search(r" G(\d+) ",row)[1]
    def team(row,wave):
        if k in OLD:
            group=PARTY[:20]+" 0P1041P1052P1063P107 B240 "if wave%2 else "0P1041P1052P1063P107 0P1001P1012P1023P103 B15 "
            assert group in row,row
        else:assert PARTY+" - B0 "in row,row
    team(data[0],min(number,7))
    prefix=flags(data[0])
    assert prefix[:9]==("1"*number+"0"*(9-number)if number<8 else "011111111")
    assert ((" O175 "in data[0])==(number<8)) and (" J17 "in data[0])==(k in RELIEF)
    if k in LOAD:
        saved=(OUT/("relief_"+LOAD[k])/"log.txt").read_text(errors="replace")
        before=re.findall(r"^\[RELIEF\] read (.+)$",saved,re.M)[-1]
        assert before.split(" D17 ")[-1]==data[0].split(" D17 ")[-1],(before,data[0])
    if k=="lost":
        assert "DEFEATED"in s and "ARRIVE M000"in s and "The parties change places"not in s
    else:
        assert len(data)==3 and all(" E0 M1 U0 A0"in r for r in data),data
        state=flags(data[-1])
        team(data[-1],min(number+int(k not in IDLE),7))
        completed=number==8 or number==7 and k not in IDLE
        if completed:assert " O176 "in data[-1] and state[:9]=="011111111"
        else:
            head=number+int(k not in IDLE)
            assert state[:9]=="1"*head+"0"*(9-head) and " O175 "in data[-1]
        assert state[16]=="0"
        items=re.findall(r"^\[RELIEF-SET\] read I(\d+) G(\d+) R(\d+)$",s,re.M)
        assert len(items)==3 and all(x[1]=="0"for x in items)
        assert int(items[-1][0])-int(items[0][0])==3*int(k not in IDLE and number==5 and state[17]=="0"),items
    assert s.count("ARRIVE M898")==int(k not in IDLE)
    assert s.count("Trade travelers at the gate before the next wave.")==int(k in OLD and k not in IDLE and number<7)
    if k in IDLE:
        assert "[RELIEF-ACT]"not in s and "[RELIEF-FOE]"not in s and "[RELIEF-PROP]"not in s
        assert flags(data[0])==flags(data[-1])
        if k=="resume":assert s.count("Objective: the Shinomen Mori")==1
        return
    def actor(tag,n):
        assert re.search(r"\[RELIEF-(?:ACT|FOE|PROP)\] "+tag+" "+n+" ",s),(tag,n)
    def enemy(tag,i):
        return "[RELIEF-FOE] "+tag+" "+str(i)+" " in s
    if number==5:
        assert s.count("Abbot! Down!")==1
        assert enemy("hooves828",0)and enemy("hooves828",1)==(k not in RELIEF)
        for n in ("jinnai","abbot"):actor("down551",n)
        if k=="lost":return
        assert state[18]=="1"
        if state[17]=="1":
            assert "He'll live."in s and "Not today, horse."not in s
            for n in ("left","right","abbot","dark"):actor("wound724",n)
        else:
            assert "He'll live."not in s and "Not today, horse."in s
            actor("gift1086","plate")
    elif number==6:
        assert enemy("fallen662",2)and enemy("fallen662",3)==(k not in RELIEF)
        actor("shields990","shizue")
        actor("shields990","front")
        assert s.count("The crate lid. It was worth keeping.")==int(k in OATH)
        if k in OATH:
            for n in ("lion","crane","ward"):actor("allies885",n)
            actor("board511","board")
    elif number==7:
        assert s.count("[RT] MSG Isawa Haruki: Mass Path to Inner Peace")==1
        assert s.count("[RT] MSG : Out of the smoke")==1
        actor("spider746","4")
        actor("prayer720","haruki")
        actor("light655","light1")
        actor("herald1686","herald")
        actor("step1242","mitsue")
        for tag in ("flee861","herald607","herald1686","vanish305","vanish1642"):
            smoke=re.findall(r"^\[RELIEF-PROP\] "+tag+r" ash(\d+) ",s,re.M)
            assert sorted(map(int,smoke))==([]if tag=="vanish1642"else list(range(40))),tag
        people=re.findall(r"^\[RELIEF-LANE\] (\w+) (\d+) [^ ]+ [^ ]+ S(\d) V(\d) T(\S+) W(\d) H(\d+) M(\d)$",s,re.M)
        assert people
        if k in ("dark","interrupt"):
            # The room owns the same lantern after X162. Checking only the
            # first exterior shot missed a visible bystander after combat.
            for label in ("spider746","herald607","herald1686","vanish1642"):
                assert any(a==label and j=="17" for a,j,*_ in people),label
        for tag,n,awake,body,tool,item,held,mask in people:
            if mask=="1":
                assert tag not in ("released","interrupted","read")
                assert (body,item,held)==("0","0","0"),(tag,n,body,tool,item,held)
            if tag in ("released","interrupted","read"):
                assert mask=="0"
                if awake=="0":assert body==item=="0",(tag,n,body,item)
                if tool=="h_lamp":assert item==body,(tag,n,body,item)
        if k in ("interrupt","carrier"):
            assert re.search(r"^\[RELIEF\] interrupted .* M1 U0 A0$",s,re.M)
            assert any(tag=="interrupted"and n=="17"and m=="0"for tag,n,_,_,_,_,_,m in people)
        if k=="carrier":
            assert "[RELIEF-LAMP] ready"in s
            assert any(tag=="spider746"and n=="17"and a=="1"and tool=="h_lamp"and m=="1"
                       for tag,n,a,_,tool,_,_,m in people)
            assert any(tag=="interrupted"and n=="17"and v=="1"and item=="1"and tool=="h_lamp"
                       for tag,n,_,v,tool,item,_,_ in people)
        assert s.count("Objective: the Shinomen Mori")==1
        assert s.count("[RELIEF-SAVE] M445 O175 S1176")==int(k=="aid")


class LastWatch(unittest.TestCase):
    def test_roles(self):
        import shrine_relief as q
        e=json.loads((PROJ/"data/map.json").read_bytes())["M445"]["event"]
        before=q.original(e)
        self.assertEqual([k for k in e if e[k]!=before[k]],["#17#"])
        groups=[q.arm(before,i) for i in q.PAGES]
        self.assertEqual([b[0]["gid"] for b in groups[0][5]["cmdblocks"]],[160,159])
        self.assertEqual([b[0]["gid"] for b in groups[1][3]["cmdblocks"]],[162,161])
        self.assertEqual(groups[2][5]["gid"],163)
        for i in q.PAGES:
            p=e["#17#"]["page"][i]
            old=before["#17#"]["page"][i]
            self.assertEqual(p["cmdblock"][1]["cmdblocks"][1:],old["cmdblock"][1]["cmdblocks"][1:])
            self.assertEqual(p["reqs"],old["reqs"])
        self.assertEqual(q.arm(e,7)[-8:],groups[2][-8:])
        self.assertEqual(groups[2][-1]["rvar"],176)
        self.assertIn("1176",groups[2][-5]["code"])
        self.assertIn("0;",groups[2][-3]["code"])
        self.assertEqual(e["#17#"]["page"][8],before["#17#"]["page"][8])
        room={"M445":{"event":deepcopy(before)}}
        for _ in range(2):
            q.stage(room)
            self.assertEqual(room["M445"]["event"],e)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
