"""All four menus, the original eight arms and both kinds of Rensei membership."""
import json,re,sys,unittest
from pathlib import Path
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G552,G553,G1227=62"
ROWS={"both":(1,1,1),"both_a":(1,1,2),"both_s":(1,1,3),"loan":(1,0,1),"loan_s":(1,0,3),
      "cell":(0,1,2),"cell_s":(0,1,3),"alone":(0,0,3),"permanent":(1,0,1),"wake":(1,1,1),
      "stop":(1,1,3),"prior":(1,1,3),"early":(0,0,0)}


def engine(k):
    tag="post_"+k
    crane,scout,route=ROWS[k]
    flags=BASE
    if crane:flags+=",G1235"
    if scout:flags+=",G505=1"
    if k!="early":flags+=",G555"
    if k=="prior":flags+=",G584,G558,G556=3,G1227=63"
    arm=([1]*crane+[2]*scout+[3]).index(route)if route else 0
    at=["warp M275 54 21","wait 2662"]
    steps=["wait 7465",TRACE]+at
    if route:steps+=["until G558 161223"]
    steps+=["wait 6272",TRACE,"shot "+tag+"_release","warp M903 27.5 22.5","wait 2404"]+at+["wait 1749",TRACE,"wait 696"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
        party="P101"if k=="permanent"else"",choice=str(arm),lv="42",hidden=True,laptop=True,
        quiet=True,fast=True,extra=[tag,"encinc 0","clock 21.4"],secs=219)
    assert not late
    verify(k)


def verify(k):
    tag="post_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    crane,scout,route=ROWS[k]
    active=k not in ("prior","early")
    loan=active and crane and k!="permanent"
    for text,count in (("The riverbank at night.",active),("sitting on the truce post",crane and active),
            ("joins as a guest for the night",loan),("wades into the dark",route==1),
            ("Atsuko steps out of the reeds",route==2),("hands her his own white",route==3 and active),
            ("At dawn Shizue crosses",route==3 and active)):
        assert s.count(text)==int(count),text
    rows=re.findall(r"^\[POST\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    expect="G111 W%d O63"%route if route else "G000 W0 O62"
    guest=int(loan and route!=1)
    member=guest+int(k=="permanent")
    assert len(fields)==2 and all(expect+" Q0 M1 A0 P0 "in x and " L0 F0 B%d I%d "%(guest,member)in x for x in fields),fields
    if route:assert all(" V000 "in x for x in fields)
    if not active:
        assert rows==fields
        return
    names=["fires1128"]+(["seat889","crane769"]if crane else [])+["who823"]
    names+={1:"road746 wade523 wade2756 wade4978",2:"reeds434 reeds2086 asked742",
            3:"fan125 fan2157 fan4520 come839 pledge1555"}[route].split()
    if k in ("stop","wake"):names[names.index("fan2157"if k=="stop"else"wade2756")+1:]=["cut"]
    shots=rows[:-2]
    assert [x.split()[0]for x in shots]==names,shots
    for mark,line in zip(names,shots):
        if mark=="cut":
            assert " Q0 M1 A0 P0 "in line and " L0 F0 "in line,line
            continue
        assert " G101 "in line and " O62 Q1 M0 "in line and " V000 "in line,line
        if mark.startswith(("seat","crane")):assert " A2 P3 "in line
        if mark.startswith("wade"):assert " A1 P5 "in line and " L2 F0 "in line
        if mark.startswith(("fan","come","pledge")):assert " A2 P4 "in line and " L0 F1 "in line
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    if route==1 and k!="wake":
        assert float(shots[-3].split(" Z")[1].split()[0])-float(shots[-1].split(" Z")[1].split()[0])>4.
    if route==3 and k!="stop":
        assert float(shots[-5].split(" X")[1].split()[0])-float(shots[-3].split(" X")[1].split()[0])>.18
    print(tag,len(names),fields[-1],flush=True)


class Ford(unittest.TestCase):
    def test_all(self):
        import truce_post as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M275"]
        fresh=a.original(room)
        self.assertEqual([r[0]["rvar"]for r in a.routes(a.body(fresh)[4])],[1,2,3,1,3,2,3,3])
        a.stage({"M275":fresh})
        a.stage({"M275":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
