"""Read both histories of the Naga meeting and walk back after a save."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import PROJ,OUT,SAVE
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CAMP="G060=12,G1800,G1801,G1363,G1162,G1172,G1170"
FULL="P101,P102,P103,P104,P105,P106,P107"
LOAD={"repeat":"witness","again":"pending"}
CASES="witness usual silent pending gone legacy east repeat again missed old back"
SPEAR={"witness","pending","legacy","east","back","repeat","again"}
GUIDE={"witness","usual","legacy","east","repeat"}
LATE={"gone","back"}
ACTIVE=set(CASES.split())-set(LOAD)-{"old"}

def travel(tag,loc,trace,flags,party,paths,*,save=False,prior=None,answer="0",hour="8.5",level="64",seconds=168):
    slot=None
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    args=[tag,"encinc 0","clock "+hour]
    bot=["wait 8639"]
    if prior:
        raw=(OUT/prior/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",tag,prior,sha256(raw).hexdigest(),flush=True)
        slot=next(p for i in range(90,97) if not (p:=Path(playbot.TOOL)/"savedata"/f"save{i:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        bot=["untilmap "+loc[0]+" 55000","wait 8422"]
        flags="G000";party="";loc=("M903",17,11)
    bot+=[trace,"shot "+tag+"_entry"]+paths+[trace,"wait 1344",trace,"shot "+tag+"_end"]
    if save:
        args+=["wicketsave "+file.as_posix()+" 1"]
        bot+=[SAVE,"wait 987"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,bot,vars_=flags,lead="P100",party=party,lv=level,
            fast=True,hidden=True,quiet=True,laptop=True,choice=answer,extra=args,secs=seconds)
        assert not late
        if save:
            src=Path(playbot.TOOL)/file
            rawout=src.read_bytes()
            assert len(rawout)>1024
            (OUT/tag/"state.bin").write_bytes(rawout)
            src.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()

def check(tag):
    s=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR|Forest \w+ unavailable|dressing unavailable",s)
    return s

def engine(k):
    assert k in CASES.split()
    flags=CAMP
    party=FULL
    if k in GUIDE|LATE:flags+=",G1178"
    if k in SPEAR:flags+=",G1153"
    if k=="pending":flags+=",G1695,G051"
    if k=="old":flags+=",G1179"
    if k=="legacy":
        party="P101,P102,P103"
        flags=flags.replace("G1801,","")+",G1160=240"
    flags+=",G1187,G1184,G1227=179"if k in LATE else",G1227=177"if k in GUIDE else",G1227=176"
    pos=("M447",74 if k=="east"else 58,18)
    steps=["hold left 1062"if k=="east"else"hold right 1107"]
    if k in ACTIVE:steps+=["until G1179 49300","wait 11785"]
    else:steps+=["wait 1822"]
    name="pearlroad_"
    if k in LOAD:verify(LOAD[k])
    travel(name+k,pos,TRACE,flags,party,steps,save=k in LOAD.values(),
        prior=name+LOAD[k]if k in LOAD else None)
    verify(k)

def verify(k):
    s=check("pearlroad_"+k)
    fields=re.findall(r"^\[NAGA\] reading (.+)$",s,re.M)
    print(k,*fields,sep="\n",flush=True)
    assert len(fields)==3 and all(" E0 M1 A0 "in r for r in fields)
    initial,end=fields[0],fields[-1]
    assert initial.replace(" G"+initial.split(" G")[1].split()[0],"").split(" V")[0]==end.replace(" G"+end.split(" G")[1].split()[0],"").split(" V")[0]
    assert end.endswith(" V0"+str(int(k in GUIDE)))
    if k not in ACTIVE:
        assert initial==end and "[NAGA-ACT]"not in s and "The Naga are waking."not in s
        if k in LOAD:assert "LOADSAVE done" in s
        return
    assert initial.endswith(" V1"+str(int(k in GUIDE)))
    assert initial.split(" G")[1][3]=="0" and end.split(" G")[1][3]=="1"
    assert s.count("The Naga are waking.")==1 and s.count("It lowered its spear for me.")==int(k in SPEAR)
    assert s.count("Snake-folk. Old-old.")==int(k in GUIDE)
    assert s.count("[NAGA-ACT] word588 guide ")==int(k in GUIDE)
    assert "trace658 scales "in s and "trace658 furrow "in s
    assert "[NAGA-ACT] awaken647 hunter "in s and "[NAGA-ACT] slip833 scout "in s
    assert " B240 "in end if k=="legacy"else" B0 "in end
    heights=[float(re.search(r"^\[NAGA-ACT\] bow"+str(n)+r" scout \w+ H[-.\d]+ ([-.\d]+)",s,re.M)[1]) for n in (252,936,1609)]
    assert heights[1]+.009<min(heights[0],heights[2]),heights

class PearlNaga(unittest.TestCase):
    def test_room(self):
        import pearl_road as h
        room=json.loads((PROJ/"data/map.json").read_bytes())["M447"]
        original=h.original(room)
        self.assertEqual([k for k,v in room["event"].items()if v!=original["event"][k]],["#3#"])
        path=h.route(original,"#3#")
        self.assertEqual(path[0]["lvar"],"G1179")
        self.assertEqual(path[3]["reqs"],[h.flag("G1153")])
        self.assertEqual(path[5]["reqs"],[h.flag("G1178"),h.flag("G1187",False)])
        for _ in range(2):
            h.stage({"M447":original})
            self.assertEqual(room,original)
    def test_cues(self):
        import pearl_road as h
        room=json.loads((PROJ/"data/map.json").read_bytes())["M447"]
        path=h.route(room,"#3#")
        self.assertEqual(path[-1],h.beat("end")[0])
        self.assertEqual(path[-2]["cmdblocks"][0][0],h.beat("word")[0])
        self.assertEqual(path[-2]["cmdblocks"][0][-1]["name"],"Stich'Kik")

if __name__=="__main__":
    for case in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(case)
