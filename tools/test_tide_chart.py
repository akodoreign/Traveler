"""A fresh chart with or without Rensei, then the repeat page and a legacy visit."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G346"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS="offer410 offer1890 accept442 accept1673 accept2591 remember775 hours824 hours2332".split()


def engine(k):
    tag="chart_"+k
    assert k in {"harbour","reserve","rear","stop","prior"}
    flags=BASE+(",G363" if k=="prior"else "")
    if k=="reserve":flags+=",G1160=2"
    lead="P104" if k in ("reserve","rear") else "P101"
    steps=["wait 7624","face 116 23","wait 841",TRACE]
    if k!="prior":steps+=["hold z 78","until G363 48000","wait 1120",TRACE,"face 116 23","wait 691"]
    steps+=["hold z 68","wait 9988",TRACE,"shot "+tag+"_end","wait 610"]
    _,late=playbot._launch(tag,"M210",116,21,steps,vars_=flags,lead=lead,party="P101" if k=="rear" else "",
        lv="59",hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 9.2"],secs=122)
    assert not late
    verify(k)


def verify(k):
    tag="chart_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s
    assert s.count("[TIDE-BEFORE] 65.00 65.00 I0 G0")==int(k!="prior")
    assert s.count("Got a Tide Chart.")==int(k!="prior")
    assert s.count("Take a chart, Kakita-sama")==int(k not in ("prior","reserve"))
    assert s.count("Here, take a chart and keep your feet dry.")==int(k=="reserve")
    assert s.count("Low tide at dawn and dusk.")==s.count("On the chart: low water")==1
    rows=[l.split("[TIDE] ")[1]for l in s.splitlines()if "[TIDE] "in l]
    poses=[l for l in rows if not l.startswith(("read ","stop "))]
    expected=SHOTS[5:] if k=="prior" else SHOTS[:3]+SHOTS[5:] if k=="stop" else SHOTS
    assert [l.split()[0] for l in poses]==expected,rows
    reader="trav_haruki" if k=="reserve" else "trav_rensei"
    for label,l in zip(expected,poses):
        assert " M0 U1 P1 "in l and reader+" side_merchant W0 S1.0000"in l,l
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    check=[l for l in rows if l.startswith("read ")]
    assert len(check)==(2 if k=="prior"else 3),check
    assert all(" M1 U0 P0 " in l and l.split("side_merchant")[-1]==check[0].split("side_merchant")[-1]
               for l in check),check
    assert all((" I0 " if k=="prior" else " I1 ")in l for l in check[1:])
    assert len([l for l in rows if l.startswith("stop ") and " M1 U0 P0 I1 "in l])==int(k=="stop")
    print(tag,len(expected),"poses",check[-1],flush=True)


class Chart(unittest.TestCase):
    def test_pages(self):
        import tide_chart as t
        room=json.loads((PROJ/"data/map.json").read_bytes())["M210"]
        old=t.original(room)
        a,b,c=t.pages(old)
        self.assertEqual(a['cmdblock'][1:],c['cmdblock'][1:])
        self.assertEqual(a['cmdblock'][1]['itemid'],'I143')
        self.assertEqual([p['trigger']for p in (a,b,c)],[2,2,2])
        self.assertEqual(c['reqs'],[dict(lvar='G363',op='==',rvar=False),dict(lvar='G1321',op='==',rvar=False)])
        self.assertEqual(b['reqs'],[dict(lvar='G363',op='==',rvar=True)])
        t.stage({'M210':old})
        self.assertEqual(old,room)
        t.stage({'M210':old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
