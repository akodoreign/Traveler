"""Real pass, active comparison, lone courier, interruption and prior surrender."""
import json
from pathlib import Path
import sys
import unittest
import re
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G521,G522,G523,G546,G525"


def engine(k):
    tag="writ_"+k
    active=k!="prior"
    route="2,G528,G1227=58" if k=="ask" else "1,G1227=57"
    flags=BASE+",G527="+route
    if not active:flags+=",G529,G530"
    if k=="ask":flags+=",G1160=4"
    at=["warp M270 52 22","wait 2669"]
    steps=["wait 7764",TRACE]+at
    if active:
        steps+=["until G530 148730","wait 2129",TRACE,"warp M903 27.5 22.5","wait 2021"]+at
    steps+=["wait 3560",TRACE,"shot "+tag+"_exit","wait 672"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",party="P102"if k=="pair"else"",
        lv="70",hidden=True,laptop=True,quiet=True,fast=True,choice="1",extra=[tag,"encinc 0","clock 11.5"],secs=213)
    assert not late
    verify(k)


def verify(k):
    tag="writ_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k!="prior"
    assert s.count("know about tubes.")==s.count("Got the Miya Letters.")==int(active)
    assert s.count("In the same hand as the writ.")==int(k=="pair")
    assert s.count("rt_victory.ogg")==int(active)
    rows=re.findall(r"^\[WRIT\] (.+)$",s,re.M)
    reads=[x for x in rows if x.startswith("read ")]
    assert len(reads)==(2 if active else 1)
    assert all((" G11 I"+str(int(active))+" Q0 M1 A0 P0 V0 R0 T"+("58"if k=="ask"else"57"))in x for x in reads),reads
    if not active:return
    assert len(set(x.split(" C")[1]for x in rows))==1
    names="boots733 boots2015 threat678 reply734 snow569 snow1995 snow3861 folio496 folio1681".split()
    if k=="pair":names.append("compare887")
    if k=="stop":names=names[:7]+["cut"]
    else:names.extend(["letter771","deny651"])
    assert [x.split()[0]for x in rows[:-2]]==names,rows
    for i,(mark,line) in enumerate(zip(names,rows)):
        if mark=="cut":
            assert " G10 I0 Q0 M1 A0 P0 V0 R0 "in line
            continue
        props=1 if i<4 else 5
        assert " G10 I0 Q1 M0 A%d P%d V0 R3 "%(5 if mark=="compare887"else 4,props)in line,line
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    print(k,len(names),reads,flush=True)


class Writ(unittest.TestCase):
    def test_order(self):
        import pass_writ as w
        a=json.loads((PROJ/"data/map.json").read_bytes())["M270"]
        old=w.original(a)
        self.assertEqual(w.body(old)[5]["gid"],65)
        for i in range(3,6):
            self.assertEqual(old['event']['#%d#'%i]['mdlid'],'EP405')
        w.stage({"M270":old})
        self.assertEqual(old,a)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
