"""Two clues, either witness last, with and without the rider and sash."""
from pathlib import Path
import re,sys,json,unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G1227=60,G1228=41"
SENTRY=("sentry","watch","east","late","prior")
OLD=("repeat","watch","again","late","prior")
RIDER=("west","east","again","late","stop")
SASH=("courier","watch","east","again","stop","prior")


def engine(k):
    tag="lamp_"+k
    flags=BASE
    if k in SASH:flags+=",G391"
    if k in SENTRY or k in OLD:flags+=",G552"
    if k not in SENTRY or k in OLD:
        if k!="one":flags+=",G553"
    if k=="prior":flags+=",G555,G1227=62"
    x,z=(120,22)if k in SENTRY else (46,23)
    party=("P128,P130"if k in RIDER else "P102"if k=="courier"else"")
    # With P128 the Sentry's trigger is #108. The east exit at #3
    # masks its approach from the south, so walk west before turning in.
    west=k in ("east","late")
    check=["face %d %d"%(x,z),"wait 821","hold z 153" if west else "hold z 71"]
    steps=["wait 16774" if west else "wait 8226",TRACE]
    if west:
        steps+=["goto 116.4 19.7 6100","goto 117.55 22.1 6100"]
    steps+=check
    if k not in ("one","prior"):steps+=["until G555 160714"]
    steps+=["wait 4827",TRACE,"shot "+tag+"_release"]
    if k!="one":steps+=check
    steps+=["wait 4268",TRACE,"wait 743"]
    _,late=playbot._launch(tag,"M274",x,z-1.96,steps,vars_=flags,lead="P103",party=party,lv="42",
        hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 19.4"],secs=211)
    assert not late
    verify(k)


def verify(k):
    tag="lamp_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k not in ("one","prior")
    extra=k in SASH
    if k in ("east","late"):
        presses=re.split(r"^\[RT\] BOT step \d+: hold,z,153$",s,flags=re.M)
        assert len(presses)==3
        initial="A woman with very blue eyes."
        repeat="Blue eyes. Walked right through both camps"
        assert presses[1].count(initial)==int(k=="east")
        assert presses[1].count(repeat)==int(k=="late")
        assert initial not in presses[2] and presses[2].count(repeat)==1
    if k=="one":
        assert s.count("She offered tea.")==1 and "Such a lovely courtier." not in s
    for text in ("lays the letters out","They've read it by now.","the riverbank, east of the camp"):
        assert s.count(text)==int(active),text
    assert s.count("White Squid's sash.")==s.count("Three hands. All pushing")==int(extra and active)
    assert s.count("Two hands at least.")==int(not extra and active)
    assert s.count("didn't drink the tea.")==int(k=="courier")
    rows=re.findall(r"^\[TABLE\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    expect="G10000 O60"if k=="one"else"G111%d%d O62"%(int(extra),int(k in RIDER))
    assert len(fields)==3 and all(expect+" D0 Q0 M1 A0 P0 L0 E0"in x for x in fields[1:]),fields
    if not active:
        assert rows==fields
        return
    names="pass248 pass1788 squid441 squid1817 lies781 hands754 turn1164 sent617 cross941".split()
    if k=="stop":names[3:]=["cut"]
    if not extra:del names[2:4]
    shots=rows[1:-2]
    assert [x.split()[0]for x in shots]==names,shots
    event=(107 if k in RIDER else 16)+int(k in SENTRY)
    for mark,line in zip(names,shots):
        if mark=="cut":assert " D0 Q0 M1 A0 P0 L0 E0 "in line,line
        else:
            assert " G110%d%d O60 D%d Q1 M0 A2 P%d L1 E%d "%(
                int(extra),int(k in RIDER),event,6+int(extra),int(extra))in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    right=lambda i:float(shots[i].split(" R")[1].split()[0])
    assert right(1)-right(0)>.08
    if extra and k!="stop":assert float(shots[2].split(" X")[1])-float(shots[3].split(" X")[1])>.075
    print(tag,len(names),fields[-1],flush=True)


def first_clue(event):
    """Each witness gives a clue once, then a reminder on a separate press."""
    assert event in (16,17,107,108)
    courier=event in (16,107)
    x,z=(46,23) if courier else (120,22)
    tag="lamp_first_"+str(event)
    steps=["wait 8226",TRACE]
    if event==108:
        steps+=["goto 116.4 19.7 6100","goto 117.55 22.1 6100"]
    for delay in (4827,4268):
        steps+=["face %d %d"%(x,z),"wait 821","hold z 71","wait %d"%delay,TRACE]
    _,timeout=playbot._launch(tag,"M274",x,z-1.96,steps+["wait 743"],vars_=BASE,
        lead="P103",party="P128,P130" if event>=107 else "",lv="42",
        hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 19.4"],secs=125)
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert not timeout and "BOT finished" in log
    assert not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",log)
    presses=re.split(r"^\[RT\] BOT step \d+: hold,z,71$",log,flags=re.M)
    assert len(presses)==3
    pages=json.loads((PROJ/"data/map.json").read_bytes())["M274"]["event"]["#%d#"%event]["page"]
    first,repeat=[p["cmdblock"][0] for p in pages]
    for press,cmd in zip(presses[1:],(first,repeat)):
        spoken=re.findall(r"^\[RT\] MSG (.+)$",press,re.M)
        assert spoken==[cmd["name"]+": "+cmd["text"]],(tag,spoken)
    states=re.findall(r"^\[TABLE\] field G(\d{3})\d\d O(\d+)",log,re.M)
    assert states==[("000","60")]+[("100" if courier else "010","60")]*2,states
    print(tag,"first clue then reminder",flush=True)


class Lantern(unittest.TestCase):
    def test_witnesses(self):
        import camp_letters as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        fresh=a.original(room)
        branches=list(a.arms(fresh))
        self.assertEqual(len(branches),8)
        for b in branches:
            self.assertEqual(b,branches[0])
            self.assertEqual([b[i]["reqs"][0]["lvar"]for i in (1,3,5)],["G391"]*3)
            self.assertEqual((b[11]["lvar"],b[13]["rvar"]),("G555",62))
        a.stage({"M274":fresh})
        a.stage({"M274":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        if sys.argv[1]=="--first-clue":
            first_clue(int(k))
        else:
            (engine if sys.argv[1]=="--engine"else verify)(k)
