"""The already-won turn-in, the Chitosa tail, either sailing objective and arm release."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

BASE=("G060=12,G300,G301,G302,G303,G309,G310,G312,G313,G321,G329,G332,G333,G334,G335,G338,G339,G341,"
      "G343,G344,G345,G346,G347,G351,G352,G354,G355,G357,G358,G361,G362,G369,G371,G377,G378,G379,"
      "G380,G381,G383,G384,G385,G386,G388,G389,G1242,G1660,G1760,G1227=243,G1761,G1762,G1763,G1764")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SHOTS="materials522 materials2007 test161 test889 test1456 test2118 test3027 test3712 test4226 test5271 test5948".split()


def engine(k):
    assert k in ("stay","sail","stop","duel","late")
    tag="seam_"+k
    flags=BASE+("" if k=="duel"else ",G1765")+(",G390,G391" if k in ("sail","late")else "")
    guest=k=="late"
    flags+=",G1160=2" if guest else ""
    # Walk around the follower between the arrival point and the shipwright.
    steps=["wait 7610",TRACE,"face 31 14","wait 714",
            "goto 33.6 17.4 6950","goto 33.6 14.5 6950","face 31 14","wait 660","hold z 74","until G392 177000"]
    if k=="sail":steps+=["untilmap M221 41000","wait 8770"]
    else:steps+=["wait 8510",TRACE]
    steps+=["shot "+tag+"_end","wait 730"]
    _,late=playbot._launch(tag,"M222",31,17.3,steps,vars_=flags,lead="P104"if guest else "P101",
        party=""if guest else "P100",lv="82",hidden=True,laptop=True,quiet=True,fast=True,
        choice="0"if k=="sail"else "1",extra=[tag,"encinc 0","clock 13.4","item I575x1,I576x1,I577x1"],secs=240)
    assert not late
    verify(k)


def verify(k):
    tag="seam_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished"in s
    assert s.count("Chitosa and her retainers withdraw.")==s.count("rt_victory.ogg")==int(k=="duel")
    assert s.count("Cedar for the seam,")==s.count("The shipwright tests the last seam")==1
    assert s.count("Take her out, Kakita-sama.")==1
    seen=k in ("sail","late")
    assert s.count("Objective: the Temples of the Sun (take the helm).")==int(seen)
    assert s.count("Objective: investigate the white ship moored")==int(not seen)
    assert ("ARRIVE M221" in s)==(k=="sail")
    rows=[l.split("[SEAM] ")[1]for l in s.splitlines()if "[SEAM] "in l]
    frames=[l for l in rows if l.split()[0] in SHOTS]
    assert [l.split()[0]for l in frames]==(SHOTS[:8] if k=="stop"else SHOTS),rows
    for line in frames:
        key=line.split()[0]
        give=key.startswith("materials")
        assert (" M0 U1 A1 P3 " if give else " M0 U1 A0 P")in line,line
        assert (" I111 "if give else " I000 ")in line,line
        assert " side_shipmaster S1.000 " in line,line
        if give:assert (" trav_haruki "if k=="late" else " trav_rensei ")in line,line
        assert (folder/(tag+"_"+key+".png")).stat().st_size>4096
    heights=[float(l.split(" H")[1].split()[0]) for l in frames[2:]]
    assert heights==sorted(heights) and heights[0]==2.7
    joins=[l.split("[CAULK] ")[1].split() for l in s.splitlines() if "[CAULK] " in l]
    assert len(joins)==len(heights)
    assert .100<=float(joins[0][2])-float(joins[0][1])<=.102
    assert all(abs(float(row[1])-float(row[2]))<.00005 for row in joins[2:])
    assert 0<int(joins[3][-1])<21 and int(joins[5][-1])==21
    assert all(abs(float(row[4])-float(row[2])-.0023)<.00008 for row in joins[:7])
    if k!="stop":assert all(float(row[4])<float(row[2])-.08 for row in joins[7:])
    if k!="stop":assert abs(heights[-1]-2.888)<.0002
    ends=[l for l in rows if l.startswith(("end ","stop "))]
    checks=[l for l in rows if l.startswith("read ")]
    assert len(ends)==2+int(k=="stop") and len(checks)==1+int(k!="sail")
    assert all(" M1 U0 A0 P0 "in l and l.endswith(" side_shipmaster S1.250 x15.500 z7.000")for l in ends),ends
    if k!="sail":assert checks[-1].startswith("read G11"+str(int(seen))+" I000 O"+("228" if seen else "244")),checks
    print(tag,len(frames),heights,checks[-1],flush=True)


class Repair(unittest.TestCase):
    def test_old_writes(self):
        import cove_seam as t
        room=json.loads((PROJ/"data/map.json").read_bytes())["M222"]
        old=t.original(room)
        ship=old["event"]["#1#"]["page"]
        self.assertEqual(ship[3]["cmdblock"][len(old["event"]["#85#"]["page"][0]["cmdblock"]):],ship[4]["cmdblock"])
        for a,i in t.tails(old):
            self.assertEqual([c["cmd"]for c in a[i+4:i+10]],["cmd_screenfxon","cmd_wait"]*2+["cmd_screenfxoff","cmd_wait"])
            self.assertEqual(a[i+11]["lvar"],"G392")
            self.assertEqual([v[-1]["rvar"]for v in a[i+13]["cmdblocks"]],[228,244])
        for _ in range(2):
            t.stage({"M222":old})
            self.assertEqual(old,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
