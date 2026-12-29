"""The reading stays open after the play. Its marker yields to later goals."""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest

import playbot
from test_garden_night import OUT, PROJ

BASE=("G060=12,G300,G301,G302,G303,G332,G333,G334,G335,G321,G346,G347,G352,G358,"
      "G361,G362,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,G396,G399,G400,"
      "G401,G402,G403,G414,G415,G417,G418,G419,G420,G422,G423,G425,G607")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
NIGHTS={"walk":239,"read":239,"fight":237,"signed":237,"tracked":237,"incense":237}


def engine(k):
    name="bookmark_"+k
    slot=None
    args=[name,"encinc 0"]
    start=("M507",76,43.22)
    steps=["wait 7260",TRACE]
    flags=BASE
    choice=""
    if k in ("first","later"):
        start=("M233",34,17.58)
        flags+=",G1227=234"if k=="first"else",G426,G1227=239"
        choice="1"
        steps+=["face 34 19","wait 820",TRACE,"hold z 74","until G424 22800","wait 5900",TRACE]
    elif k in NIGHTS:
        flags+=",G426,G1227="+str(NIGHTS[k])
        if NIGHTS[k]==237:flags+=",G1646,G440,G428,G437"
        if k in ("read","signed"):flags+=",G424"
        if k=="tracked":flags+=",G1244=102,G1256,G1257,G1399=2"
        if k=="incense":flags+=",G1244=210,G1451,G1409,G1410"
    elif k=="legacy":
        raw=(OUT/"scarlet_earlier"/"pause.bin").read_bytes()
        assert sha256(raw).hexdigest()=="59e5151b708be16013367d848fac92a875d54257c8edd10a54f8686e7833d96c"
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        flags="G000"
        start=("M903",17,11)
        steps[:0]=["untilmap M507 40000","wait 1860"]
        with slot.open("xb")as f:f.write(raw)
    else:raise ValueError(k)
    if not slot:args+=["clock 15.2","item I147x1"]
    try:
        _,late=playbot._launch(name,*start,steps+["wait 1110",TRACE,"shot "+name+"_finish"],vars_=flags,
             choice=choice,lead="P101",lv="33",hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=118)
        assert not late
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("bookmark_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[BOOKMARK\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" S0 I1 E0" in r for r in rows)
    def end(*words):
        for w in words:assert w in rows[-1],(w,rows[-1])
    if k in ("first","later"):
        assert s.count("The third lectern, behind shelf nine.")==1
        assert " D6 " in rows[1] and " G11" in rows[-1]
    if k=="first":
        assert " F233 17.00 9.50 " in rows[0]
        end(" G1100 O235 T0 ")
    elif k=="incense":
        end(" G1011 O237 T210 "," F508 37.00 11.00 ")
    elif k=="tracked":
        end(" G1011 O237 T102 "," F210 28.00 10.00 ")
    else:
        if k=="legacy":
            assert "LOADSAVE done" in s and s.count("Objective: rest in your room in the guest pavilion.")==1
            assert "He has never once written that to me." not in s
        n=NIGHTS.get(k,237 if k=="legacy"else 239)
        end(" F917 9.00 7.50 R550 ",f" G1{int(k in ('signed','read','later'))}1{int(n==237)} O{n} T0 ")
        if k=="later":assert " G1010 O239 " in rows[0]and" F917 " in rows[0]
        assert all(" F233 " not in x for x in rows)


class ThirdLectern(unittest.TestCase):
    def test_optional(self):
        events=json.loads((PROJ/"data/map.json").read_bytes())["M233"]["event"]
        e=events["#6#"]
        self.assertEqual([(t["lvar"],t["rvar"])for t in e["page"][1]["reqs"]],[("G420",True),("G424",False)])
        self.assertEqual(e["page"][1]["trigger"],1)
        marker=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertEqual(marker.count('["M233", 17.0, 9.5, [["G424", "==", false], ["G420", "==", true], ["G426", "==", false]]]'),1)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
