"""Take the commissioned packet to the coast road and back, or revisit an older state."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G346,G350"
CASES={"patrol","guest","stop","prior","settled"}
START="patrol496 patrol1754 patrol2923 patrol3663".split()
END="receipt584 receipt1804 receipt3211".split()


def engine(k):
    tag="packet_"+k
    assert k in CASES
    start=k in ("patrol","guest","stop")
    visitor=k=="guest"
    flags=BASE+(",G1160=2,G362" if visitor else "")
    if not start:flags+=",G1256,G1257,G1244=102"
    if k=="settled":flags+=",G1258"
    steps=["wait 7920",TRACE]
    contact=["face 56 20","wait 881","hold z 73"]
    if start:steps+=contact+["until G1256 45500","wait 1582"]
    steps+=["warp M216 36 20","wait 2150"]
    if start:steps+=["until G1257 111000","wait 1743"]
    else:steps+=["wait 4014"]
    steps+=[TRACE,"warp M210 56 18","untilmap M210 52000","wait 5716",TRACE]+contact
    if k!="settled":steps+=["until G1258 45100"]
    else:steps+=["until G1259 45100"]
    steps+=["wait 3952",TRACE,"shot "+tag+"_exit","wait 664"]
    _,late=playbot._launch(tag,"M210",56,18,steps,vars_=flags,lead="P104" if visitor else "P101",
            lv="74",choice="0",extra=[tag,"encinc 0","clock 14.5"],hidden=True,laptop=True,quiet=True,fast=True,secs=247)
    assert not late
    verify(k)


def verify(k):
    tag="packet_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s and not re.search(r"AN ERROR|EventRunner ERROR|BOT NOT |BOT evalf .* threw",s)
    road=k in ("patrol","guest","stop")
    award=k!="settled"
    if not award:assert s.count("Side quest taken: The Tide-Crab Bridge.")==1
    assert s.count("reading a poem aloud and laughing.")==s.count("rt_victory.ogg")==int(road)
    assert s.count("Unread? ...Don't tell me if they were read.")==s.count("Got 900 zeni.")==s.count("Got Healing Herb x2.")==int(award)
    rows=[l.split("[PACKET] ")[1]for l in s.splitlines()if"[PACKET] "in l]
    poses=[l for l in rows if l.split()[0]in START+END]
    expected=(START if road else [])+(END if award else [])
    if k=="stop":expected=START[:2]+END[:2]
    assert [l.split()[0]for l in poses]==expected,rows
    for label,l in zip(expected,poses):
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
        if label in START:assert " M216 G100 T102 Q1 C2 W0 V2 M0 J0 "in l and "EP413EP413"in l,l
        else:
            assert " M210 G110 T102 Q1 C1 W0 V1 M0 J1 "in l,l
            assert ("trav_haruki"if k=="guest"else "trav_rensei")in l
    checks=[l for l in rows if l.startswith("field ")]
    assert len(checks)==4 and " M216 "in checks[1]and " M210 G111 "in checks[-1],checks
    releases=[l for l in rows if l.startswith(("end ","stop "))]
    assert len(releases)==int(road)+int(award)+2*int(k=="stop"),rows
    assert all(" Q0 C0 W0 V0 M1 "in l and l.endswith(" E0")for l in releases+checks),rows
    a,b=[tuple(map(int,re.search(r" Z(\d+) I(\d+)",l).groups()))for l in checks[-2:]]
    assert (b[0]-a[0],b[1]-a[1])==(900*award,2*award)
    print(tag,len(poses),"poses",checks[-1],flush=True)


class Packet(unittest.TestCase):
    def test_original(self):
        import borrowed_poem as t
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        src={mid:t.original(maps[mid],mid)for mid in t.ROUTE}
        road=t.shell(src['M216'],'M216')
        self.assertEqual(road[1]['gid'],1)
        self.assertEqual(road[2]['reqs'],[dict(lvar="RESULT",op="==",rvar=1)])
        self.assertEqual(road[2]['cmdblocks'][0][0]['lvar'],'G1257')
        answer=t.shell(src['M210'],'M210')
        self.assertEqual((answer[1]['lvar'],answer[2]['num'],answer[4]['num']),('G1258',900,2))
        t.stage(src)
        t.stage(src)
        for mid in src:self.assertEqual(src[mid],maps[mid])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
