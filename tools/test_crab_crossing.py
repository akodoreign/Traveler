"""Both broods must be defeated before the courtier awards the school."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G346,G350,G1256,G1257,G1258"
CASES={"bridge","guest","stop","prior","settled"}
START="low496 low2154 next527 next1873".split()
END="credit584 credit1910".split()


def engine(k):
    tag="broods_"+k
    assert k in CASES
    start=k in ("bridge","guest","stop")
    visitor=k=="guest"
    flags=BASE+(",G1160=2,G362" if visitor else "")
    if not start:flags+=",G1259,G1260,G1244=103"
    if k=="settled":flags+=",G1261"
    steps=["wait 7920",TRACE]
    contact=["face 56 20","wait 881","hold z 73"]
    if start:steps+=contact+["until G1259 45500","wait 1582"]
    steps+=["warp M216 38 20","wait 2150"]
    if start:steps+=["until G1260 177000","wait 1743"]
    else:steps+=["wait 4014"]
    steps+=[TRACE,"warp M210 56 18","untilmap M210 52000","wait 5716",TRACE]+contact
    if k!="settled":steps+=["until G1261 45100"]
    steps+=["wait 3952",TRACE,"shot "+tag+"_exit","wait 664"]
    _,late=playbot._launch(tag,"M210",56,18,steps,vars_=flags,lead="P104" if visitor else "P101",
            lv="74",choice="0",extra=[tag,"encinc 0","clock 14.5"],hidden=True,laptop=True,quiet=True,fast=True,secs=312)
    assert not late
    verify(k)


def verify(k):
    tag="broods_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s and not re.search(r"AN ERROR|EventRunner ERROR|BOT NOT |BOT evalf .* threw",s)
    road=k in ("bridge","guest","stop")
    award=k!="settled"
    assert s.count("Tide crabs, two broods of them")==int(road)
    assert s.count("rt_victory.ogg")==2*int(road)
    assert s.count("Remembered, and you never asked.")==s.count("Got 1200 zeni.")==s.count("Got Healing Herb x2.")==int(award)
    rows=[l.split("[BROODS] ")[1]for l in s.splitlines()if"[BROODS] "in l]
    poses=[l for l in rows if l.split()[0]in START+END]
    expected=(START if road else [])+(END if award else [])
    if k=="stop":expected=START[::2]+END[:1]
    assert [l.split()[0]for l in poses]==expected,rows
    for label,l in zip(expected,poses):
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
        if label in START:assert " M216 G100 T103 Q1 C2 W0 V0 M0 J0 "in l and "EP104EP104"in l,l
        else:
            assert " M210 G110 T103 Q1 C1 W0 V2 M0 J1 "in l,l
            assert ("trav_haruki"if k=="guest"else "trav_rensei")in l
    checks=[l for l in rows if l.startswith("field ")]
    assert len(checks)==4 and " M216 "in checks[1]and " M210 G111 "in checks[-1],checks
    releases=[l for l in rows if l.startswith(("end ","stop "))]
    assert len(releases)==2*int(road)+int(award)+3*int(k=="stop"),rows
    assert all(" Q0 C0 W0 V0 M1 "in l and l.endswith(" E0")for l in releases+checks),rows
    a,b=[tuple(map(int,re.search(r" Z(\d+) I(\d+)",l).groups()))for l in checks[-2:]]
    assert (b[0]-a[0],b[1]-a[1])==(1200*award,2*award)
    if award:assert "[BROOD-JOB] 1"in s and "The road's quieter for it."not in s
    print(tag,len(poses),"poses",checks[-1],flush=True)


class Broods(unittest.TestCase):
    def test_original(self):
        import crab_crossing as t
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        src={mid:t.original(maps[mid],mid)for mid in t.ROUTE}
        road=t.shell(src['M216'],'M216')
        self.assertEqual(road[1]['gid'],2)
        self.assertEqual(road[2]['reqs'],[dict(lvar="RESULT",op="==",rvar=1)])
        self.assertEqual(road[2]['cmdblocks'][0][0],road[1])
        gate=road[2]['cmdblocks'][0][1]
        self.assertEqual(gate['reqs'],road[2]['reqs'])
        self.assertEqual(gate['cmdblocks'][0][0]['lvar'],'G1260')
        answer=t.shell(src['M210'],'M210')
        self.assertEqual((answer[1]['lvar'],answer[2]['num'],answer[4]['num']),('G1261',1200,2))
        self.assertIn("J021",answer[7]["text"])
        t.stage(src)
        t.stage(src)
        for mid in src:self.assertEqual(src[mid],maps[mid])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
