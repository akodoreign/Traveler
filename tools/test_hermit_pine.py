"""First blood is independent of which ambush result the player chooses."""
from pathlib import Path
import sys
import unittest
import re,json
import playbot
from test_garden_night import PROJ,OUT

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G501,G502,G503,G504,G506,G507,G510,G511,G515,G516,G517,G518,G519,G521,G522,G523,G546,G525,G529,G530,G1227=57"
SHOTS=("cut332 cut1446 cut2155 cut2490 cut3028 seal472 study716 laugh409 laugh1418 steel782 why516 bow715 "
       "pour373 pour1197 pour2270 pour3145 pour4116 pour5013 warm768").split()


def engine(k):
    tag="pine_"+k
    active=k not in ("prior","other")
    flags=BASE+(",G527=2"if k=="other"else",G527=1")
    if k=="prior":flags+=",G531,G532,G533"
    steps=["wait 7119",TRACE,"warp M271 54 13","wait 2397"]
    if active:
        if k=="lose":steps+=["until G532 166180","wait 8247",TRACE]
        else:steps+=["until G533 229600","wait 6573",TRACE]
    else:steps+=["wait 4649",TRACE]
    steps+=["shot "+tag+"_field","wait 776"]
    _,late=playbot._launch(tag,"M903",27.5,22.5,steps,vars_=flags,lead="P103",
        party="P132"if k=="retainer"else"",lv="1"if k=="lose"else"72",
        hidden=True,laptop=True,quiet=True,fast=True,choice="1"if k=="retainer"else"0",
        extra=[tag,"encinc 0","clock 13.6"],secs=302)
    assert not late
    verify(k)


def verify(k):
    tag="pine_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    active=k not in ("prior","other")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    rows=re.findall(r"^\[PINE\] (.+)$",s,re.M)
    for phrase in ("splitting firewood","an old Akodo test","two chipped cups"):
        assert s.count(phrase)==int(active),phrase
    if not active:
        assert len(rows)==1 and rows[0].startswith("field ")
        return
    names=SHOTS.copy()
    if k=="stop":names[3:10]=["cutback"]
    if k=="tea":names[14:]=["cutback"]
    if k=="lose":assert "DEFEATED"in s
    marks=[x for x in rows if not x.startswith("field ")]
    assert [x.split()[0]for x in marks]==names,marks
    for mark,line in zip(names,marks):
        if mark=="cutback":
            assert " Q0 M1 B0 V0 A0 Rside_shogen "in line,line
            continue
        assert " W1 T57 Q1 M0 B1 "in line and " A1 Rside_shogen "in line,line
        assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
        if mark in ("pour1197","pour4116"):assert (" V3 "in line or " V4 "in line or " V5 "in line),line
    if k!="stop":assert re.search(r"\[PINE-FIT\] laugh1418 [\d.]+ laugh",s)
    if k!="lose":
        final=rows[-1]
        assert " T59 Q0 M1 B0 V0 A0 R- "in final,final
        assert (" G11100 "if k=="retainer"else" G11110 ")in final
        assert final.endswith(" CP103P132"if k=="retainer"else" CP103")
    print(tag,len(marks),rows[-1],flush=True)


class Hermit(unittest.TestCase):
    def test_reversible(self):
        import hermit_pine as hp
        room=json.loads((PROJ/"data/map.json").read_bytes())["M271"]
        import ridge_ambush
        room=ridge_ambush.original(room,"M271")
        original=hp.original(room)
        self.assertEqual(hp.body(original)[11]["gid"],66)
        self.assertEqual(hp.body(original)[28]["gid"],67)
        self.assertEqual(original["event"]["#2#"]["mdlid"],"EP579")
        hp.stage({"M271":original})
        hp.stage({"M271":original})
        self.assertEqual(original,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
