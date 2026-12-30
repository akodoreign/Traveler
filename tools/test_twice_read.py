"""Both natural endings, both independent Shogen flags, both re-entries."""
from pathlib import Path
import sys,re,json,unittest
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G521,G522,G523,G546,G542,G525,G529,G530,G533,G1227=59"
SHOTS=("past528 past1818 past3207 spread287 spread1764 twice410 twice1137 twice2288 twice2990 twice3825 "
       "says773 answer722 still823 still2325 again529 my_lord536 found709 bow336 bow1416 bow2451 uncle734 imperial1208").split()
MASTER=("full","cut","guest","prior")
ASK=("ask","guest","stop","old")


def engine(k):
    tag="ruler_"+k
    flags=BASE+(",G527=2,G544,G528,G543,G535"if k in ASK else",G527=1,G531")
    if k in MASTER:flags+=",G532"
    if k=="prior":flags+=",G545,G537"
    if k=="old":flags+=",G536,G537"
    at=["warp M514 37 32","wait 2233"]
    steps=["wait 7316",TRACE]+at+["until G537 192780","wait 7662",TRACE,"shot "+tag+"_release",
                                  "warp M903 27.5 22.5","wait 2575"]+at+["wait 3760",TRACE,"wait 612"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",party="",lv="43",
        hidden=True,laptop=True,quiet=True,fast=True,choice="1",extra=[tag,"encinc 0","clock 15.1"],secs=241)
    assert not late
    verify(k)


def verify(k):
    tag="ruler_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k not in ("prior","old")
    hero=k in MASTER
    for phrase in ("He reads them twice.","A very long silence.","Miya Yachiko is posted"):
        assert s.count(phrase)==int(active),phrase
    assert s.count("strategist is rude")==s.count("Got the Strategist's Eye.")==int(active and hero)
    assert "Got the Lacquered Tube."not in s and "his brush."not in s
    rows=re.findall(r"^\[REPORT-TWICE\] (.+)$",s,re.M)
    fields=[l for l in rows if l.startswith("field ")]
    flags=("1101"if k in ASK else"1011")+str(int(hero))
    goal=55 if active else 59
    assert len(fields)==2 and all((" G%s T%d Q0 M1 A0 P0 I%d "%(flags,goal,int(active and hero)))in x for x in fields),fields
    if not active:
        assert rows==fields
        return
    names=SHOTS.copy()
    if not hero:del names[17:21]
    if k=="stop":names[8:]=["cut"]
    if k=="cut":names[19:]=["cut"]
    assert [l.split()[0]for l in rows[:-2]]==names,rows
    for mark,line in zip(names,rows):
        if mark=="cut":
            assert " Q0 M1 A0 P0 "in line
            continue
        solo=mark.startswith(("bow","uncle","imperial"))
        assert (" Q1 M0 A%d P%d I0 "%(1 if solo else 3 if mark.startswith("past")else 2,0 if solo else 4))in line,line
        if solo:assert line.endswith(" Llaugh"),line
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    assert float(rows[0].split(" X")[1].split()[0])-float(rows[2].split(" X")[1].split()[0])>2.
    assert float(rows[3].split(" D")[1].split()[0])<.20 and float(rows[4].split(" D")[1].split()[0])>.34
    if k!="stop":
        frames=[float(l.split(" F")[1].split()[0])for l in rows[5:10]]
        assert frames==sorted(frames)and frames[0]<96<frames[2]<165<frames[-1],frames
    print(tag,len(names),fields[-1],flush=True)


class Return(unittest.TestCase):
    def test_guards(self):
        import twice_read as t
        room=json.loads((PROJ/"data/map.json").read_bytes())["M514"]
        old=t.original(room)
        self.assertEqual(t.body(old,"#15#")[1:14],t.body(old,"#16#")[1:14])
        t.stage({"M514":old})
        t.stage({"M514":old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
