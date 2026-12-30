"""A choice at the second lectern changes the play only the first time."""
from pathlib import Path
import json
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE=("G060=12,G300,G301,G321,G362,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,G396,G399,G400,"
      "G401,G402,G403,G414,G415,G417,G418,G419,G420,G425")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def engine(k):
    tag="falcon_"+k
    assert k in {"captain","guest","rear","played","stop"}
    flags=BASE
    if k=="guest":
        flags+=",G1160=2,G426,G430,G434,G1177,G1206,G1207,G1209,G1221,G1399=2,G1760,G1761,G1762,G1763,G1764,G1765,G1801,G1227=220"
    else:
        flags+=",G426,G1227=239"if k=="played"else ",G1227=234"
    steps=["wait 7580","face 20 19","wait 690",TRACE]
    for wait in (4200,10977,7024):
        steps+=["face 20 19","wait 690","hold z 72","wait "+str(wait),TRACE]
    steps+=["shot "+tag+"_end","wait 638"]
    _,late=playbot._launch(tag,"M233",20,17.58,steps,vars_=flags,lead="P104"if k in ("guest","rear")else "P101",
        party="P101"if k=="rear"else "",choice="1,0",lv="66",hidden=True,laptop=True,quiet=True,fast=True,
        extra=[tag,"encinc 0","clock 14.2"],secs=130)
    assert not late
    verify(k)


def verify(k):
    tag="falcon_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s and "AN ERROR"not in s
    active=k!="guest"
    assert s.count("Scene 2 - The Blade:")==2
    assert s.count("Rensei goes still and lets his eye")==int(active)
    rows=[l.split("[FALCON] ")[1]for l in s.splitlines()if "[FALCON] "in l]
    reads=[l for l in rows if l.startswith("read ")]
    assert len(reads)==4 and reads[0]==reads[1]and reads[2]==reads[3],rows
    assert all(" Q0 M1 D1 A- P-1 L0"in l for l in reads)
    assert all((" G%d%d R%d "%(active,i>1,i>1))in l for i,l in enumerate(reads))
    assert len({l.split(" T")[1].split()[0]for l in reads})==1
    shots="trace549 trace1555 trace2668 blade764 blade1658 look970".split()[:3 if k=="stop"else 6 if active else 0]
    poses=[l for l in rows if " Q1 "in l]
    assert [l.split()[0]for l in poses]==shots,rows
    for tag2,l in zip(shots,poses):
        assert " G10 R0 "in l and " Q1 M0 D1 Atrav_rensei "in l,l
        assert (folder/(tag+"_"+tag2+".png")).stat().st_size>4096
    if active:
        assert poses[1].endswith(" P18 L1") and poses[2].endswith(" P19 L1"),poses
        assert sum(l.startswith("ended ")and " Q0 M1 D1 A- P-1 L0"in l for l in rows)==1
    assert sum(l.startswith("cut ")and l.endswith(" L0")for l in rows)==int(k=="stop")
    print(tag,len(shots),"poses",reads[-1],flush=True)


class Read(unittest.TestCase):
    def test_both_answers(self):
        import falcon_read as f
        room=json.loads((PROJ/"data/map.json").read_bytes())["M233"]
        old=f.original(room)
        self.assertEqual(f.answers(room)[1],f.answers(old)[1])
        self.assertEqual(f.answers(room)[0][-3:],f.answers(old)[0][-3:])
        self.assertEqual(room["event"]["#12#"]["mdlid"],"EP215")
        f.stage({"M233":old})
        f.stage({"M233":old})
        self.assertEqual(room,old)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
