"""Drive the original clearing, observe the real X008 and test both versions of the bow."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT, PROJ

BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G2512"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ACTIVE={"bow","reserve","rear","stop"}
SHOTS="stake554 stake1604 honour411 honour1435 honour2134 honour3140 honour4258 honour5490".split()


def engine(k):
    tag="grudge_"+k
    assert k in ACTIVE|{"later","before"}
    flags=BASE+("" if k=="before" else ",G2535")+(",G2536" if k=="later" else "")
    if k=="reserve":flags+=",G1160=2"
    lead="P104" if k in ("reserve","rear") else "P101"
    visit=["warp M204 84 30","wait 2593"]
    command=["wait 7131",TRACE]+visit
    if k in ACTIVE:command+=["until G2536 113000","wait 1530",TRACE,"warp M202 84 26","wait 2903"]+visit
    command+=["wait 2600",TRACE,"shot "+tag+"_return","wait 1245"]
    _,late=playbot._launch(tag,"M202",84,26,command,vars_=flags,lead=lead,party="P101" if k=="rear" else "",
            lv="63",hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 13.5"],secs=172)
    assert not late
    verify(k)


def verify(k):
    tag="grudge_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    active=k in ACTIVE
    for text in ("a fence post still around its neck","It goes down slowly, and with dignity."):
        assert s.count(text)==int(active),text
    assert s.count("You bow. It seems only right.")==int(k=="reserve")
    assert s.count("Rensei bows. It seems only right.")==int(active and k!="reserve")
    assert s.count(": Wild Boar")==s.count("rt_victory.ogg")==int(active)
    rows=[l.split("[GRUDGE] ")[1]for l in s.splitlines()if "[GRUDGE] " in l]
    expected=SHOTS if active else []
    if k=="stop":expected=SHOTS[:5]
    poses=[l for l in rows if not l.startswith(("read ","stop "))]
    assert [x.split()[0] for x in poses]==expected,rows
    actor="trav_haruki" if k=="reserve" else "trav_rensei"
    for i,(label,line)in enumerate(zip(expected,poses)):
        assert line.endswith(" M0 U1 "+("A1 P1 -" if i<2 else "A2 P1 "+actor)+" EP439"),line
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    assert s.count("[GRUDGE] stop ")==int(k=="stop")
    checks=[l for l in rows if l.startswith(("read ","stop "))]
    assert sum(l.startswith("read ") for l in checks)==1+int(active)
    assert all(" M1 U0 A0 P0 - -"in l for l in checks),checks
    assert " G"+("001" if k=="before" else "110" if k=="reserve" else "111")+" "in rows[-1]
    fit={}
    for row in re.findall(r"\[GRUDGE-FIT\] (.+)",s):
        label,H,x,z,R,u,v,P,i,j,T,b,c=row.split()
        assert [R[1:],u,v]==[P[1:],i,j],row
        fit[label]=float(x),float(b)
    if k in ACTIVE-{"stop"}:
        assert fit["honour5490"][1] > fit["honour4258"][1]+.08
        assert fit["honour411"][0] > fit["honour3140"][0]+.10
    print(tag,len(poses),"poses",checks[-1],flush=True)


class Clearing(unittest.TestCase):
    def test_original(self):
        import fence_post as e
        room=json.loads((PROJ/"data/map.json").read_bytes())["M204"]
        original=e.original(room)
        loc=original["event"]["#128#"]
        self.assertEqual(loc["pos"][:3],[84,4,30])
        self.assertEqual(loc["reqs0"],[dict(lvar="G2535",op="==",rvar=True),dict(lvar="G2536",op="==",rvar=False)])
        a=e.story(original)
        self.assertEqual(a[1]["gid"],8)
        self.assertEqual(a[2]["reqs"],[dict(lvar="RESULT",op="==",rvar=1)])
        win,=a[2]["cmdblocks"]
        self.assertIn("Rensei bows",win[0]["cmdblocks"][0][0]["text"])
        self.assertIn("You bow",win[0]["cmdblocks"][1][0]["text"])
        self.assertEqual(win[-1]["lvar"],"G2536")
        e.stage({"M204":original})
        self.assertEqual(original,room)
        e.stage({"M204":original})
        self.assertEqual(original,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
