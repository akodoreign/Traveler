"""Decline the climb once, accept, then check the empty platform."""
from pathlib import Path
import json
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE=("G060=12,G300,G301,G302,G303,G309,G310,G312,G313,G321,G329,G332,G333,G334,G335,G338,G339,G341,"
      "G343,G344,G345,G346,G347,G351,G352,G354,G355,G357,G358,G361,G362,G369,G371,G377,G378,G379,"
      "G380,G381,G383,G384,G385,G386,G388,G389,G1242,G1660,G1760,G1227=241")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS="climb384 climb1377 climb2127 climb3426 climb4355 climb5291 stash521 stash1278 stash1935 down888 down2549 down3538".split()


def engine(k):
    tag="posts_"+k
    assert k in {"captain","guest","prior","rear","stop"}
    lead="P104" if k in ("guest","rear")else "P101"
    flags=BASE+(",G408" if k=="prior"else "")+(",G1160=2" if k=="guest"else "")
    check=["face 97 32","wait 814","hold z 64"]
    steps=["wait 7581",TRACE]
    if k!="prior":steps+=check+["wait 3811",TRACE]+check+["until G408 55940","wait 1327",TRACE]
    steps+=check+["wait 3770",TRACE,"shot "+tag+"_end","wait 770"]
    _,late=playbot._launch(tag,"M222",97,30,steps,vars_=flags,lead=lead,party="P101" if k=="rear"else "",
        lv="62",hidden=True,laptop=True,quiet=True,fast=True,choice="1,0",
        extra=[tag,"encinc 0","clock 12."],secs=124)
    assert not late
    verify(k)


def verify(k):
    tag="posts_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    assert s.count("The ladder rungs were cut away")==2*int(k!="prior")
    assert s.count("Rensei goes up hand over hand")==int(k not in ("guest","prior"))
    assert s.count("You haul yourself up the posts.")==int(k=="guest")
    assert s.count("Got Pirate Charm x2.")==int(k!="prior")
    assert s.count("Nothing left on the platform but gull feathers.")==1
    rows=[l.split("[POSTS] ")[1]for l in s.splitlines()if "[POSTS] " in l]
    reads=[l for l in rows if l.startswith("read ")]
    assert len(reads)==(2 if k=="prior"else 4)
    assert all(" M1 U0 A0 P0 "in l for l in reads)
    if k!="prior":
        assert reads[0]==reads[1] and reads[2]==reads[3]
        assert reads[0].endswith(" I0 -") and reads[-1].endswith(" I2 -")
    assert rows.count("stop G01 M1 U0 A0 P0 I0 -")==int(k=="stop")
    poses=[l for l in rows if not l.startswith(("read ","stop "))]
    expected=SHOTS if k!="prior"else []
    if k=="stop":expected=SHOTS[:3]
    assert [x.split()[0] for x in poses]==expected,rows
    actor="trav_haruki" if k=="guest"else "trav_rensei"
    for label,line in zip(expected,poses):
        suffix="P0 I2 " if label.startswith("down")else "P2 I0 "
        assert line.endswith(" M0 U1 A1 "+suffix+actor),line
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    print(tag,len(poses),"poses",reads[-1],flush=True)


class Posts(unittest.TestCase):
    def test_original(self):
        import cove_posts as t
        room=json.loads((PROJ/"data/map.json").read_bytes())["M222"]
        old=t.original(room)
        a=t.arm(old)
        self.assertEqual(a[1]["itemid"],"I272")
        self.assertEqual(a[1]["num"],2)
        self.assertEqual(a[4]["lvar"],"G408")
        for _ in range(2):
            t.stage({"M222":old})
            self.assertEqual(room,old)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
