"""Real toll duel, loss and payments, both refusals, and a previously cleared ford."""
from pathlib import Path
import json
import sys
import re
import unittest
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G1227=55"
CASES={"duel","pay","later","rude","prior","stop"}


def engine(k):
    assert k in CASES
    tag="miya_"+k
    flags=BASE
    direct=k in ("rude","prior","stop")
    if direct:flags+=",G521"
    if k=="prior":flags+=",G546,G456,G232=8,G523,G522,G1227=56"
    steps=["wait 8261",TRACE]
    if direct:steps+=["warp M267 86 16"]
    else:steps+=["face 86 13","wait 819","hold z 72"]
    if k not in ("prior","later"):steps+=["until G522 98400"]
    else:steps+=["wait "+("5431"if k=="prior"else "29432")]
    steps+=["wait 3720",TRACE,"shot "+tag+"_done","wait 512"]
    choices={"duel":"0","pay":"0,1","later":"1","rude":"1","prior":"","stop":"0"}
    _,late=playbot._launch(tag,"M903"if direct else"M267",27.5 if direct else 84.05,22.5 if direct else 13.3,steps,
        vars_=flags,lead="P100"if k=="rude"else"P103",party="P103"if k=="rude"else"",
        lv="1"if k in ("pay","later")else"72",choice=choices[k],hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"money 138","encinc 0","clock 16."],secs=192)
    assert not late
    verify(k)


def verify(k):
    tag="miya_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k not in ("prior","later")
    rude=k in ("pay","rude")
    assert "The bandit's toll box"not in s
    assert s.count("first blood, no seconds.")==int(k in ("duel","pay","later"))
    assert s.count("her reed-and-mud mask")==s.count("He watches her go for a long time.")==int(active)
    assert s.count("My orders are my lord's")==int(active and not rude)
    assert s.count("Get out of my way.")==int(rude)
    rows=re.findall(r"^\[MIYA\] (.+)$",s,re.M)
    first,last=rows[0],rows[-1]
    assert first.startswith("field ")and last.startswith("field ")
    assert len({line.split(" C")[1].split()[0]for line in rows})==1
    expected="000000"if k=="later"else ("1"if k=="duel"else"0")+"11111"
    assert " G"+expected+" "in last,last
    def purse(row):return int(re.search(r" Z([0-9]+) ",row).group(1))
    assert purse(first)==138
    total=purse(rows[1])
    if k=="duel":
        assert "VICTORY!"in s and "The toll is waived." in s and s.count("Bandit Chief yields the duel")==1
        fight=s.split("Bandit Chief yields the duel",1)
        follow="(HP 1/2590)"in fight[1].split("VICTORY!",1)[0]
        assert total==(138 if follow else 562),(total,follow)
    else:assert total==(38 if k=="pay"else 138)
    assert all(purse(x)==total for x in rows[1:]),rows
    assert " H6 "in first and " H6 "in last
    assert " Q0 M1 V0 K0 P0 A"in last
    if k!="later":assert " B8 T56 "in last,last
    if not active:
        assert len(rows)==2
        return
    names="bank538 bank1694 reed745 reply697 guest1060 papers478 papers2047".split()
    if k=="stop":names+=["cut"]
    else:names+=["question625","rude611"if rude else"polite601","pass438","pass1551","pass2945","pass4074","pass5072"]
    assert [l.split()[0]for l in rows[1:-1]]==names,rows
    for i,(l,mark)in enumerate(zip(rows[1:-1],names)):
        if mark=="cut":
            assert " Q0 M1 V0 K0 P0 A"in l
            continue
        assert " Q1 M0 V0 K1 P%d Atrav_shizueside_ijako%s"%(i>=5,"side_clerk"if i>=5 else"")in l,l
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    if k!="stop":
        trace=[list(map(float,x))for x in re.findall(r"^\[MIYA-FIT\] pass\d+ B([0-9.]+) ([0-9.]+) Y[0-9.]+ C([0-9.]+) ([0-9.]+) H(-?[0-9.]+)",s,re.M)]
        assert len(trace)==5
        assert trace[0][2]<trace[0][0]and trace[-1][2]>trace[-1][0]+2
        assert trace[-1][1]-trace[0][1]>.62
    print(tag,len(names),"views",last,flush=True)


class Ford(unittest.TestCase):
    def test_restore(self):
        import miya_ford as m
        room=json.loads((PROJ/"data/map.json").read_bytes())["M267"]
        old=m.original(room)
        self.assertEqual(old["event"]["#5#"]["mdlid"],"EP312")
        self.assertEqual(old["event"]["#4#"]["page"][0]["cmdblock"][7]["gid"],64)
        self.assertEqual(m.body(old)[11]["text0"],"Refuse politely.")
        m.stage({"M267":old})
        m.stage({"M267":old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
