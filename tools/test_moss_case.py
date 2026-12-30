"""Inspect the search pages, both item grants, real return, and actor ownership."""
from pathlib import Path
import json
import re
import sys
import unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,G316,G1227=213"
FIRST={"read","guest","rear","stop"}
ALL=FIRST|{"empty","old"}
SHOTS="moss313 moss1281 lift456 lift1490 stone663 letter681 letter1120 letter2216 unsent849".split()


def engine(k):
    assert k in ALL
    tag="moss_"+k
    lead,members=("P104","P101" if k=="rear" else "") if k in ("guest","rear") else ("P101","")
    flags=BASE+("" if k=="empty" else ",G322")
    if k=="old":flags+=",G337"
    if k=="guest":flags+=",G1160=2"
    command=["wait 6872","face 72 37","wait 934",TRACE,"hold z 93"]
    if k in FIRST:
        command+=["until G337 83000","wait 1204",TRACE,"face 72 37","wait 671","hold z 97"]
    command+=["wait 4532",TRACE,"shot "+tag+"_end","wait 880"]
    _,late=playbot._launch(tag,"M203",72,35.6,command,vars_=flags,lead=lead,party=members,lv="65",
            hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 11.5"],secs=121)
    assert not late
    verify(k)


def verify(k):
    tag="moss_"+k
    folder=OUT/tag
    s=(folder/"log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in s
    rows=[l for l in s.splitlines() if "[MOSS] read "in l]
    assert len(rows)==2+int(k in FIRST) and " D11 " in rows[0],rows
    assert s.count("A waterfall in a glade.")==int(k=="empty")
    assert s.count("The waterfall glade.")==int(k!="empty")
    for phrase in ("a little lacquered carrying case","Got Morishu's Inro.","Got an Old Whetstone.",
                   "Please do not let Father send anyone."):
        assert s.count(phrase)==int(k in FIRST),phrase
    assert s.count("A letter to his mother. He never sent it.")==int(k in FIRST and k!="guest")
    expected=SHOTS if k in FIRST else []
    if k=="stop":expected=SHOTS[:3]
    if k=="guest":expected=SHOTS[:-1]
    actor="trav_haruki" if k=="guest" else "trav_rensei"
    poses=re.findall(r"\[MOSS-ACT\] (\w+) (\w+) V(\d+)",s)
    masks=["111100"]*5+["111111","110011","110011","110011"]
    assert poses==[(q,actor,masks[i]) for i,q in enumerate(expected)],poses
    for q in expected:
        assert (folder/(tag+"_"+q+".png")).stat().st_size>4096,q
    for line in rows[1:]:
        items=" I1 S1 E0" if k in FIRST else " I0 S0 E0"
        assert " M1 U0"+items in line and " P0 " in line,line
        assert (" G"+("001" if k=="empty" else "110" if k=="guest" else "111")+" ") in line,line
    interrupted=[l for l in s.splitlines() if "[MOSS] interrupted " in l]
    assert len(interrupted)==int(k=="stop") and all(" M1 U0" in l and " P0 " in l for l in interrupted)
    print(tag,len(poses),"samples",rows[-1],flush=True)


class Waterfall(unittest.TestCase):
    def test_gates(self):
        import moss_case as m
        room=json.loads((PROJ/"data/map.json").read_bytes())["M203"]
        src=m.original(room)
        gates=src["event"]["#11#"]["page"]
        self.assertEqual(gates[1]["reqs"],[dict(lvar="G322",op="==",rvar=True),dict(lvar="G337",op="==",rvar=False)])
        self.assertEqual([q.get("itemid") for q in m.story(src) if q["cmd"]=="cmd_itemop"],["I142","I133"])
        self.assertEqual(m.story(src)[6]["reqs"],[dict(lvar="G1321",op="==",rvar=True)])
        self.assertEqual(m.story(src)[-2]["code"],"::rpgstage.searchpush = 0;")
        self.assertEqual(m.story(src)[-1]["lvar"],"G337")
        m.stage({"M203":src})
        self.assertEqual(src,room)
        m.stage({"M203":src})
        self.assertEqual(src,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
