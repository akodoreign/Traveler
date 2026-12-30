"""Force the unchanged M793 through the Check and through the uphill interception."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE=("G060=12,G300,G301,G302,G303,G309,G310,G312,G313,G321,G329,G332,G333,G334,G335,G338,G339,G341,"
      "G343,G344,G345,G346,G347,G351,G352,G354,G355,G357,G358,G361,G362,G369,G371,G377,G378,G379,"
      "G380,G381,G383,G384,G385,G386,G388,G389,G1242,G1660,G1760,G1227=241,G1761,G1762,G1763,G1764")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS=("cross411 cross1595 cross2402 tax518 tax1698 seal716 seal1889 plain839 north1288 "
       "leave371 leave1581 leave2492 leave3227").split()


def engine(k):
    assert k in ("road","visitor","quay","alone","stop","past")
    tag="tax_"+k
    guest=k in ("visitor","alone")
    dock=k in ("quay","alone")
    flags=BASE+(",G1160=2" if guest else "")+(",G1765" if k=="past"else "")
    # Walk around the follower between the arrival point and the shipwright.
    steps=["wait 7740",TRACE]
    if dock:
        x,z=31,17.3
        steps+=["face 31 14","wait 660",
                "goto 33.6 17.4 6950","goto 33.6 14.5 6950","face 31 14","wait 660","hold z 104","until G392 174000","wait 7849"]
    else:
        x,z=75,28.0
        steps+=["goto 75 36.7 12400"]
        if k!="past":steps+=["until G1765 171000"]
        steps+=["wait 8280"]
    steps+=[TRACE,"shot "+tag+"_end","wait 732"]
    _,late=playbot._launch(tag,"M222",x,z,steps,vars_=flags,lead="P104" if guest or k=="quay"else "P101",
        party="" if guest else "P101" if k=="quay"else "P100",lv="82",hidden=True,laptop=True,
        quiet=True,fast=True,choice="1",extra=[tag,"encinc 0","clock 13.4","item I575x1,I576x1,I577x1"],secs=241)
    assert not late
    verify(k)


def verify(k):
    tag="tax_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s
    guest=k in ("visitor","alone")
    dock=k in ("quay","alone")
    active=k!="past"
    for line in ("Armed retainers step across the path.","Three bundles of supplies.","Then show me your seal.",
                 "Protection money,","It goes north, to a Lion general","Chitosa and her retainers withdraw.",
                 "rt_victory.ogg"):
        assert s.count(line)==int(active),line
    rows=[l.split("[QUAY] ")[1]for l in s.splitlines()if "[QUAY] "in l]
    poses=[l for l in rows if l.split()[0] in SHOTS]
    need=SHOTS[:5]+SHOTS[9:] if k=="stop"else SHOTS if active else []
    assert [l.split()[0] for l in poses]==need,rows
    reader="trav_haruki"if guest else "trav_rensei"
    actor="0" if guest else "1"
    checks=[l for l in rows if l.startswith("read ")]
    assert len(checks)==2 and all(" M1 "in l for l in checks),checks
    assert checks[0].split()[3]==checks[1].split()[3]
    assert checks[-1].startswith("read G1"+str(int(dock))+actor+" I"+("000"if dock else "111"))
    assert " F0 U0 A0 " in checks[-1] and checks[-1].endswith(" C0 -"),checks
    if active:assert (" O244 " if dock else " O243 ")in checks[-1]
    for row in poses:
        label=row.split()[0]
        assert (" G"+str(int(label.startswith("leave")))+"0"+actor+" I111 ") in row,row
        assert " M0 F0 U1 A5 B3 "in row and row.endswith(" C3 "+reader),row
        if label.startswith(("seal","plain","north","tax1698")):assert " L1 " in row,row
        assert (folder/(tag+"_"+label+".png")).stat().st_size>4096
    ends=[l for l in rows if l.startswith(("end ","stop "))]
    assert len(ends)==2*int(active)+int(k=="stop")
    assert all(" M1 "in l and " U0 A0 "in l for l in ends),ends
    print(tag,len(poses),"poses",checks[-1],flush=True)


class Raid(unittest.TestCase):
    def test_both(self):
        import cove_tax as t
        room=json.loads((PROJ/"data/map.json").read_bytes())["M222"]
        old=t.original(room)
        raid,a=t.arms(old)
        self.assertEqual(raid,a[:10])
        self.assertEqual(a[10:],old["event"]["#1#"]["page"][4]["cmdblock"])
        self.assertEqual([d["id"]for d in raid[5]["enemies"]],["E953","E958","E959","E959"])
        self.assertEqual(raid[6]["lvar"],"G1765")
        for _ in range(2):
            t.stage({"M222":old})
            self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
