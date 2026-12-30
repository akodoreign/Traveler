"""Listen to the night patrol on returning to the camp."""
from pathlib import Path
import re,sys,json,unittest
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G552,G553,G555,G1227=62"


def engine(k):
    tag="roam_"+k
    flags=BASE+(",G558,G556=3,G584,G1227=63"if k!="early"else"")
    if k=="prior":flags+=",G579,G1227=61"
    at=["warp M274 76 20","wait 3421"]
    steps=["wait 7740",TRACE]+at
    if k not in ("prior","early"):steps+=["until G579 72080"]
    steps+=["wait 15852",TRACE,"shot "+tag+"_release","warp M903 27.5 22.5","wait 2388"]+at+[TRACE,"wait 923"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",party="",lv="42",
        hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 22.4"],secs=144)
    assert not late
    verify(k)


def verify(k):
    tag="roam_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k not in ("prior","early")
    for line in ("eyes glassy","...charge at dawn...","Something in him."):
        assert s.count(line)==int(active),line
    rows=re.findall(r"^\[ROAM\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    expect="G000 O62"if k=="early"else"G110 O61"
    assert len(fields)==2 and all(expect+" Q0 M1 A0 V1 B0"in x for x in fields),fields
    shots="walk566 walk1645 walk3082 charge514 charge1736 charge2860 answer937".split()if active else[]
    if k=="stop":shots[4:]=["cut"]
    assert [x.split()[0]for x in rows[:-2]]==shots,rows
    xs=[]
    for mark,line in zip(shots,rows):
        if mark=="cut":assert " Q0 M1 A0 V1 B0 "in line,line
        else:
            assert " G110 O63 Q1 M0 A2 V0 B1 "in line,line
            xs.append(float(line.split(" X")[1]))
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    if active:assert xs[0]-xs[-1]>3 and all(x>y for x,y in zip(xs,xs[1:])),xs
    print(tag,len(shots),fields[-1],flush=True)


class Patrol(unittest.TestCase):
    def test_page(self):
        import rider_watch as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        fresh=a.original(room)
        self.assertEqual([r["lvar"]for r in fresh["event"]["#14#"]["page"][1]["reqs"]],["G579","G558"])
        self.assertEqual(a.body(fresh)[4:],a.body(room)[8:])
        a.stage({"M274":fresh})
        a.stage({"M274":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
