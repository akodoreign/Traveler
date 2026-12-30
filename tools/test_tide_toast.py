"""Buy the port a round with Rensei at the front, at the rear, or away."""
from pathlib import Path
import json
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE=("G060=12,G300,G301,G302,G303,G309,G310,G312,G313,G321,G329,G332,G333,G334,G335,G338,G339,G341,"
      "G343,G344,G345,G346,G347,G351,G352,G354,G355,G357,G358,G361,G362,G369,G371,G377,G378,G379,"
      "G380,G381,G383,G384,G385,G386,G388,G389,G1242,G1660,G1760")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def engine(k):
    tag="toast_"+k
    assert k in {"captain","guest","prior","rear","low","stop"}
    flags=BASE+(",G404=1" if k=="prior"else ",G404=0")
    if k=="guest":flags+=",G1160=2"
    cash=79 if k=="low"else 80
    steps=["wait 7380","face 80 24","wait 883",TRACE]
    for wait in (3131,8022,3187):
        steps+=["face 80 24","wait 817","hold z 75","wait "+str(wait),TRACE]
    steps+=["shot "+tag+"_end","wait 480"]
    _,late=playbot._launch(tag,"M220",80,22,steps,vars_=flags,lead="P104"if k in ("guest","rear")else "P101",
        party="P101" if k=="rear"else "",choice="1,0,1",lv="59",hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"money "+str(cash),"encinc 0","clock 16."],secs=115)
    assert not late
    verify(k)


def verify(k):
    tag="toast_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s and "AN ERROR"not in s
    served=k not in ("prior","low")
    assert s.count("Not enough coin.")==int(k=="low")
    assert s.count("Rensei buys the sailors' sake")==int(served and k!="guest")
    assert s.count("You buy the sailors a round")==int(k=="guest")
    assert s.count("The inn's common room smells")==3*(k=="prior")+served
    rows=[l.split("[TOAST] ")[1] for l in s.splitlines()if "[TOAST] "in l]
    idle=[l for l in rows if l.startswith("idle ")]
    assert len(idle)==4 and idle[0]==idle[1]and idle[2]==idle[3],rows
    assert all(" Q0 M1 "in l for l in idle)
    assert ("G1 Z80 "if k=="prior"else "G0 Z79 "if k=="low"else "G0 Z80 ")in idle[0]
    assert ("G3 Z0 "in idle[-1])if served else idle[-1]==idle[0]
    assert len(set(l.split(" C")[1].split()[0]for l in rows))==1
    poses=[l for l in rows if " Q1 "in l]
    times=[423,1548,2375,3514,4571][:3 if k=="stop"else 5 if served else 0]
    assert [l.split()[0]for l in poses]==[("patron"if k=="guest"else "honour")+str(t)for t in times],rows
    for l in poses:
        assert "G3 Z0 "in l and " Q1 M0 "in l
        assert ("P0101 Atrav_haruki"if k=="guest"else "P1111 Atrav_rensei")in l,l
        assert (folder/(tag+"_"+l.split()[0]+".png")).stat().st_size>4096
    assert sum(l.startswith("cut ")and " Q0 M1 "in l for l in rows)==int(k=="stop")
    print(tag,len(poses),"poses",idle[-1],flush=True)


class CommonRoom(unittest.TestCase):
    def test_both_paid_arms(self):
        import tide_toast as t
        room=json.loads((PROJ/"data/map.json").read_bytes())["M220"]
        old=t.original(room)
        b=old["event"]["#18#"]["page"][1]["cmdblock"]
        self.assertEqual(b[1]["cmdblocks"][1],[])
        paid=b[1]["cmdblocks"][0][0]
        self.assertEqual(paid["reqs"],[dict(lvar="MONEY",op=">=",rvar=80)])
        self.assertEqual(paid["cmdblocks"][1][0]["text"],"Not enough coin.")
        self.assertEqual([a[0]["cmd"]for a in t.paid(old)[4]["cmdblocks"]],["cmd_showmsg"]*2)
        t.stage({"M220":old})
        t.stage({"M220":old})
        self.assertEqual(room,old)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
