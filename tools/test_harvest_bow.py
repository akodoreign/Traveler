"""Keep one real reward on a first visit, even across a released close-up."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G334,G2512,G2530,G2531,G2532,G2533,G2534,G2535,G2536"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS="gift373 gift1288 gift2554 gift3821 gift4706 gift5521 town390 town1297 town2041 town3041".split()


def engine(k):
    tag="roots_"+k
    assert k in ("first","reserve","prior","stop")
    flags=BASE+(",G2537" if k=="prior" else "")
    if k=="reserve":flags+=",G1160=2"
    lead="P104" if k=="reserve" else "P101"
    steps=["wait 7475","face 84 28","wait 817",TRACE]
    if k!="prior":steps+=["hold z 66","until G2537 45000","wait 7242",TRACE,"face 84 28","wait 808"]
    steps+=["hold z 71","wait 5141",TRACE,"shot "+tag+"_end","wait 815"]
    _,late=playbot._launch(tag,"M202",84,26,steps,vars_=flags,lead=lead,lv="63",hidden=True,laptop=True,
        quiet=True,fast=True,extra=[tag,"encinc 0","clock 11.6"],secs=119)
    assert not late
    verify(k)


def verify(k):
    tag="roots_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    for phrase in ("Here - radishes. He left four.","Got 800 zeni.","Got Healing Herb x2.","The hamlet bows as one"):
        assert s.count(phrase)==int(k!="prior"),phrase
    assert s.count("The fence is standing. It's very quiet")==1
    rows=[l.split("[ROOTS] ")[1]for l in s.splitlines()if "[ROOTS] "in l]
    poses=[l for l in rows if not l.startswith(("read ","stop "))]
    expected=SHOTS if k!="prior" else []
    if k=="stop":expected=SHOTS[:3]+SHOTS[6:8]
    assert [x.split()[0] for x in poses]==expected,rows
    actor="trav_haruki" if k=="reserve" else "trav_rensei"
    for label,line in zip(expected,poses):
        if label.startswith("gift"):
            assert "M0 U1 A2 P3 V000" in line and line.endswith(actor+" side_iuchifarmer - -"),line
        else:
            assert "M0 U1 A3 P0 V000" in line and line.endswith("- side_iuchifarmer side_fishwife side_porter"),line
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    assert s.count("[ROOTS] stop ")==2*int(k=="stop")
    checks=[l for l in rows if l.startswith(("read ","stop "))]
    reads=[l for l in checks if l.startswith("read ")]
    assert len(reads)==2+int(k!="prior")
    assert all(" M1 U0 A0 P0 " in l and l.endswith(" - - - -") for l in checks),checks
    def items(l):return int(re.search(r" I(\d+)",l)[1])
    assert items(reads[-1])==items(reads[-2])==items(reads[0])+2*int(k!="prior")
    assert re.search(r"V[01][01]1 ",reads[-1]) and " G11" in reads[-1],reads
    print(tag,len(poses),"poses",reads[-1],flush=True)


class Harvest(unittest.TestCase):
    def test_original(self):
        import harvest_bow as e
        room=json.loads((PROJ/"data/map.json").read_bytes())["M202"]
        before=e.original(room)
        p=e.page(before)
        self.assertEqual([r["lvar"]for r in p["reqs"]],["G2536","G2537"])
        a=p["cmdblock"]
        self.assertEqual(a[1]["lvar"],"G2537")
        self.assertEqual([(a[i]["itemid"],a[i]["num"])for i in (2,4)],[("N000",800),("I001",2)])
        self.assertEqual(a[6]["code"],"::Rokugan.peopleExp( 18);")
        self.assertIn("hamlet bows",a[8]["text"])
        for _ in range(2):
            e.stage({"M202":before})
            self.assertEqual(room,before)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
