"""Inspect Nashiko's debate on the original road and the unified party."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
import uuid
import playbot
from test_pearl_road import check,CAMP,FULL,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
RIGHT=(0,1,0,0,1,0,1,0)
WRONG=tuple(1-i for i in RIGHT)
PROOF=(("G248","G051","G285"),("G570","G319=4","G1660"),("G818","G949","G750"),
       ("G569","G1676","G1668"),("G696","G1706"),("G946","G949","G1667"),
       ("G970","G1030","G1669"),("G1076","G1154"))
FIRST=[t[0]for t in PROOF]
ALT=list(dict.fromkeys(t[1]for t in PROOF))
THIRD=[t[-1]for t in PROOF]
LOAD={"reload":"all","resume":"mixed","heritage":"heir"}
CASES="all reload zero none mixed resume courtesy third late deliberate heir heritage"
SAVED=set(LOAD.values())|{"third"}
ORDINARY={"mixed","none","deliberate"}
SPLIT={"courtesy","mixed","resume"}
def plans(k):
    key=LOAD.get(k,k)
    topics=RIGHT
    flags=FIRST+["G434","G421=1"]
    if key=="zero":topics=WRONG
    if key=="heir":flags=["G051"]
    if key=="none":flags=[]
    if key=="mixed":flags=["G285","G319=4","G1676","G1076"]
    if key=="courtesy":flags=ALT
    if key=="third":flags=THIRD
    if key=="late":
        flags=ALT+["G421=1"]
        topics=tuple(1-i if n in (0,3,4,6)else i for n,i in enumerate(RIGHT))
    hit=[i for i,options in enumerate(PROOF)if topics[i]==RIGHT[i]and set(flags).intersection(options)]
    return topics,flags,hit

def engine(k):
    assert k in CASES.split()
    topics,more,hit=plans(k)
    flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1227=179"
    party=FULL
    if k in SPLIT:
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if more:flags+=","+",".join(more)
    tag="jade_"+k
    args=[tag,"encinc 0","clock 13.0"]
    loc=("M452",86,19)
    menu=",".join(map(str,[0,*topics,int(k not in SAVED)]))
    steps=["wait 12751","face 88 19","wait 1411",TRACE,"shot "+tag+"_entry","hold z 68"]
    slot=None
    temp=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    if k in LOAD or k=="heir":
        if k in LOAD:
            verify(LOAD[k])
            origin="jade_"+LOAD[k]
        else:
            from test_duty_plaque import verify as plaque_check
            plaque_check("eggs")
            origin="duty_eggs"
        raw=(OUT/origin/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,origin,sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(p for n in range(90,97)if not(p:=folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000";party="";loc=("M903",17,11)
        if k=="heir":
            steps=["untilmap M452 77000","wait 8571","warp M452 86 19",*steps]
        else:steps=[];menu=""
    if k in ORDINARY:args+=["hear"]
    if k in SAVED:args+=["jadepacket "+temp.as_posix()]
    steps+=["until G1195 972000","wait 541",TRACE,"shot "+tag+"_end","wait 379"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,steps,vars_=flags,lead="P100",party=party,lv="69",
            hidden=True,laptop=True,quiet=True,fast=k not in ORDINARY,choice=menu,extra=args,secs=1110 if k in ORDINARY else 575)
        assert not late
        if k in SAVED:
            tmp=Path(playbot.TOOL)/temp
            packet=tmp.read_bytes()
            assert len(packet)>1024
            (OUT/tag/"state.bin").write_bytes(packet)
            tmp.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)

def verify(k):
    s=check("jade_"+k)
    topics,flags,wins=plans(k)
    reads=re.findall(r"^\[JADE\] (\w+) ([^\n]+)$",s,re.M)
    assert reads
    first,end=reads[0],reads[-1]
    print(k,first,end,flush=True)
    assert end[0]=="fight"and end[1].startswith("M453 ")
    assert f"B{240 if k in SPLIT else 0} G111000 H{len(wins)} O179 E0 A0 U0"in end[1]
    def dialogue(phrase):
        printed=sum(phrase in line for line in s.splitlines() if line.startswith("[RT] MSG "))
        if k not in ORDINARY:return printed
        keys=re.findall(r"^\[RT\] HEAR SAY (-?\d+) .*?"+re.escape(phrase),s,re.M)
        assert printed==2*len(keys),(phrase,printed,keys)
        for key in set(keys):assert s.count("[RT] HEAR END "+key+" ")==keys.count(key),key
        return len(keys)
    if k in ORDINARY:assert "[RT] HEAR "in s and "-rtfast"not in s and "HEAR CUT"not in s
    assert "The Empress of Nothing"in s
    if k in ("heir","heritage"):
        assert "LOADSAVE done"in s and end[1].endswith(" I1")
    assert "[JADE-LINE] fight 0"in s
    if k in LOAD:
        assert "LOADSAVE done"in s and "The debate:"not in s and len(reads)==1
        return
    assert first[0]=="gate"and " G000000 H0 O179 E0 A0 U0"in first[1]
    assert first[1].split(" G")[0][4:]==end[1].split(" G")[0][4:]
    assert dialogue("Something in the glade cracks like glaze.")==len(wins)
    assert dialogue('plaque on the mat between them.')==int(topics[3]==0)
    assert sum(1 for tag,_ in reads if tag=="save")==int(k in SAVED)
    assert sum(1 for tag,_ in reads if tag=="stand")==1
    if k in SAVED:
        saved=dict(reads)["save"]
        assert f"G110000 H{len(wins)} O179 E0 A0 U0"in saved
        assert saved.split(" I")[-1]==first[1].split(" I")[-1]
    poses=dict(re.findall(r"^\[JADE-POSE\] (\w+) ([^\n]+)$",s,re.M))
    assert poses and all(" A9 "in p and p.endswith(" V0") for p in poses.values())
    for i in range(8):
        pose=poses[f"answer{i}_468"]
        hit=sum(int(j<i)for j in wins)
        assert f"H{hit} A9 D{8-hit} C0"in pose
    for i in range(1,len(wins)+1):
        pieces=poses[f"glaze{i}_508"]
        assert f"H{i} A9 D{8-i} C7"in pieces
        assert f"H{i} A9 D{8-i} C0"in poses[f"glaze{i}_1211"]
    assert ("scar_989"in poses)==("G434"in flags)
    # EP1164 always has the blue Crane crest on the court robe.
    decals=dict(re.findall(r"^\[JADE-LINE\] (\w+) (\d+)$",s,re.M))
    assert all(int(decals[key])==1+int("G434"in flags)for key in poses)
    present=topics[3]==0
    assert ("plaque_1430"in poses)==present
    if present:assert " P1 L1 "in poses["plaque_2111"]
    assert f" P{int(present)} L{int(present)} "in poses["stand_1577"]

class Shields(unittest.TestCase):
    def test_shields(self):
        import eight_shields as w
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        prior=w.original(room)
        self.assertEqual({n for n,v in prior["event"].items()if v!=room["event"][n]},{"#2#"})
        data={"M453":prior}
        for _ in range(2):
            w.stage(data)
            self.assertEqual(data["M453"],room)
        def recurse(seq):
            tally=0
            for i,c in enumerate(seq):
                if c.get("lvar")=="G1189"and c.get("op")=="+=":
                    self.assertEqual(seq[i+1:i+3],w.beat("glaze",1612))
                    tally+=1
                for sub in c.get("cmdblocks",[]):tally+=recurse(sub)
            return tally
        cmds=room["event"]["#2#"]["page"][1]["cmdblock"]
        self.assertEqual(recurse(cmds),22)
        line=cmds[0]["cmdblocks"][0]
        self.assertEqual(line[-2],w.beat("end")[0])
        self.assertEqual(line[-1]["text0"],"Save.")
        option=[c for c in line if c["cmd"]=="cmd_choices"][3]
        arm=option["cmdblocks"][0]
        self.assertEqual(arm[:2],w.beat("plaque",2486))
        self.assertIn("plaque on the mat",arm[2]["text"])

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
