"""The W13 suspension keeps the original party. Only the third messenger wades."""
from pathlib import Path
from hashlib import sha256
import re,json,sys,uuid,unittest
import playbot
from test_garden_night import OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G552,G553,G555,G558,G579,G584,G1227=61,G1228=41,G499,G548"


def engine(k):
    tag="dawn_"+k
    runner=k in ("legacy","east")
    route=1 if k=="legacy"else 2 if k=="scout"else 3
    flags=BASE+",G556="+str(route)
    if runner:flags+=",G559"+(",G1398=13"if k=="legacy"else"")
    party="P130"if k=="uncle"else""
    at="M276"if k=="east"else"M274"
    x,y=(32,19)if runner else (58,20.96)
    extra=[tag,"encinc 0","clock 23.4"]
    steps=[TRACE]if runner else["wait 7494",TRACE,"face 58 23","wait 852","hold z 72"]
    slot=None
    pause=Path("tmp")/(tag+"_"+uuid.uuid4().hex+".pause")
    if k=="save":extra+=["savepass "+pause.as_posix()]
    if k=="load":
        raw=(OUT/("dawn_"+"save")/"pause.bin").read_bytes()
        print("Loading",tag,sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        slot=next(folder/f"save{n:03d}.bin"for n in range(90,97)if not(folder/f"save{n:03d}.bin").exists())
        flags="G000"
        extra=[tag,"encinc 0","loadsave "+slot.stem[4:7]]
        steps=[TRACE]
    steps+=["until G561 176340","wait 3030","untilmap M276 83221","wait 5074",TRACE,
            "shot "+tag+"_release","wait 416"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,at,x,y,steps,vars_=flags,lead="P103",party=party,lv="45",
            hidden=True,laptop=True,quiet=True,fast=True,choice="1,0,0"if k=="save"else"1,1,1",extra=extra,secs=268)
        assert not late
        if k=="save":
            src=Path(playbot.TOOL)/pause
            raw=src.read_bytes()
            assert len(raw)>1024
            with (OUT/tag/"pause.bin").open("xb")as f:f.write(raw)
            src.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    tag="dawn_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw|NOT reached",s)
    saved=k in ("save","load")
    resume=k in ("load","legacy","east")
    crossed=k not in ("scout","legacy")
    route=1 if k=="legacy"else 2 if k=="scout"else 3
    for line,yes in (("Dawn. Mist on the water.",True),("hour: the story says 6.0",True),
                     ("Akodo Gusai's tent.",not resume),("Shizue wades into the mist",crossed),
                     ("Got the Obsidian Blade.",k=="save"),("Hiruto joins the party",crossed and k!="uncle")):
        assert s.count(line)==int(yes),line
    rows=re.findall(r"^\[DAWN\] (.+)$",s,re.M)
    assert "field M276 G%d1%d10%d W0 A0 P0 Q0 M1 I%d F0 "%(route,saved,not crossed,saved)in rows[-1],rows[-1]
    assert rows[-1].endswith(" CP130"if crossed else" CP103"),rows[-1]
    for line in rows:
        if line.startswith("saving "):assert " G311001 W13 A0 P0 Q0 M1 I1 "in line,line
    assert sum(line.startswith("saving ")for line in rows)==int(k=="save")
    shots=[x for x in rows if not x.startswith(("saving ","field "))]
    expected=[]if k=="east"else["mist1174"]
    if crossed and k!="east":
        expected+=["hold535","hold1655","cross543","cross1755"]
        expected+=["cut"]if k=="stop"else["cross3066","cross4641","cross5930"]
    if resume:assert s.count("[RT] Resume scene 13 on "+("M276"if k=="east"else"M274")+" after save")==1
    assert [x.split()[0]for x in shots]==expected,shots
    for mark,line in zip(expected,shots):
        if mark=="cut":assert " A0 P0 Q0 M1 "in line
        else:
            mode="RTRESUME"if resume else"field"
            assert " R"+mode+" C"in line and " Q1 M0 "in line,line
            if mark.startswith("cross"):
                assert " F1 "in line and " A1 P31 "in line and line.endswith(" CP130"),line
            if mark.startswith("hold"):assert " A2 P0 "in line and line.endswith(" CP130"),line
            if mark.startswith("mist"):assert " A0 P29 "in line,line
            assert (d/(tag+"_"+mark+".png")).stat().st_size>4096
    print(tag,len(shots),rows[-1],flush=True)


class Dawn(unittest.TestCase):
    def test_resume(self):
        import ford_morning as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        orig=a.original(room)
        b=a.body(room)
        i=next(i for i,c in enumerate(b)if c.get("code","").endswith(" = 13;"))
        self.assertEqual(b[i:i+5],a.body(orig)[i:i+5])
        self.assertEqual(b[i+1]["cmd"],"cmd_choices")
        self.assertIn(" = 0;",b[i+2]["code"])
        self.assertEqual(b[i+4]["lvar"],"G561")
        self.assertIn("M276",str(b[-1]))
        a.stage({"M274":orig})
        a.stage({"M274":orig})
        self.assertEqual(orig,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
