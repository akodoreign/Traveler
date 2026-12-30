"""Short audience on the other side of the ridge. No extra test, tea or travel."""
import sys,json,re,unittest
from pathlib import Path
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE=("G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G521,G522,"
      "G523,G546,G542,G544,G525,G527=2,G528,G529,G530,G1227=54")


def engine(k):
    tag="karo_"+k
    flags=BASE
    if k=="prior":flags+=",G533,G535,G543"
    at=["warp M270 88 24","wait 2082"]
    steps=["wait 7168",TRACE]+at
    if k!="prior":
        steps+=["until G535 189011"]
        if k=="home":steps+=["untilmap M514","until G537 150000"]
        steps+=["wait 6502",TRACE,"warp M903 27.5 22.5","wait 2000"]+at
    steps+=["wait 4460",TRACE,"shot "+tag+"_field","wait 716"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
        party="",lv="72",hidden=True,laptop=True,quiet=True,fast=True,choice="0,0"if k=="home"else"1,1",
        extra=[tag,"encinc 0","clock 13.6"],secs=307)
    assert not late
    verify(k)


def verify(k):
    tag="karo_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    rows=re.findall(r"^\[KARO-RIDGE\] (.+)$",s,re.M)
    for phrase in ("Over the last ridge","a jar of plum wine","his messenger is too polite."):
        assert s.count(phrase)==int(k!="prior"),phrase
    assert "two chipped cups"not in s and "splitting firewood"not in s
    if k=="prior":
        assert len(rows)==1 and rows[0].endswith("Q0 M1 A0 R0 L-")
        return
    names="demand539 demand1686 laugh1146 laugh2191 polite807".split()
    if k=="stop":names[3:]=["cut"]
    assert [x.split()[0]for x in rows]==names+["field","field"],rows
    for mark,line in zip(names,rows):
        if mark=="cut":
            assert line.endswith("Q0 M1 A0 R0 L-")
            continue
        assert " W2 T54 Q1 M0 A2 R2 "in line,line
        if mark.startswith("laugh"):assert line.endswith(" Llaugh")
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    for line in rows[-2:]:
        assert line.endswith(" G001111 W2 T55 Q0 M1 A0 R0 L-" if k=="home"else" G001011 W2 T59 Q0 M1 A0 R0 L-"),line
    assert (" M514 "in rows[-2])==(k=="home")
    print(tag,len(names),rows[-2:],flush=True)


class KaroRidge(unittest.TestCase):
    def test_short(self):
        import karo_ridge as kr
        room=json.loads((PROJ/"data/map.json").read_bytes())["M270"]
        old=kr.original(room)
        self.assertEqual(kr.body(old)[kr.START+5]["rvar"],59)
        kr.stage({"M270":old})
        kr.stage({"M270":old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
