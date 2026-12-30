"""Compare the party on the road, the waiting line and the subsequent free walk."""
import json
from pathlib import Path
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SEEN={"dawn","agree","old","mixed","trade","stop"}


def engine(k):
    assert k in SEEN|{"told","free"}
    tag="silent_"+k
    flags="G060=12,G1800,G1801,G1363,G1162,G1172,G1170,G434,G1153,G1227=176"
    lead="P100"
    party="P101,P102,P103,P104,P105,P106,P107"
    if k in ("dawn","mixed","stop"):flags+=",G051"
    if k=="old":
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k=="trade":
        lead="P104"
        party="P101,P105,P106"
        flags=flags.replace("G1801,","")+",G1160=30"
    if k=="mixed":party="P101,P102,P122"
    if k=="told":flags+=",G1695"
    if k=="free":flags+=",G1178,G1227=177"
    steps=["wait 8730",TRACE,"hold right 1180"]
    if k in SEEN:steps+=["until G1695 67900"]
    steps+=["wait 4103",TRACE,"shot "+tag+"_exit","wait 600"]
    _,late=playbot._launch(tag,"M446",57,19,steps,vars_=flags,lead=lead,party=party,lv="63",
                        hidden=True,laptop=True,quiet=True,fast=True,choice="1"if k in ("agree","mixed")else"0",
                        extra=[tag,"encinc 0","clock 6.05"],secs=155)
    assert not late
    verify(k)


def verify(k):
    tag="silent_"+k
    d=OUT/tag
    text=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in text and not re.search(r"AN ERROR|BOT evalf .* threw|NOT set|EventRunner ERROR",text)
    seen=k in SEEN
    assert text.count("The next morning. The edge of the Shinomen Mori")==int(seen)
    assert text.count("Cut the rope at the stake beside Stich'Kik.")==int(seen)
    assert text.count("I'm not doing it.")==int(k in ("agree","mixed"))
    assert text.count("hour: the story says 8.3")==int(seen)
    assert "Natsuko cuts the rope."not in text
    rows=re.findall(r"^\[TREELINE\] (.+)$",text,re.M)
    first,last=rows[0],rows[-1]
    roster=first.split(" C")[1].split()[0]
    assert len(set(l.split(" C")[1].split()[0]for l in rows))==1
    for x in (first,last):assert x.startswith("field ")and x.endswith(" A000 Q0 M1 C"+roster+" V"),x
    if not seen:
        assert len(rows)==2 and first==last
        return
    assert " G00"in first and " G01"in last
    known=k in ("dawn","mixed","stop")
    assert text.count("Scout-who-fights-at-night bring eggs.")==int(known)
    expected="green518 green955 bound951 plead759 small746 why580 again674".split()
    if k=="stop":expected[1]="cut"
    if known:expected+=["rush623","eggs454"]
    expected+=["answer550"]
    if k in ("agree","mixed"):expected+=["refuse631"]
    assert [l.split()[0]for l in rows[1:-1]]==expected,rows
    crew=set(re.findall("P[0-9]+",roster))-{"P100","P122"}
    for mark,line in zip(expected,rows[1:-1]):
        if mark=="cut":
            assert " A000 Q0 M1 "in line and line.endswith(" V")
            continue
        assert " Q1 M0 "in line and " A11"in line,line
        visitors=re.findall("P[0-9]+",line.split(" V")[1])
        assert len(set(visitors))==len(visitors)and set(visitors)<=crew
        if mark.startswith(("green","why","refuse")):assert set(visitors)==crew,line
        if k=="mixed":assert (" A110 "if mark=="again674"else" A111 ")in line,line
        elif known and mark.startswith(("rush","eggs","answer")):assert " A111 "in line,line
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    print(tag,roster,len(expected),"marks",last,flush=True)


class Forest(unittest.TestCase):
    def test_original_trigger(self):
        e=json.loads((PROJ/"data/map.json").read_bytes())["M446"]["event"]["#5#"]["page"][0]
        self.assertEqual(e["trigger"],5)
        block=e["cmdblock"][0]
        self.assertEqual(block["reqs"],[dict(lvar=k,op="==",rvar=False)for k in ("G1178","G1695")])
        body=block["cmdblocks"][0]
        self.assertEqual(body[0]["code"],'::Rokugan.dryCave("green");')
        self.assertEqual(body[-2]["lvar"],"G1695")
        self.assertNotIn("G1178",[i.get("lvar")for i in body])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
