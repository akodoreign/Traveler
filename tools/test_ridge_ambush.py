"""The same archers, sword, encounter and mercy choice on two separate routes."""
from pathlib import Path
import sys
import unittest
import re,json
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G521,G522,G523,G546,G525,G529,G530"
HIGH=("tea","letter","abort")
SPARE=("tea","spare","stop")
OFF=("prior","missing")


def engine(k):
    tag="ridge_"+k
    high=k in HIGH
    flags=BASE+(",G527=1,G1227=57"if high else",G527=2,G1227=58")
    if k!="missing"and not high:flags+=",G528"
    if k=="prior":flags+=",G533,G535,G543"
    at=["warp M271 54 13"if high else"warp M270 88 24","wait 2387"]
    steps=["wait 7190",TRACE]+at
    if k not in OFF:steps+=["until G533 258600","wait 9742",TRACE,"warp M903 27.5 22.5","wait 2000"]+at
    steps+=["wait 4832",TRACE,"shot "+tag+"_field","wait 716"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
        party="",lv="72",hidden=True,laptop=True,quiet=True,fast=True,choice="0,1"if k in SPARE else"1,1",
        extra=[tag,"encinc 0","clock 13.6"],secs=335)
    assert not late
    verify(k)


def verify(k):
    tag="ridge_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    high=k in HIGH
    spared=k in SPARE
    rows=re.findall(r"^\[TRACE-RIDGE\] (.+)$",s,re.M)
    for phrase in ("two archers on the rocks","Then the messenger never returns.","I'm starting to."):
        assert s.count(phrase)==int(k not in OFF),phrase
    assert s.count("two chipped cups")==int(high)
    if k in OFF:
        assert len(rows)==1 and rows[0].endswith(" Q0 M1 A0 P0"),rows
        return
    assert s.count("She pays everyone.")==int(spared)
    assert s.count("The letters still name her.")==int(not spared)
    names="rocks734 rocks2146 orders719 defy554 blade842 hurt596 hurt1819 knows584".split()
    names+=["spare1363"if spared else"letters1039"]
    if k=="stop":names[2:5]=["cut"]
    if k=="abort":names[7:]=["cut"]
    assert [x.split()[0]for x in rows]==names+["field","field"],rows
    for mark,line in zip(names,rows):
        if mark=="cut":
            assert line.endswith(" Q0 M1 A0 P0")
            continue
        count=4 if mark.startswith(("rocks","orders","blade","defy"))else 1 if mark.startswith("letters")else 2
        assert line.endswith(" Q1 M0 A%d P%d"%(count,2*int(high)+2*int(count==1))),line
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    condition=("111"if high else"001")+str(int(spared))+("00" if high else"11")
    assert rows[-2]==rows[-1] and rows[-1].endswith(" G"+condition+" W%d T59 Q0 M1 A0 P0"%(1 if high else 2)),rows[-2:]
    print(k,len(names),rows[-1],flush=True)


class Ridge(unittest.TestCase):
    def test_reversible(self):
        import ridge_ambush as ra
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        original={mid:ra.original(maps[mid],mid)for mid in ra.SITES}
        for mid,(_,j) in ra.SITES.items():
            self.assertEqual(ra.body(original[mid],mid)[j+4]["gid"],67)
        ra.stage(original)
        ra.stage(original)
        for mid in original:self.assertEqual(original[mid],maps[mid])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
