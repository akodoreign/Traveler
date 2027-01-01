"""Watch Hoshi, the march and the full meeting on older roads."""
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
INN={"hoshi","early","briefed","awake","friends"}
MARCH={"sunrise","divided","linked","mixed"}
LEGACY={"ordinary","roads","legacy","ember","cart"}
IDLE={"early","briefed","returned","awake","repeated","east"}
LOAD={"awake":"hoshi","linked":"hoshi","repeated":"roads","east":"sunrise"}
SAVE_AT=set(LOAD.values())
EVERY="G1678,G1669,G1660,G570,G1730,G963,G936"
FULL="P101,P102,P103,P104,P105,P106,P107"
JOIN="0P1001P1012P1023P1034P1045P1056P1067P107"


def engine(k):
    assert k in INN|MARCH|LEGACY|IDLE
    tag="reunion_"+k
    flags="G060=12,G1800"
    party=""
    args=[tag,"encinc 0","clock 13.0"]
    paths=["wait 6480",TRACE]
    if k=="early":flags="G060=12"
    if k=="friends":flags+=",G608";party="P132"
    if k in MARCH|{"briefed","returned"}:
        flags+=",G1801,G1363"
        party=FULL
    if k in ("legacy","divided"):
        flags+=",G1160=240"
        party="P101,P102,P103"
    if k=="mixed":flags+=",G608";party="P101,P132"
    if k=="roads":flags+=","+EVERY+",G608";party="P132"
    if k=="ember":flags+=",G936,G963,G1730"
    if k=="cart":flags+=",G1669,G1660,G570,G1678"
    if k=="returned":flags+=",G1162,G1227=174"
    slot=None
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    if k in LOAD:
        verify(LOAD[k])
        raw=(OUT/("reunion_"+LOAD[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        party=""
        paths=["untilmap "+("M120"if LOAD[k]=="hoshi"else"M444")+" 64400","wait 5237",TRACE]
    if k not in LOAD or k=="linked":
        mid="M120"if k in INN else"M444"
        paths+=["warp "+("M120 21 12"if mid=="M120"else"M444 31 19"),"untilmap "+mid+" 64110"]
    if k in MARCH|LEGACY:
        paths+=["until G1162 63900","wait 3836","wait 20821" if k in LEGACY else "wait 2204"]
    elif k in ("hoshi","friends"):paths+=["until G1801 63480","wait 9620"]
    else:paths+=["wait 6800"]
    paths+=[TRACE,"wait 2272",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:
        args+=["wicketsave "+file.as_posix()+" 1"]
        paths+=[SAVE,"wait 902"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,"M903",17,11,paths,vars_=flags,lead="P100",party=party,lv="58",
                hidden=True,laptop=True,quiet=True,fast=True,choice="",extra=args,secs=234)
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
    s=(OUT/("reunion_"+k)/"log.txt").read_text(errors="replace")
    data=re.findall(r"^\[REUNION\] read (.+)$",s,re.M)
    print(k,*data,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    mid="M120"if k in INN else"M444"
    assert len(data)>=2 and all(d.startswith(mid+" ") and d.endswith(" E0 M1 U0 A0")for d in data[-2:]),data
    team="0P1001P1012P1023P103" if k=="divided"else "0P1001P1012P132"if k=="mixed"else "0P100"if k=="early"else JOIN
    expected=(str(int(k!="early"))+str(int(k not in LEGACY|{"early","repeated"}))+
              str(int(k not in INN))+str(int(k!="early"))+str(int(k in ("friends","mixed")))+"0")
    for d in data[-2:]:
        assert " "+team+" B"+("240"if k=="divided"else"0")+" G"+expected+" "in d,d
        if mid=="M444":assert " O174 "in d
    assert "two parties of four." not in s
    assert s.count("All eight travelers have joined forces.")==int(k in LEGACY|{"hoshi","friends"})
    for text,shown in [("You came. All eight of you.",k in {"hoshi","friends"}),
                      ("where to begin.",k in {"hoshi","friends"}),
                      ("The travelers reach the shrine road together.",k in MARCH),
                      ("eight figures arrive from eight directions",k in LEGACY),
                      ("Nobody sent me. I followed smoke.",k in LEGACY),
                      ("I was delivering.",k in LEGACY),("It's usually me.",k=="roads"),
                      ("about the jade",k in ("roads","cart")),("have the cup?",k in ("roads","cart")),
                      ("same wrist!",k in ("roads","ember")),("Your notebook looks lighter.",k in ("roads","ember")),
                      ("east across the plain.",k in MARCH|LEGACY)]:
        assert s.count(text)==int(shown),(text,s.count(text))
    images=re.findall(r"^\[REUNION-ACT\] (\w+) (\w+) (\w+) ",s,re.M)
    if k in IDLE:
        assert not images
        return
    eight={"P"+str(n)for n in range(100,108)}
    names=eight.copy()
    if k in INN:names.add("P132")
    if k=="mixed":names={"P100","P101","P132"}
    if k=="divided":names={"P100","P101","P102","P103"}
    if k=="roads":names.add("P132")
    if k in INN:tags=["gather1227","natsuko512","roads1070","ink573","return556"]
    elif k in MARCH:tags=["march394","march1397"]
    else:
        tags=["meet386","meet1877","circle614","map689","stone487","book389","cart493","together527","extra496"]
        if k in ("roads","ember"):tags+=["archive524","page561","cakes606"]
        if k in ("roads","cart"):tags+=["eyes515","jade494","cup576","points565"]
        if k=="roads":tags+=["ninth472"]
    for tag in tags:
        actors=[n for shot,n,_ in images if shot==tag]
        assert set(actors)==names and len(actors)==len(names),(tag,actors)
    if k in LEGACY:
        pts={tag:{n:(float(x),float(z))for shot,n,x,z in re.findall(
            r"^\[REUNION-ACT\] (\w+) (\w+) \w+ H(-?[\d.]+) [\d.]+ (-?[\d.]+)",s,re.M)if shot==tag}
             for tag in ("meet386","meet1877")}
        for n in eight:
            x,z=pts["meet386"][n]
            a,b=pts["meet1877"][n]
            assert (x-a)**2+(z-b)**2>.331,(n,x,z,a,b)

class EightRoads(unittest.TestCase):
    def test_authored(self):
        import roads_together as q
        db=json.loads((PROJ/"data/map.json").read_bytes())
        import forest_march
        db["M444"]=forest_march.original(db["M444"],"M444")
        for mid,ev in [("M120","#500#"),("M444","#3#")]:
            events=db[mid]["event"]
            raw=q.original(events,mid)
            self.assertEqual([k for k in raw if raw[k]!=events[k]],[ev])
            again={mid:{"event":deepcopy(raw)}}
            for _ in range(2):
                q.stage(again)
                self.assertEqual(again[mid]["event"],events)
            rows=q.block(raw,mid)
            if mid=="M120":
                self.assertEqual([rows[0]["lvar"],rows[1]["code"]],["G1801","::Rokugan.fJoinAll();"])
                self.assertEqual(len(rows),9)
            else:
                self.assertEqual(rows[0]["lvar"],"G1162")
                fresh,old=rows[1]["cmdblocks"]
                self.assertEqual(len(fresh),3)
                self.assertEqual([e["reqs"]for e in old[13:20]],[[q.flag(v)]for v in q.OWN])
                self.assertEqual(old[20]["code"],"::Rokugan.fJoinAll();")
                self.assertEqual(old[25]["reqs"],[q.flag("G608")])
                self.assertEqual(old[26]["lvar"],"G1162")
                for path in (fresh,old):
                    self.assertEqual((path[-1]["lvar"],path[-1]["rvar"]),("G1227",174))

    def test_generated(self):
        import gen_maps as g
        import roads_together as q
        raw=g.thunder_plain_road()[1].ev
        edit=deepcopy(raw)
        for _ in range(2):
            q.stage({"M444":{"event":edit}})
            self.assertEqual(q.original(edit,"M444"),raw)

    def test_masks(self):
        import roads_together as q
        raw=json.loads((PROJ/"data/map.json").read_bytes())["M444"]["event"]
        def visit(entries,f):
            out=[]
            for e in entries:
                if e["cmd"]=="cmd_if":
                    n=next((g for g in f if e["reqs"]==[q.flag(g)]),None)
                    if e["reqs"]==[q.flag("G1160",0)]:
                        n="all"
                    self.assertIsNotNone(n)
                    blocks=e["cmdblocks"]
                    if f[n]:out+=visit(blocks[0],f)
                    elif len(blocks)>1:out+=visit(blocks[1],f)
                else:out.append(e)
            return out
        for n in range(1024):
            keys=q.OWN+["G608","G1801"]
            f={key:bool(n&(1<<i))for i,key in enumerate(keys)}
            f["all"]=bool(n&512)
            events=visit(q.block(raw,"M444"),f)
            self.assertEqual(sum(e.get("code")=="::Rokugan.fJoinAll();"for e in events),int(not f["G1801"]))
            self.assertEqual(sum(e==q.beat("end")[0]for e in events),1)
            self.assertEqual(sum(e==q.beat("march")[0]for e in events),int(f["G1801"]))
            for key,name in zip(keys,("eyes","jade","cup","points","archive","page","cakes","ninth")):
                self.assertEqual(sum(e==q.beat(name)[0]for e in events),int(f[key]and not f["G1801"]))


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
