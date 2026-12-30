"""Fight both waves before checking the same two touch regions again."""
import json,re,sys,unittest
from pathlib import Path
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G552,G553,G555,G558,G579,G584,G559,G561,G1227=61"


def engine(k):
    tag="stopline_"+k
    flags=BASE+(",G556=3,G549"if k=="uncle"else",G556=1")
    if k=="prior":flags+=",G562,G563"
    if k=="cost":flags+=",G577,G549"
    steps=["wait 7087",TRACE]
    for i in (0,1,0,1):
        steps+=["warp M276 %d 19"%(46+i*12),"until G%d 12441"%(562+i),"untilmap M276 142000",
                "wait 3434",TRACE]
    steps+=["shot "+tag+"_release","wait 412"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,
        lead="P130"if k=="uncle"else"P103",party="P102,P107",lv="70",hidden=True,laptop=True,
        quiet=True,fast=True,extra=[tag,"encinc 0","clock 6.0"],secs=345)
    assert not late
    verify(k)


def verify(k):
    tag="stopline_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    active=k!="prior"
    uncle=k=="uncle"
    for line,yes in (("the Matsu vanguard charges",active),("riders out of the mist",active),
                     ("Lion! Shields across",uncle),("Nobody pursues!",uncle),
                     ("Lock shields across",active and not uncle),("Don't pursue!",active and not uncle)):
        assert s.count(line)==int(yes),line
    assert s.count("rt_victory.ogg")==2*int(active)
    assert s.count("(Honor +1)")==int(active and k!="cost")
    rows=re.findall(r"^\[FORD1\] (.+)$",s,re.M)
    fields=[r for r in rows if r.startswith("field ")]
    assert len(fields)==4
    for i,r in enumerate(fields):
        assert " G11%d0%d%d H%d Q0 M1 A0 V0 R0 "%(i>0 or not active,k=="cost",k in ("uncle","cost"),6+int(active and k!="cost"))in r,r
        assert r.endswith(" CP130P102P107"if uncle else" CP103P102P107"),r
    marks=[x for x in rows if not x.startswith("field ")]
    shots=("roar746 advance477 advance2067 advance2928 line968 barrier914 ours738 "
           "riders520 riders1347 riders2765 riders3680 hold771").split()if active else[]
    if k=="stop":shots=shots[:3]+["cutadvance2067"]+shots[7:9]+["cutriders1347"]
    assert [x.split()[0]for x in marks]==shots,marks
    for mark,r in zip(shots,marks):
        if mark.startswith("cut"):
            assert " Q0 M1 A0 V0 R0 "in r,r
            continue
        unit=1 if mark.startswith("roar")else 3 if mark.startswith("hold")else 9 if mark.startswith("riders")else 6
        assert " Q1 M0 A%d V%d R%d "%(unit,0 if unit==1 else 21,3 if unit==9 else 0)in r,r
        if unit==9:assert " D0.4002 "in r,r
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    print(tag,len(shots),fields[-1],flush=True)


class Opening(unittest.TestCase):
    def test_two(self):
        import mist_defence as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M276"]
        old=a.original(room)
        for n,i in ((5,5),(6,3)):
            b=a.body(old,n)
            self.assertEqual(a.body(room,n)[i+len(a.BEATS[n]):],b[i:])
            self.assertEqual(b[0]["lvar"],"G"+str(557+n))
        a.stage({"M276":old})
        a.stage({"M276":old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
