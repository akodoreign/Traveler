"""The reed mask at the camp shrine has four independent requirements."""
from pathlib import Path
import re,sys,json,unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G1227=60,G1228=41"


def engine(k):
    tag="lap_"+k
    flags=BASE
    if k=="prior":flags+=",G1674"
    if k=="late":flags+=",G561"
    # D10 has priority over D27 when looking north from the camp road.
    active=k in ("listen","stop")
    x,z=(108.4,20.6) if active else (112,21.1)
    steps=["wait 8673"]
    if active:
        steps+=["face 112 23","wait 773",TRACE,"hold z 144","until G1674 142837"]
    else:
        steps+=[TRACE]
    steps+=["wait 3986",TRACE,"shot "+tag+"_release","warp M903 27.5 22.5","wait 2388",
            "warp M274 112 21.1","wait 4782",TRACE,"wait 789"]
    _,late=playbot._launch(tag,"M274",x,z,steps,vars_=flags,lead="P103",party="",lv="42",
        hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 21.2"],secs=198)
    assert not late
    verify(k)


def verify(k):
    tag="lap_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k in ("listen","stop")
    assert "The camp shrine:"not in s and "nothing in you for it to take"not in s
    assert s.count("[LAP-TARGET] D27 F5")==int(active)
    for text in ("mask in her lap","You had. It was a long night.","puts her mask back","Good morning soon."):
        assert s.count(text)==int(active),text
    rows=re.findall(r"^\[LAP\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    expect="G010"if k=="late"else"G100"
    assert len(fields)==3 and all(expect+" O60 Q0 M1 A0 P0 V0 Y0.0000"in x for x in fields[1:]),fields
    if not active:
        assert rows==fields
        return
    assert " G000 O60 Q0 M1 A0 P0 V1 "in fields[0]
    names=("lap777 old961 play839 sit496 sit1575 sit2950 quiet1684 dawn835 mask595 mask1683 "
           "mask2381 mask3116 mask4182 morning802").split()
    if k=="stop":names[10:]=["cut"]
    shots=rows[1:-2]
    assert [x.split()[0]for x in shots]==names,shots
    for mark,line in zip(names,shots):
        if mark=="cut":assert " Q0 M1 A0 P0 V1 Y0.0000 "in line,line
        else:
            assert " G000 O60 Q1 M0 A2 P1 V0 "in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    assert "Y-30.0500"in shots[0]
    assert -27<float(shots[9].split(" Y")[1].split()[0])<-4
    assert " Y0.0000 "in shots[-1]
    print(tag,len(names),fields[-1],flush=True)


class Prayer(unittest.TestCase):
    def test_room(self):
        import shrine_reeds as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        fresh=a.original(room)
        self.assertEqual([r["lvar"]for r in fresh["event"]["#27#"]["reqs0"]],["G581","G561","G1674","G585"])
        self.assertEqual(a.body(fresh)[17:],a.body(room)[36:])
        a.stage({"M274":fresh})
        a.stage({"M274":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
