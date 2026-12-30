"""Play the first wave, observe its witnesses, then load the same team."""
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
LOAD={"next":"truce","second":"divided","return":"all","clear":"review"}
SAVE_AT=set(LOAD.values())
PICKS={"review","trade","wait","next","second","clear"}
OLD={"legacy","divided","trade","second"}
FIRE={"all","legacy","divided","truce","notebook","cup","plain","letters","old","full","city","lost","return"}
ALL=FIRE|PICKS
PARTY="0P1001P1012P1023P1034P1045P1056P1067P107"


def engine(k):
    assert k in ALL
    tag="watch_"+k
    flags="G060=12,G1800,G1801,G1363,G1162,G1172,G1079,G232=15,G1227=175"
    if k in {"legacy","old"}:flags=flags.replace("G1801,","")
    if k not in ("plain","cup","notebook","letters"):flags+=",G570,G571,G600"
    if k not in ("plain","truce","notebook","city"):flags+=",G1660,G362,G385,G434"
    if k not in ("plain","cup","truce","full"):flags+=",G949,G963"
    party="P101,P102,P103,P104,P105,P106,P107"
    if k in OLD:flags+=",G1160=240";party="P101,P102,P103"
    args=[tag,"encinc 0","clock 17.75"]
    loc=("M445",115,21)
    paths=["wait 12120"]
    answer="2"if k in ("wait","next","second","clear","return")else"1,2"if k=="trade"else"1"if k=="review"else"0"
    slot=None
    file=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".bin")
    if k in LOAD:
        verify(LOAD[k])
        raw=(OUT/("watch_"+LOAD[k])/"state.bin").read_bytes()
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
        if k in FIRE-{"return"}:paths+=["until G1163 223000","wait 6323"]
        paths+=[TRACE,"wait 1377",TRACE,"shot "+tag+"_end"]
    if k in SAVE_AT:
        args+=["wicketsave "+file.as_posix()+" 1"]
        paths+=[SAVE,"wait 919"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*loc,paths,vars_=flags,lead="P100",party=party,lv="1"if k=="lost"else"64",
                hidden=True,laptop=True,quiet=True,fast=True,choice=answer,extra=args,secs=343)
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
    s=(OUT/("watch_"+k)/"log.txt").read_text(errors="replace")
    data=re.findall(r"^\[WATCH\] read (.+)$",s,re.M)
    print(k,*data,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",s)
    if k in LOAD:assert "LOADSAVE done" in s
    assert len(data)>=1 and data[0].startswith("M445 D17 "),data
    assert " O175 J15 E0 M1 U0 A0"in data[0]
    split=k in OLD
    active=k in FIRE-{"return"}
    if k=="lost":
        assert "DEFEATED"in s and "ARRIVE M000"in s
        assert "The parties change places"not in s and "Trade travelers at the gate"not in s
    else:
        assert len(data)==3 and all(" E0 M1 U0 A0"in r for r in data)
        d=data[-1]
        assert " O175 "in d
        g=re.search(r" G(\d+) ",d)[1]
        assert g[3:7]==("1100"if active or k in ("next","second","return") else "0000")
        if split:
            if active or k=="second":
                assert "0P1041P1052P1063P107 0P1001P1012P1023P103 B15 " in d,d
            else:assert PARTY[:20]+" 0P1041P1052P1063P107 B240 "in d
        else:assert PARTY+" - B0 "in d
    assert s.count("Trade travelers at the gate before the next wave.")==int(active and split and k!="lost")
    assert s.count("ARRIVE M898")==int(active)
    assert "replaceTemplate failure" not in s
    if not active:
        assert "[WATCH-ACT]"not in s and "[WATCH-FOE]"not in s
        return
    bits=re.search(r" G(\d+) ",data[0])[1]
    for flag,text in [(7,"Lion spears, Crane bows"),(7,"It's been lied on so long"),(8,"She blows on it, slowly"),
                      (8,"You're still very strange"),(9,"counts arrows into his notebook"),(9,"at the bucket.")]:
        assert s.count(text)==int(bits[flag]),text
    assert s.count("The first wave's always goblins")==1
    def contact(tag,*items):
        for n in items:
            assert re.search(r"\[WATCH-(?:PROP|ACT)\] "+tag+" "+n+" ",s),(tag,n)
    for tag in ("drums461","drums1106"):
        assert set(re.findall(r"\[WATCH-FOE\] "+tag+r" (\d) ",s))==set("0123")
    contact("tradition441","P100")
    if bits[7]=="1":
        contact("truce765","allies")
        contact("crate1081","P104","P103","lid","seat","stone")
        contact("flat403","lid","stone")
    if bits[8]=="1":
        contact("walk394","monk","P100","P101")
        contact("corner1067","cup","scrap")
        contact("kettle814","stream","cup","kettle")
        for n,t in enumerate([437,1247,2079],1):
            assert re.search(r"\[WATCH-PROP\] blow"+str(t)+r" steam .* B"+str(n),s),(t,n)
        contact("drink788","cup")
    if bits[9]=="1":contact("nod611","P102","P105","book","quiver","carry")


class FirstWatch(unittest.TestCase):
    def test_authored(self):
        import stockade_dusk as q
        db=json.loads((PROJ/"data/map.json").read_bytes())
        events=db["M445"]["event"]
        raw=q.original(events)
        self.assertEqual([k for k in raw if raw[k]!=events[k]],["#17#"])
        nextgate=q.starts(events)
        prior=q.starts(raw)
        self.assertEqual(prior[0]["lvar"],"G1173")
        self.assertEqual([p["reqs"]for p in prior[1:5]],[[q.flag(k)]for k in ("G570","G1660","G949","G570")])
        self.assertEqual(prior[7]["gid"],154)
        self.assertEqual(prior[8]["lvar"],"G1163")
        tail=prior[9]
        if "cmdblocks" in tail:
            self.assertEqual(tail["reqs"],[q.flag("G1160",0)])
            self.assertEqual(tail["cmdblocks"][0],[])
            tail=tail["cmdblocks"][1][0]
        self.assertEqual(tail["code"],"::Rokugan.fSwapAll();")
        self.assertEqual(nextgate[11],q.beat("end")[0])
        self.assertEqual(prior[7:],nextgate[12:])
        self.assertEqual(len(prior[2]["cmdblocks"][0]),11)
        check={"M445":{"event":deepcopy(raw)}}
        for _ in range(2):
            q.stage(check)
            self.assertEqual(check["M445"]["event"],events)

    def test_generated(self):
        import gen_maps as g,stockade_dusk as q
        raw=g.osano_wo_shrine()[1].ev
        edit=deepcopy(raw)
        for _ in range(2):
            q.stage({"M445":{"event":edit}})
            self.assertEqual(q.original(edit),raw)

    def test_bits(self):
        import stockade_dusk as q
        rows=q.starts(json.loads((PROJ/"data/map.json").read_bytes())["M445"]["event"])
        for mode in range(8):
            chosen={n for i,n in enumerate(("G570","G1660","G949"))if mode&(1<<i)}
            phases=[]
            for item in rows[1:5]:
                if item["reqs"][0] in [q.flag(k)for k in chosen]:
                    phases.extend(x["code"]for x in item["cmdblocks"][0]if x.get("code","").startswith(q.CALL))
            expected=[q.beat(tag)[0]["code"]for n,visits in q.VISITS if n in chosen for tag,_ in visits]
            self.assertEqual(phases,expected)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
