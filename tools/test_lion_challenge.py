"""Command, both first-blood outcomes, the guest and the independent weapon choice."""
from pathlib import Path
import json,re,sys,unittest
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G552,G553,G555,G556=1,G558,G579,G584,G1227=61,G1228=41"
CASES={"order":"1,0,1","stop":"1,0,1","fight":"0,1,1","lose":"0,1","retainer":"1,1","prior":""}


def engine(k):
    tag="rack_"+k
    flags=BASE
    if k in ("order","stop","fight"):flags+=",G499"
    if k=="prior":flags+=",G559,G561"
    steps=["wait 7126",TRACE,"face 58 23","wait 870","hold z 72"]
    if k!="prior":steps+=["untilmap M276 211780"]
    steps+=["wait 7163",TRACE,"shot "+tag+"_release","wait 726"]
    _,late=playbot._launch(tag,"M274",58,20.96,steps,vars_=flags,lead="P103",
        party="P132"if k=="retainer"else"",lv="1"if k=="lose"else"71",choice=CASES[k],
        hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 22.4"],secs=251)
    assert not late
    verify(k)


def verify(k):
    tag="rack_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    active=k!="prior"
    command=k in ("order","stop")
    take=k in ("order","stop","lose")
    for line,yes in (("Gusai, armoured, eager",active),
                     ("A Duel: first blood",active and not command),("your father, and your cousin",command),
                     ("Got the Obsidian Blade",take),("Dawn. Mist on the water.",active)):
        assert s.count(line)==int(yes),line
    rows=re.findall(r"^\[ARMORY\] (.+)$",s,re.M)
    assert len(rows)>=2 and ("field M276"if active else"field M274") in rows[-1],rows
    assert " G1%d100 W0 I%d Q0 M1 A0 P0 "%(take,take)in rows[-1],rows[-1]
    assert rows[-1].endswith(" CP103P132"if k=="retainer"else" CP103"),rows[-1]
    if not active:
        assert len(rows)==2
        return
    if k=="lose":assert "DEFEATED"in s
    shots="tent1210 charge687 cousin1214 reply716".split()
    if command:shots+=["command857","hold1331"]
    shots+=["blade1041","sold803","eats1360"]
    if take:shots+=["take1073","take1841"]+(["cut"]if k=="stop"else["take2591","take3213"])
    assert [x.split()[0]for x in rows[1:-1]]==shots,rows
    for mark,line in zip(shots,rows[1:-1]):
        if mark=="cut":assert " I0 Q0 M1 A0 P0 "in line,line
        else:
            assert " W0 I0 Q1 M0 A2 P3 "in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
            if mark=="take3213":assert " X28.77400 Y3.08900"in line,line
            if mark in ("blade1041","take1841"):assert " X28.90700 Y2.98500"in line,line
    print(tag,len(shots),rows[-1],flush=True)


class Obsidian(unittest.TestCase):
    def test_rank(self):
        import lion_challenge as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        fresh=a.original(room)
        b=a.body(fresh)
        self.assertEqual(b[5]["reqs"][0]["lvar"],"G499")
        self.assertEqual(b[5]["cmdblocks"][0][0]["cmdblocks"][0],b[5]["cmdblocks"][1])
        self.assertEqual(b[10:],a.body(room)[18:])
        self.assertEqual(b[9]["cmdblocks"][1],[])
        a.stage({"M274":fresh})
        a.stage({"M274":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
