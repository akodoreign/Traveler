"""Sayo and Jinnai, at the western entrance, before the defenses."""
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
LOAD={"awake":"gate","teams":"split","return":"rest"}
SAVE_AT=set(LOAD.values())
IDLE={"early","finished","awake","teams","return","departed"}
SPLIT={"split","older","teams","shelter"}
WALK={"walk","older"}
REST={"rest","shelter"}
ALL={"gate","fallen","last"}|IDLE|SPLIT|WALK|REST
JOIN="0P1001P1012P1023P1034P1045P1056P1067P107"


def engine(k):
    assert k in ALL
    tag="west_"+k
    ready="G060=12,G1800,G1801,G1363,G1162,G1227=174"
    flags=ready
    party="P101,P102,P103,P104,P105,P106,P107"
    if k in SPLIT:flags+=",G1160=240";party="P101,P102,P103"
    if k in ("fallen","older","shelter"):flags=flags.replace("G1801,","")
    if k=="early":flags=flags.replace("G1162,","")
    if k in ("finished","departed"):
        flags+=",G1079,G1172,G232=15,G1227=175"
        if k=="departed":flags+=",G1173,G1163,G1174"
    if k=="last":flags+=",G1171,G293=71,G294=3"
    args=[tag,"encinc 0","clock 13.0"]
    loc=("M903",17,11)
    paths=["wait 6824",TRACE]
    answer="0,1"if k in REST else"1"
    slot=None
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    if k in LOAD:
        verify(LOAD[k])
        raw=(OUT/("west_"+LOAD[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,LOAD[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        args=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        party=""
        paths=["untilmap M445 57110","wait 9274"]
    elif k in WALK:
        loc=("M444",185.,26.)
        paths+=["wait 3354","face 190 26","hold right 1540","untilmap M445 55300","wait 5384","hold right 654"]
    else:paths+=["warp M445 32 19","untilmap M445 64000"]
    if k not in IDLE:
        paths+=["until G1079 68000","wait 9612"]
    paths+=["wait 2405",TRACE,"shot "+tag+"_outside","hold right 596","wait 1173",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:
        args+=["wicketsave "+file.as_posix()+" 1"]
        paths+=[SAVE,"wait 919"]

    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,paths,vars_=flags,lead="P100",party=party,lv="58",
                hidden=True,laptop=True,quiet=True,fast=True,choice=answer,extra=args,secs=234)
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
    s=(OUT/("west_"+k)/"log.txt").read_text(errors="replace")
    data=re.findall(r"^\[WEST\] read (.+)$",s,re.M)
    print(k,*data,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert len(data)>=2
    for row in data[-2:]:
        assert " E0 M1 U0 A0 L4 "in row,row
        assert row.startswith("M445 "+(JOIN[:20]+" B240 " if k in SPLIT else JOIN+" B0 ")),row
        g=re.search(r" G(\d+) ",row)[1]
        assert g[1:4]==("000"if k=="early"else"111")
        assert g[4:]==("11"if k=="departed"else"00")
        if k!="early":assert " O175 J15 "in row
    assert float(data[-1].split()[-2])>float(data[-2].split()[-2])+.27
    for line in ["a stockade of black timber","his ribs still bandaged","Wave-girl. You brought friends.",
                 "You said the thunder monks","We're about to find out.","Seven travelers and a ronin.",
                 "Jinnai will answer your call in battle"]:
        assert s.count(line)==int(k not in IDLE),(k,line)
    assert s.count("HP and MP restored.")==int(k in REST)
    assert s.count("Hold it for seven waves.")==int(k not in IDLE|SPLIT)
    assert s.count("the parties change places at the gate after each.")==int(k in SPLIT-IDLE)
    actors=re.findall(r"^\[WEST-ACT\] (\w+) (\w+) (\w+) ",s,re.M)
    if k in IDLE:
        assert not actors
        return
    assert "[WEST-CAST]" in s and not re.search(r"\[WEST-CAST\] \w+ extras[1-9]",s)
    for tag in ["walls484","lift1012","wavegirl929","sayo752","jinnai507","abbot813"]:
        cast=[(n,b)for t,n,b in actors if t==tag]
        assert len(cast)==10 and len(set(cast))==10,(tag,cast)
        for actor in [("jinnai","side_jinnai"),("abbot","side_abbot"),("P107","trav_sayo")]:
            assert actor in cast,(tag,actor,cast)
        assert f"[WEST] {tag} M445 " in s
        assert re.search(r"\[WEST\] "+tag+r" M445 .* M0 U1 A11 L4 ",s),tag


class WestGate(unittest.TestCase):
    def test_authored(self):
        import shrine_welcome as q
        db=json.loads((PROJ/"data/map.json").read_bytes())
        events=db["M445"]["event"]
        raw=q.original(events)
        self.assertEqual([k for k in raw if raw[k]!=events[k]],["#2#"])
        first=q.gate(events)
        prior=q.gate(raw)
        self.assertEqual(prior[0]["lvar"],"G1172")
        self.assertEqual(prior[7]["lvar"],"G1079")
        self.assertEqual(prior[8]["rvar"],15)
        self.assertEqual(prior[10]["lvar"],"G1172")
        self.assertEqual(prior[-1]["text0"],"Rest and save.")
        self.assertEqual(prior[-1]["text1"],"Not now.")
        self.assertEqual(first[-len(prior[7:]):],prior[7:])
        self.assertEqual(first[-len(prior[7:])-1],q.beat("end")[0])
        self.assertEqual([raw[f"#{i}#"]["mdlid"]for i in (3,4,9,10)],["EP1157","EP326"]*2)
        check={"M445":{"event":deepcopy(raw)}}
        for _ in range(2):
            q.stage(check)
            self.assertEqual(check["M445"]["event"],events)

    def test_generated(self):
        import gen_maps as g
        import shrine_welcome as q
        raw=g.osano_wo_shrine()[1].ev
        check={"M445":{"event":deepcopy(raw)}}
        for _ in range(2):
            q.stage(check)
            self.assertEqual(q.original(check["M445"]["event"]),raw)
        self.assertEqual(g.osano_wo_shrine()[1].ev,raw)

    def test_coverage(self):
        # Sweep the moving timber along its hinge. The fixed straps continue
        # into the existing posts. The opening itself is left walkable.
        from math import pi,sin,cos
        for i in range(151):
            angle=i*pi/300
            for side in (-1,1):
                for dx in (-.069,.069):
                    for z in (.004,1.433):
                        x=15.25+dx*cos(angle)-z*sin(angle)
                        nz=9.5+side*(1.44-z*cos(angle)-dx*sin(angle))
                        self.assertLess(x,15.32)
                        self.assertLessEqual(abs(nz-9.5),1.51)
                        if i==150:self.assertGreater(abs(nz-9.5),1.36)
        self.assertLess(2.036+2.34,4.43)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
