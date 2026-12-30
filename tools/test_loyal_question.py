"""The sealed letter is already open here. Only the Ask answer returns to Kagehisa."""
import sys,json,re,unittest
from pathlib import Path
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G521,G522,G523,G546,G542,G525"


def engine(k):
    tag="quill_"+k
    flags=BASE+(",G527=1,G1227=57"if k=="pass"else",G527=2,G1227=58")
    if k=="prior":flags+=",G528,G544"
    at=["warp M514 37 32","wait 2115"]
    steps=["wait 7256",TRACE]+at
    if k in ("ask","stop"):steps+=["until G528 89112"]
    steps+=["wait 6236",TRACE,"shot "+tag+"_field","warp M903 27.5 22.5","wait 2073"]+at+["wait 3978",TRACE,"wait 779"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
        party="",lv="45",hidden=True,laptop=True,quiet=True,fast=True,choice="1",
        extra=[tag,"encinc 0","clock 11.6"],secs=201)
    assert not late
    verify(k)


def verify(k):
    tag="quill_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k in ("ask","stop")
    for phrase in ("look up from his brush","That's loyalty.","something's waiting on the pass."):
        assert s.count(phrase)==int(active),phrase
    assert "The screen slides shut."not in s
    rows=re.findall(r"^\[QUILL\] (.+)$",s,re.M)
    fields=[l for l in rows if l.startswith("field ")]
    final=" G100 W1 O57 "if k=="pass"else" G111 W2 O58 "if k=="prior"else" G111 W2 O54 "
    assert len(fields)==2 and all(final+"Q0 M1 A0 P0 "in l for l in fields),fields
    if not active:
        assert rows==fields
        return
    names="brush346 brush1901 brush3061 read752 broke514 loyal1765 danger891 knows795".split()
    if k=="stop":names[4:]=["cut"]
    assert [x.split()[0]for x in rows]==names+["field","field"],rows
    for mark,line in zip(names,rows):
        if mark=="cut":
            assert " Q0 M1 A0 P0 "in line
            continue
        assert " G110 W2 O58 Q1 M0 A2 "in line,line
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    cols=[int(x.split(" P")[1].split()[0])for x in rows[:4]]
    assert cols[0]==3 and cols[1]>cols[0]and cols[-1]>cols[1],cols
    if k!="stop":assert " P12 "in rows[-3]
    print(tag,len(names),fields[-1],flush=True)


class ReturnToKaro(unittest.TestCase):
    def test_inverse(self):
        import loyal_question as lq
        room=json.loads((PROJ/"data/map.json").read_bytes())["M514"]
        old=lq.original(room)
        self.assertEqual(lq.body(old)[7]["lvar"],"G528")
        self.assertEqual(lq.body(old)[9]["rvar"],54)
        lq.stage({"M514":old})
        lq.stage({"M514":old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
