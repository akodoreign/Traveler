"""Compare the compass gates and exits with the original ship's helm."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest

import playbot
from test_garden_night import OUT, PROJ

BASE = ("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,G316,G319=1,G320,G321,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G346,G347,G352,G354,G355,G356,G357,G358,G361,"
        "G362,G371,G377,G378,G379,G380,G381,G383,G384,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,G396,G399,"
        "G400,G413,G414,G1760,G1761,G1762,G1763,G1764,G1765,G1399=1,G1227=34")
TRACE = "evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def engine(k):
    name="helm_"+k
    flags=BASE+",G401,G402,G403,G415,G1227=219"
    start=("M220",39,21.7)
    choice=""
    steps=["wait 7640",TRACE]
    if k=="manual":
        flags+=",G1244=102,G1256,G1257"
    elif k=="land":
        flags=flags.replace("G1399=1","G1399=5")
        start=("M494",100,74)
        choice="0"
        steps=["hold up 1470","wait 1410","untilmap M228 30000","wait 5510",TRACE]
    elif k in ("west","east","absent","three","four","island"):
        start=("M221",60,16)
        if k=="west":flags=flags.replace(",G392","")
        h={"absent":6,"three":3,"four":4,"island":5}.get(k,1)
        flags=flags.replace("G1399=1","G1399="+str(h))
    else:assert k=="road"
    _,late=playbot._launch(name,*start,steps+["wait 1730",TRACE,"shot "+name+"_finish"],
        vars_=flags,choice=choice,lead="P101",lv="33",hidden=True,laptop=True,
        quiet=True,fast=True,extra=[name,"encinc 0","clock 15.2"],secs=89)
    assert not late
    verify(k)


def verify(k):
    s=(OUT/("helm_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[HELM\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)==2 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    for row in rows:
        h={"absent":6,"three":3,"four":4,"land":5,"island":5}.get(k,1)
        mask="100"if k=="west"else"000"if h>5 else"001"if h==5 else"010"
        assert f"G{mask} A{mask} C{int(k!='west')} H{h} O219 T{102 if k=='manual'else 0} E0" in row
        if k=="manual":
            assert " F210 28.00 10.00 "in row
        elif k not in ("absent","west"):
            assert " F228 41.50 16.50 "in row
            if k=="land":
                assert row.startswith("M228 ") and " D0 "in row and "ARRIVE M228"in s
            elif k=="road":
                assert row.startswith("M220 ") and " D5 "in row
            else:
                assert " X30.00 8.00 "in row


class Berths(unittest.TestCase):
    def test_routes(self):
        import helm_road
        event=json.loads((PROJ/"data/map.json").read_bytes())["M221"]["event"]["#3#"]
        original=deepcopy(event)
        self.assertEqual(event["name"],"*custom-3")
        self.assertFalse(event.get("reqs0"))
        page,=event["page"]
        self.assertFalse(page.get("reqs"))
        chart,=[cmd for cmd in page["cmdblock"][1]["cmdblocks"][0]
                if cmd.get("reqs")==[{"lvar":"G392","op":"==","rvar":True}]]
        marker=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        dests=("M490","M491","M494")

        def row(label):
            text,=[line.strip().split(" = ",1)[1].rstrip(",")for line in marker.splitlines()
                   if line.strip().startswith(label+" = [[")]
            return json.loads(text)

        exits=row("M221")
        self.assertEqual({d for d,*_ in exits},set(dests))
        gates={d:row('["M221>'+d+'"]')for d in dests}
        for d in dests:
            guard={"lvar":"G313","op":"==","rvar":True}
            reqs=helm_road.route(event,d,[guard,{"lvar":"G1399","op":"==","rvar":2}])
            self.assertEqual(reqs[0],guard)
            self.assertEqual(gates[d],[[[r["lvar"],r["op"],r["rvar"]]for r in reqs[1:]]])
        for read in (False,True):
            for berth in range(7):
                def permits(cond):
                    key,op,n=cond
                    a={"G392":read,"G1399":berth}[key]
                    self.assertIn(op,("==","<="))
                    return a==n if op=="=="else a<=n
                true_dest=[]
                for cmd in chart["cmdblocks"][int(not read)]:
                    if not any(r["lvar"]=="G1399"for r in cmd.get("reqs",[])):continue
                    if all(permits([r["lvar"],r["op"],r["rvar"]])for r in cmd["reqs"]):
                        true_dest.extend(c["dest"]["mapid"]for c in cmd["cmdblocks"][0])
                self.assertEqual(true_dest,[]if berth==6 else["M494"if berth==5 else"M491"if read else"M490"])
                self.assertEqual([d for d,x,z,_,_,rs in exits if (x,z)==(30,9)and all(map(permits,rs))],true_dest)
                self.assertEqual([d for d,rs in gates.items()if any(all(map(permits,r))for r in rs)],true_dest)
        self.assertEqual(original,event)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
