"""A first visit at dusk, two blocked visits, an interruption, and a return."""
from pathlib import Path
import re,sys,json,unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G1227=189,G1228=41"


def engine(k):
    tag="wax_"+k
    flags=BASE+(",G547"if k!="early"else"")
    if k=="prior":flags+=",G581,G551,G1227=60"
    at=["warp M274 76 20","wait 3410"]
    steps=["wait 7853",TRACE]+at
    if k not in ("prior","early"):steps+=["until G551 88123"]
    steps+=["wait 5194",TRACE,"shot "+tag+"_release","warp M903 27.5 22.5","wait 2388"]+at+[TRACE,"wait 923"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
        party="P130"if k=="uncle"else"",lv="42",hidden=True,laptop=True,quiet=True,
        fast=True,extra=[tag,"encinc 0","clock 19.4"],secs=144)
    assert not late
    verify(k)


def verify(k):
    tag="wax_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k not in ("prior","early")
    for text in ("fishwife","The wax was lifted","Who carried the Crane"):
        assert s.count(text)==int(active),text
    rows=re.findall(r"^\[WAX\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    expect="G0000 O189"if k=="early"else"G1110 O60"
    assert len(fields)==2 and all(expect+" Q0 M1 A0 P0 "in x for x in fields),fields
    if not active:
        assert rows==fields
        return
    names="opened669 wife946 pass766 pass1699 pass2883 pass3833 wax865 answer675".split()
    if k=="stop":names[4:]=["cut"]
    assert [x.split()[0]for x in rows[:-2]]==names,rows
    for mark,line in zip(names,rows):
        if mark=="cut":assert " Q0 M1 A0 P0 "in line
        else:
            assert " G1100 O189 Q1 M0 A2 P1 "in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    assert abs(float(rows[0].split(" Z")[1])-10.604)<.001
    assert abs(float(rows[3].split(" Z")[1])-10.503)<.001
    if k!="stop":assert abs(float(rows[6].split(" Z")[1])-10.408)<.001
    print(tag,len(names),fields[-1],flush=True)


class Apology(unittest.TestCase):
    def test_page(self):
        import wax_reading as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        fresh=a.original(room)
        self.assertEqual(a.body(fresh)[4:],a.body(room)[10:])
        a.stage({"M274":fresh})
        a.stage({"M274":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
