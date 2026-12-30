"""Both answers retain their own gate and the original honor change."""
from pathlib import Path
import re,sys,json,unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G1227=62,G1228=41"


def engine(k):
    tag="tray_"+k
    flags=BASE
    if k!="unknown":flags+=",G391"
    if k!="early":flags+=",G552,G553,G555"
    if k=="prior":flags+=",G1676"
    if k=="held":flags+=",G1677"
    action=["face 62 16","wait 875","hold z 73"]
    steps=["wait 8638",TRACE]
    if k not in ("unknown","prior"):steps+=action
    if k in ("expose","keep","stop"):
        steps+=["until "+("G1676"if k=="expose"else"G1677")+" 153812"]
    steps+=["wait 4963",TRACE,"shot "+tag+"_release","warp M903 27.5 22.5","wait 2352",
            "warp M274 62 14.1","wait 4543"]
    if k in ("keep","stop"):steps+=action+["wait 4276"]
    steps+=[TRACE,"wait 761"]
    _,late=playbot._launch(tag,"M274",62,14.1,steps,vars_=flags,lead="P103",party="",lv="42",
        hidden=True,laptop=True,quiet=True,fast=True,choice="0"if k=="expose"else"1",
        extra=[tag,"encinc 0","clock 20.2"],secs=212)
    assert not late
    verify(k)


def verify(k):
    tag="tray_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=k in ("expose","keep","stop")
    for text in ("lacquered tray","he stops eating","So far she has been right"):
        assert s.count(text)==int(active),text
    assert s.count("banner is gone")==s.count("Honor +1")==int(k=="expose")
    assert s.count("My men will hold.")==int(k in ("held","keep","stop"))
    assert s.count("Bring me a reason")==int(k=="early")
    rows=re.findall(r"^\[TRAY\] (.+)$",s,re.M)
    fields=[x for x in rows if x.startswith("field ")]
    expect={"expose":"1110 H7","early":"1000 H6","unknown":"0100 H6","prior":"1110 H6"}.get(k,"1101 H6")
    seen=int(k not in ("expose","unknown","prior"))
    assert len(fields)==3 and all(("G"+expect+" Q0 M1 A0 P0 V%d F0"%seen)in x for x in fields[1:]),fields
    if not active:
        assert rows==fields
        return
    assert " G1100 H6 Q0 M1 A0 P0 V1 "in fields[0]
    names=("alone549 alone2571 welcome717 coast1685 north2047 told738 stops362 stops1317 stops1617 "
           "stops2033 blue812 moved537").split()
    if k=="expose":names+=["gone1283"]
    if k=="stop":names[9:]=["cut"]
    shots=rows[1:-2]
    assert [x.split()[0]for x in shots]==names,shots
    for mark,line in zip(names,shots):
        if mark=="cut":assert " Q0 M1 A0 P0 V1 F0 "in line,line
        else:
            expect="A0 P4 V0 F0"if mark=="gone1283"else"A%d P5 V0 F1"%(1 if mark.startswith("alone")else 2)
            assert " G1100 H6 Q1 M0 "+expect in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    y=[float(x.split(" Y")[1])for x in shots]
    assert abs(y[0]-2.365)<.002 and y[1]>2.486 and abs(y[5]-y[6])<.001 and abs(y[7]-y[6])<.015 and y[8]<y[6]-.02
    if k!="stop":assert abs(y[9]-2.365)<.001
    print(tag,len(names),fields[-1],flush=True)


class Matsu(unittest.TestCase):
    def test_branches(self):
        import picnic_siege as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        fresh=a.original(room)
        leave,hold=a.body(fresh)[11]["cmdblocks"]
        self.assertEqual([(c["lvar"],c["op"])for c in leave[3:5]],[("G1676","="),("G060","+=")])
        self.assertEqual(hold[3]["lvar"],"G1677")
        a.stage({"M274":fresh})
        a.stage({"M274":fresh})
        self.assertEqual(fresh,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
