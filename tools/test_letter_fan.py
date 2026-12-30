"""At the port, decline then accept each proposal without changing the quest pages."""
from pathlib import Path
import json
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G328,G309,G310,G312,G313,G315,G316,G319=3,G320,G321,G346"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def engine(k):
    tag="fan_"+k
    assert k in {"poems","guest","later","bridge","stop"}
    flags=BASE+(",G1256,G1257,G1258" if k in ("later","bridge")else "")
    alone=k in ("guest","later")
    if alone:flags+=",G1160=2"
    lead="P104" if k!="poems" else "P101"
    steps=["wait 7420","face 56 20","wait 850",TRACE]
    for wait in (9864,9873,4600):
        steps+=["face 56 20","wait 771","hold z 71","wait "+str(wait),TRACE]
    steps+=["shot "+tag+"_end","wait 720"]
    _,late=playbot._launch(tag,"M210",56,18,steps,vars_=flags,lead=lead,party="P101" if k in ("stop","bridge") else "",
        choice="1,0",lv="59",hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 15."],secs=115)
    assert not late
    verify(k)


def verify(k):
    tag="fan_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s
    later=k in ("later","bridge")
    visitor=k in ("guest","later")
    assert s.count("fan moving far too fast")==2*int(not later)
    assert s.count("A border patrol took my courier's satchel")==2*int(not later)
    assert s.count("Discreetly, Kakita-sama.")==2*int(not later and not visitor)
    assert s.count("Will you get it back for me? Discreetly.")==2*int(not later and visitor)
    assert s.count("pinned flat under a closed fan.")==2*int(later)
    assert s.count("The tide crabs have taken the coast road's low bridge.")==2*int(later)
    assert s.count("The Journal tracks it.")==1
    rows=[l.split("[DAIDOJI] ")[1]for l in s.splitlines()if "[DAIDOJI] "in l]
    if not later:
        pleats=[s.split("[FAN-RIBS] ")[1].split() for s in s.splitlines() if "[FAN-RIBS] " in s]
        assert [q[0] for q in pleats]==["flutter207","flutter385","flutter591","flutter1604"],pleats
        assert int(pleats[0][1])==0 and 0<int(pleats[1][1])<10
        assert all(int(q[2])==1 for q in pleats) and all(int(q[1])==10 for q in pleats[2:])
    poses=[l for l in rows if not l.startswith(("read ","stop "))]
    expected="map704 map1697 credit882 credit1855" if later else "flutter207 flutter385 flutter591 flutter1604 poems490 poems1844 lower1041"+("" if k=="stop" else " again1041")
    assert [l.split()[0] for l in poses]==expected.split(),rows
    reader="trav_haruki" if visitor else "trav_rensei"
    for label,l in zip(expected.split(),poses):
        mask="011" if later else "100"
        assert " M0 U1 P"+mask+" "+reader+" side_courtier W0 S1.0000"in l,l
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    checks=[l for l in rows if l.startswith("read ")]
    assert len(checks)==4,checks
    assert all(" M1 U0 P000 "in l and l.split("side_courtier")[-1]==checks[0].split("side_courtier")[-1]
               for l in checks),checks
    assert all((" G111000 "if later else " G000000 ")in l for l in checks[:2])
    assert all((" G111100 T103 "if later else " G100000 T102 ")in l for l in checks[2:])
    assert sum(l.startswith("stop ")and " M1 U0 P000 " in l for l in rows)==int(k=="stop")
    print(tag,len(expected.split()),"poses",checks[-1],flush=True)


class Fan(unittest.TestCase):
    def test_two_contracts(self):
        import letter_fan as f
        room=json.loads((PROJ/"data/map.json").read_bytes())["M210"]
        old=f.original(room)
        p=f.pages(old)
        for i,g,t in ((1,"G1256",102),(5,"G1259",103)):
            choice=p[i]["cmdblock"][3]
            yes,no=choice["cmdblocks"]
            self.assertEqual(no,[])
            self.assertEqual(yes[0]['lvar'],g)
            self.assertEqual(yes[1]['lvar'],"G1244")
            self.assertEqual(yes[1]['rvar'],t)
        f.stage({"M210":old})
        self.assertEqual(old,room)
        f.stage({"M210":old})
        self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
